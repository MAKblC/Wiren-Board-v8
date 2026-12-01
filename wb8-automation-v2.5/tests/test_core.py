import datetime as dt
import json
import tempfile
import time
import unittest
from pathlib import Path
from controller import Controller, Rejected

CFG = json.loads((Path(__file__).resolve().parents[1] / 'config.json').read_text())
class FakeHardware:
    def __init__(self):
        self.values = {'light1':False,'pump':False}
        self.level = 75
        self.connected = True
    def read(self,k): return self.level if k == 'water_level' else None
    def read_switch(self,k): return self.values.get(k) if self.connected else None
    def write(self,k,v):
        if not self.connected:return False
        self.values[k]=v;return True
    def is_connected(self):return self.connected

class Tests(unittest.TestCase):
    def setUp(self):self.c=Controller(CFG,':memory:')
    def tearDown(self):self.c.db.close()
    def cmd(self,action,**d):self.c.command(action,d,'web-сервер')
    def test_mix_without_browser(self):
        self.c.sensors['ph']=6.0
        self.cmd('mix',phMin=5.5,phMax=6.5,a=2,b=2,portion=1)
        self.c.next=0;self.c.tick();self.c.next=0;self.c.tick()
        self.assertEqual(self.c.process['addedA'],1);self.assertEqual(self.c.process['addedB'],0)
        self.assertGreater(self.c.next-time.monotonic(),29)
        for _ in range(4):self.c.next=0;self.c.tick()
        self.assertEqual(self.c.process['kind'],'done');self.assertFalse(self.c.relays['pump'])
    def test_drain_protection(self):
        self.cmd('drain');self.assertTrue(self.c.relays['pump']);self.assertTrue(self.c.relays['valve_drain'])
        self.c.sensors['water_level']=None;self.c.tick();self.assertFalse(self.c.relays['pump']);self.assertFalse(self.c.relays['valve_drain'])
    def test_schedule_midnight(self):
        self.c.now=lambda:dt.datetime(2026,11,30,23,55,tzinfo=self.c.zone)
        self.cmd('schedule',device='light1',start='23:00',end='01:00');self.c.tick();self.assertTrue(self.c.relays['light1'])
        self.c.now=lambda:dt.datetime(2026,12,1,1,0,tzinfo=self.c.zone);self.c.tick();self.assertFalse(self.c.relays['light1'])
    def test_stop(self):
        self.cmd('relay',device='light1',state=True);self.cmd('stop');self.assertFalse(any(self.c.relays.values()))
    def test_invalid_limits(self):
        self.assertRaises(Rejected,self.cmd,'limit',sensor='ph',min=8,max=4)
    def test_day_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/'state.sqlite3');c=Controller(CFG,p);c.command('day',{'day':5},'web-сервер');c.db.close();c=Controller(CFG,p)
            self.assertEqual(c.snapshot()['day'],5);self.assertTrue(any(x['initiator']=='web-сервер' for x in c.events({})));c.db.close()
    def test_day_midnight(self):
        self.c.now=lambda:dt.datetime(2026,11,30,23,59,tzinfo=self.c.zone);self.cmd('day',day=7)
        self.c.now=lambda:dt.datetime(2026,12,1,0,0,tzinfo=self.c.zone);self.assertEqual(self.c.snapshot()['day'],8)
    def test_physical_schedule_and_interlock(self):
        cfg=dict(CFG,simulation=False,allow_hardware_control=True,hardware_automation_enabled=True,hardware_watchdog_confirmed=True,pump_interlock_confirmed=True,automation_channels=['light1','pump'],actuators=dict(CFG['actuators'],light1='/light',pump='/pump'))
        c=Controller(cfg,':memory:');c.hardware=FakeHardware();c.now=lambda:dt.datetime(2026,11,30,12,0,tzinfo=c.zone);c.tick()
        for k in ('light1','pump'):c.command('schedule',dict(device=k,start='11:00',end='13:00'),'web-сервер')
        c.command('mode',dict(mode='auto'),'web-сервер');c.tick();c.tick();self.assertTrue(c.relays['pump']);self.assertTrue(c.relays['light1'])
        c.hardware.level=None;c.tick();c.tick();self.assertFalse(c.relays['pump']);c.tick();self.assertFalse(c.hardware.values['pump'])
        c.hardware.connected=False;c.tick();self.assertFalse(c.physical_armed);self.assertEqual(c.state['mode'],'check');c.db.close()
    def test_physical_dose_blocked(self):
        c=Controller(dict(CFG,simulation=False),':memory:');self.assertRaises(Rejected,c.command,'mix',{},'web-сервер');c.db.close()
if __name__=='__main__':unittest.main()
