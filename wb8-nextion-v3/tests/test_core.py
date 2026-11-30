import unittest,json,tempfile,struct,time
from pathlib import Path
from controller import Controller,Rejected
from nextion_driver import Parser,dispatch,commands
class Tests(unittest.TestCase):
 def setUp(self):
  self.cfg=json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text());self.core=Controller(self.cfg,':memory:')
 def test_sync(self):
  dispatch(self.core,1,7,1);self.assertTrue(self.core.snapshot()['actuators']['light1']);self.assertIn('bR7.txt="K8:1"',commands(self.core.snapshot(),0));self.assertEqual(self.core.events({})[0]['initiator'],'дисплей')
  self.core.command('day',{'day':12},'web-сервер');self.assertIn('nDay.val=12',commands(self.core.snapshot(),1))
 def test_water(self):
  self.core.command('relay',{'device':'pump','state':True},'web-сервер');self.core.sensors['water_level']=None;self.core.tick();self.assertFalse(self.core.relays['pump']);self.assertRaises(Rejected,dispatch,self.core,1,0,1)
 def test_parser(self):
  b=b'\xa5\x5a'+struct.pack('<BBIII',0,1,7,1,9)+b'\xff'*3;p=Parser();self.assertEqual(p.feed(b'noise'+b[:4]),[]);self.assertEqual(p.feed(b[4:]+b),[(0,1,7,1)]*2)
 def test_culture(self):
  dispatch(self.core,4,1,2);self.assertEqual(self.core.snapshot()['week'],2);self.assertRaises(Rejected,dispatch,self.core,4,1,99)
 def test_persistence(self):
  with tempfile.TemporaryDirectory() as d:
   p=str(Path(d)/'state.db');c=Controller(self.cfg,p);c.command('day',{'day':5},'web-сервер');c.db.close();c=Controller(self.cfg,p);self.assertEqual(c.snapshot()['day'],5);self.assertTrue(any(x['initiator']=='web-сервер' for x in c.events({})));c.db.close()
 def test_dose_block(self):self.assertRaises(Rejected,dispatch,self.core,1,3,1)
 def test_checksum(self):
  b=b'\xa5\x5a'+struct.pack('<BBIII',0,1,7,1,8)+b'\xff'*3
  self.assertEqual(Parser().feed(b),[])
 def test_mix_equal(self):
  self.core.sensors['ph']=6.0;self.core.command('mix',dict(phMin=5.5,phMax=6.5,a=2,b=2,portion=1),'web-сервер')
  self.core.next=0;self.core.tick();self.core.next=0;self.core.tick()
  self.assertEqual(self.core.process['addedA'],1);self.assertEqual(self.core.process['addedB'],0);self.assertGreater(self.core.next-time.monotonic(),29)
  for _ in range(4):self.core.next=0;self.core.tick()
  self.assertEqual(self.core.process['kind'],'done')
 def test_physical_mock(self):
  cfg=dict(self.cfg,simulation=False,hardware_test_enabled=True,hardware_test_channels=['light1'])
  c=Controller(cfg,':memory:')
  class HW:
   def __init__(self):self.value=False
   def read(self,k):return None
   def read_switch(self,k):return self.value if k=='light1' else None
   def write(self,k,v):self.value=v;return True
  c.hardware=HW();c.tick();dispatch(c,1,7,1);self.assertIn('light1',c.pending);c.tick();self.assertTrue(c.snapshot()['actuators']['light1']);self.assertNotIn('light1',c.pending)
if __name__=='__main__':unittest.main()
