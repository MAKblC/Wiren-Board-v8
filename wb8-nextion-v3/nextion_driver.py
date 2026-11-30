import struct,time,logging
from controller import RELAYS,SENSORS,Rejected
MAGIC=b'\xa5\x5a'; FRAME=19; END=b'\xff'*3
# A5 5A + page byte + opcode byte + two uint32 + sum uint32 + terminator (3 bytes)
# Only dedicated local wire. Explicit desired state, not toggle.
class Parser:
 def __init__(self):self.buf=bytearray()
 def feed(self,data):
  self.buf.extend(data);out=[]
  while True:
   i=self.buf.find(MAGIC)
   if i<0:self.buf[:]=self.buf[-1:] if self.buf.endswith(b'\xa5') else b'';break
   del self.buf[:i]
   if len(self.buf)<FRAME:break
   if self.buf[16:19]!=END:del self.buf[0];continue
   page,op,a,b,check=struct.unpack('<BBIII',self.buf[2:16]);del self.buf[:FRAME]
   if check==(page+op+a+b)&0xffffffff:out.append((page,op,a,b))
  return out

def dispatch(core,op,a,b):
 if op==0:return
 if op==1:
  if a>=len(RELAYS) or b not in (0,1):raise Rejected('Канал')
  core.command('relay',dict(device=RELAYS[a],state=bool(b)),'дисплей')
 elif op==2:
  if a>2:raise Rejected('Режим')
  core.command('mode',dict(mode=['auto','manual','check'][a]),'дисплей')
 elif op==3:core.command('day',dict(day=a),'дисплей')
 elif op==4:core.command('culture',dict(culture=a,week=b),'дисплей')
 elif op==5:
  if a>=1440 or b>=1440:raise Rejected('Время')
  fmt=lambda n:f'{n//60:02}:{n%60:02}'
  core.command('cycle',dict(day=fmt(a),night=fmt(b)),'дисплей')
 elif 10<=op<16:
  # signed int32, scale 100 for all sensor types
  signed=lambda n:struct.unpack('<i',struct.pack('<I',n))[0]/100
  core.command('limit',dict(sensor=SENSORS[op-10],min=signed(a),max=signed(b)),'дисплей')
 else:raise Rejected('Opcode')

def commands(s,page,error=False):
 # ASCII transport for static labels and numbers; Russian status labels are preloaded in HMI.
 out=[]
 def txt(k,v):out.append(f'{k}.txt="{str(v).encode('ascii','replace').decode().replace(chr(34), "").replace(chr(92), "")}"')
 def val(k,v):out.append(f'{k}.val={int(v)}')
 def color(k,v):out.append(f'{k}.pco={v}')
 from datetime import datetime
 t=datetime.fromisoformat(s['serverTime']); prefix=f'p{page}'
 # last command resets watchdog only after full snapshot
 if page==0:
  txt('tClock',t.strftime('%H:%M %d.%m.%Y'))
  for i,(k,u) in enumerate(zip(SENSORS,[' C',' %',' ppm',' %','',' mS/cm'])):
   v=s['sensors'][k];txt(f'tS{i}',('--' if v is None else f'{v:g}')+u);color(f'tS{i}',63488 if k in s['alarms'] else 65535)
  for i,k in enumerate(RELAYS):
   v=s['actuators'][k];pending=k in s.get('pending',[]);txt(f'bR{i}',f'K{i+1}:'+('~' if pending else '?' if v is None else '1' if v else '0'));color(f'bR{i}',2016 if v is True else 65535)
   val(f'r{i}',2 if pending else 1 if v is True else 0 if v is False else 2)
 elif page==1:
  val('nDay',s['day']);val('nMode',['auto','manual','check'].index(s['mode']));txt('tCycle',s['cycle']['day']+' - '+s['cycle']['night']);val('nCulture',s['culture']);val('nWeek',s['week'])
 elif page==2:
  for i,k in enumerate(SENSORS):txt(f'tL{i}',f'{s["limits"][k][0]:g} / {s["limits"][k][1]:g}')
 elif page==3:txt('qr0',s['webUrl'])
 else:return []
 val(f'nResult{page}',1 if error else 0);val(f'nAlive{page}',0);return out

class Nextion:
 def __init__(self,core,cfg):self.core=core;self.cfg=cfg
 def run(self):
  import serial
  while True:
   try:
    with serial.Serial(self.cfg['port'],self.cfg['baud'],timeout=.1,write_timeout=.5,exclusive=True) as ser:
     parser=Parser()
     while True:
      for page,op,a,b in parser.feed(ser.read(ser.in_waiting or 1)):
       if page>3:continue
       error=False
       with self.core.lock:
        self.core.display_at=time.monotonic()
        try:dispatch(self.core,op,a,b)
        except Rejected as e:
         error=True
         if op not in (2,3,4,5) and not 10<=op<16:self.core.log('Действие','Nextion',str(e),'дисплей','Отклонено')
        data=commands(self.core.snapshot(),page,error)
       time.sleep(.025) # converter must release line before reply
       for cmd in data:ser.write(cmd.encode('ascii')+END)
       ser.flush()
   except (OSError,serial.SerialException):
    logging.exception('Nextion serial');time.sleep(2)
