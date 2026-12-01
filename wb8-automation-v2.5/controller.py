import datetime as dt, json, sqlite3, threading, time, math, uuid
from zoneinfo import ZoneInfo

SENSORS=['temperature','humidity','co2','water_level','ph','ec']
RELAYS=['pump','valve_supply','valve_drain','ph_up','ph_down','nutrient_a','nutrient_b','light1','light2','light3','fan','aerator']
LIMITS=dict(zip(SENSORS,[[20,26],[50,75],[400,1200],[20,100],[5.5,6.5],[1.2,2.2]]))
BOUNDS=dict(zip(SENSORS,[[-20,80],[0,100],[0,10000],[0,100],[0,14],[0,20]]))
class Rejected(ValueError): pass
class Controller:
 def __init__(self,cfg,db):
  self.cfg=cfg; self.lock=threading.RLock(); self.zone=ZoneInfo(cfg['timezone']); self.db=sqlite3.connect(db,check_same_thread=False)
  self.db.execute('create table if not exists settings (id integer primary key, data text)'); self.db.execute('create table if not exists events (id integer primary key, time text, type text, object text, value text, initiator text, status text)'); self.db.commit()
  self.state={'mode':'manual','limits':{k:v.copy() for k,v in LIMITS.items()},'schedule':[],'dayBase':0,'dayDate':self.now().date().isoformat(),'culture':0,'week':1,'cycle':{'day':'07:00','night':'19:00'}}
  row=self.db.execute('select data from settings where id=1').fetchone()
  if row:self.state.update(json.loads(row[0]))
  self.sensors=dict(zip(SENSORS,[24.5,65,650,75,6.8,1.8])) if cfg['simulation'] else dict.fromkeys(SENSORS)
  self.relays=dict.fromkeys(RELAYS,False if cfg['simulation'] else None); self.process={'kind':'idle','step':0}; self.next=0; self.last_sample=0; self.last_alarms=None; self.overrides={}; self.hardware=None; self.pending={}; self.pump_deadline=0; self.last_force_off=0; self.physical_alarms=set(); self.schedule_latch={}; self.physical_armed=False; self.physical_stopping=False; self.last_stop_attempt=0
  if not cfg['simulation']:self.state['mode']='check';self.save()
  self.log('Действие','Система','Запуск; незавершённые процессы не возобновляются','система','OK')
 def now(self):return dt.datetime.now(self.zone)
 def log(self,typ,obj,value,source='система',status='OK'):
  self.db.execute('insert into events(time,type,object,value,initiator,status) values(?,?,?,?,?,?)',(self.now().isoformat(),typ,obj,str(value),source,status)); self.db.commit()
 def save(self):
  self.db.execute('insert or replace into settings values(1,?)',(json.dumps(self.state,ensure_ascii=False),));self.db.commit()
 def water(self):
  v=self.sensors['water_level'];return isinstance(v,(int,float)) and math.isfinite(v) and v>=max(self.cfg['minimum_water'],self.state['limits']['water_level'][0]) and v<=100
 def alarms(self):
  return [k for k in SENSORS if self.sensors[k] is None or not self.state['limits'][k][0]<=self.sensors[k]<=self.state['limits'][k][1]]
 def relay(self,k,v,source='система'):
  if v and k=='pump' and not self.water():raise Rejected('Защита уровня воды')
  if self.relays[k]!=v:self.relays[k]=v;self.log('Команда',k,'ВКЛ' if v else 'ВЫКЛ',source)
 def stop(self):
  for k in RELAYS:self.relay(k,False)
  self.process={'kind':'idle','step':0};self.overrides.clear()
 def snapshot(self):
  with self.lock:
   return dict(self.state,apiVersion=2.5,connected=True,simulation=self.cfg['simulation'],serverTime=self.now().isoformat(),timezone=self.cfg['timezone'],day=max(0,self.state['dayBase']+(self.now().date()-dt.date.fromisoformat(self.state['dayDate'])).days),sensors=self.sensors.copy(),actuators=self.relays.copy(),process=self.process.copy(),alarms=self.alarms(),cultures=self.cfg['cultures'],webUrl=self.cfg['web_url'],minimumWater=self.cfg['minimum_water'],hardwareAutomationEnabled=self.auto_enabled(),hardwareArmed=self.physical_armed,controlEnabled=self.cfg['simulation'] or bool(self.cfg.get('allow_hardware_control') and self.cfg.get('hardware_test_enabled')) or self.auto_enabled(),processControlEnabled=self.cfg['simulation'],testChannels=RELAYS if self.cfg['simulation'] else self.cfg.get('hardware_test_channels',[]) if self.cfg.get('hardware_test_enabled') else [],pending=list(self.pending))
 def command(self,action,d,source):
  with self.lock:
   try:
    result=self.apply(action,d,source);self.save();self.log('Режим' if action=='mode' else 'Уставка' if action in ('limits','limit','day','culture','cycle','schedule','schedule/delete') else 'Действие',action,json.dumps(d,ensure_ascii=False),source,result or 'OK')
   except (ValueError,TypeError,KeyError,OverflowError) as e:
    self.log('Действие',action,json.dumps(d,ensure_ascii=False),source,'Отклонено: '+str(e));raise Rejected(str(e)) from e
 def apply(self,a,d,source):
  if a in ('mix','drain') and not self.cfg['simulation']:raise Rejected('Реальный замес и слив пока запрещены: требуется проверка гидравлики и калибровка')
  if a=='stop' and not self.cfg['simulation']:
   self.physical_stop();return 'Остановка запрошена; проверьте обратную связь'
  if a=='relay' and not self.cfg['simulation']:return self.physical_relay(d,source)
  if a=='mode':
   if d['mode'] not in ('auto','manual','check'):raise Rejected('Режим')
   if self.cfg['simulation']:self.stop()
   else:
    if d['mode']=='auto':
     if not self.auto_enabled():raise Rejected('Аппаратная автоматика не разрешена конфигурацией')
     if not self.hardware or not self.auto_channels() or self.physical_stopping or self.pending or any(self.relays[k] is not False for k in self.permitted_channels()):raise Rejected('Сначала подтвердите отключение всех автоматических каналов')
     self.physical_armed=True;self.schedule_latch.clear();self.overrides.clear()
    else:self.physical_stop()
   self.state['mode']=d['mode']
  elif a=='day':
   n=d['day'];
   if type(n)!=int or not 0<=n<=100:raise Rejected('День 0–100')
   self.state.update(dayBase=n,dayDate=self.now().date().isoformat())
  elif a=='culture':
   c,w=d['culture'],d['week']
   if type(c)!=int or not 0<=c<len(self.cfg['cultures']) or type(w)!=int or not 1<=w<=self.cfg['cultures'][c]['weeks']:raise Rejected('Культура/неделя вне карты')
   card=self.cfg['cultures'][c].get('cards',{}).get(str(w))
   if card:self.state['limits']=self.validate_limits(card['limits'])
   self.state.update(culture=c,week=w)
  elif a=='cycle':
   day,night=d['day'],d['night'];self.clock(day);self.clock(night)
   if day==night:raise Rejected('Время дня и ночи совпадает')
   self.state['cycle']={'day':day,'night':night}
  elif a=='limits':self.state['limits']=self.validate_limits(d['limits'])
  elif a=='limit':
   lim=dict(self.state['limits']);lim[d['sensor']]=[d['min'],d['max']];self.state['limits']=self.validate_limits(lim)
  elif a=='schedule':
   k=d['device'];s,e=d['start'],d['end'];self.clock(s);self.clock(e)
   if k not in ('pump','light1','light2','light3') or s==e:raise Rejected('Расписание')
   self.state['schedule'].append(dict(id=uuid.uuid4().hex,device=k,start=s,end=e));self.overrides.pop(k,None)
  elif a=='schedule/delete':
   removed=[r for r in self.state['schedule'] if r['id']==d['id']]
   self.state['schedule']=[r for r in self.state['schedule'] if r['id']!=d['id']];self.overrides.clear()
   if self.cfg['simulation'] and self.process['kind'] not in ('mix','drain'):
    for r in removed:
     if not any(x['device']==r['device'] for x in self.state['schedule']):self.relay(r['device'],False,source)
  elif a=='relay':
   k,v=d['device'],d['state'];
   if k not in RELAYS or type(v)!=bool:raise Rejected('Канал/состояние')
   if k in RELAYS[3:7]:raise Rejected('Дозаторы только в алгоритме замеса')
   if self.process['kind'] in ('mix','drain'):raise Rejected('Сначала остановите процесс')
   if v and k in ('valve_supply','valve_drain') and self.relays['valve_drain' if k=='valve_supply' else 'valve_supply']:raise Rejected('Взаимная блокировка клапанов')
   self.relay(k,v,source);self.overrides[k]=v
  elif a=='stop':self.stop();self.state['mode']='check'
  elif a in ('mix','drain'):
   if not self.water() or self.process['kind'] in ('mix','drain'):raise Rejected('Уровень воды или активный процесс')
   if a=='mix':
    lo,hi,x,y,p=[float(d[k]) for k in ('phMin','phMax','a','b','portion')]
    if not (0<=lo<hi<=14 and 0<p<=x==y<=100):raise Rejected('Параметры замеса')
    if self.sensors['ph'] is None:raise Rejected('Нет pH')
   self.stop()
   if a=='drain':self.relay('valve_drain',True);self.relay('pump',True);self.process={'kind':'drain','step':0};self.next=time.monotonic()+3
   else:
    self.state['mode']='auto';self.state['limits']['ph']=[lo,hi];self.relay('pump',True);self.process={'kind':'mix','step':1,'phMin':lo,'phMax':hi,'total':x,'portion':p,'addedA':0,'addedB':0,'turn':'A','next':int(time.time()*1000)+1000};self.next=time.monotonic()+1
  else:raise Rejected('Неизвестная команда')
 @staticmethod
 def clock(v):
  if not isinstance(v,str) or len(v)!=5 or dt.datetime.strptime(v,'%H:%M').strftime('%H:%M')!=v:raise Rejected('Время HH:MM')
 def validate_limits(self,limits):
  out={}
  for k in SENSORS:
   a,b=map(float,limits[k]);lo,hi=BOUNDS[k]
   if not lo<=a<b<=hi:raise Rejected('Уставка '+k)
   out[k]=[a,b]
  return out
 def auto_enabled(self):
  return bool(not self.cfg['simulation'] and self.cfg.get('allow_hardware_control') and self.cfg.get('hardware_automation_enabled') and self.cfg.get('hardware_watchdog_confirmed'))
 def auto_channels(self):
  return [k for k in self.cfg.get('automation_channels',[]) if k in ('pump','light1','light2','light3') and self.cfg['actuators'].get(k)] if self.auto_enabled() else []
 def permitted_channels(self):
  return set(self.auto_channels()) | (set(self.cfg.get('hardware_test_channels',[])) & set(RELAYS) if self.cfg.get('hardware_test_enabled') and self.cfg.get('allow_hardware_control') else set())
 def physical_stop(self):
  self.physical_armed=False;self.physical_stopping=True;self.state['mode']='check';self.overrides.clear();self.schedule_latch.clear();self.pump_deadline=0
  if self.hardware:
   for k in self.permitted_channels():
    self.hardware.write(k,False);self.pending[k]=(False,time.monotonic()+3,'система')
 def physical_relay(self,d,source,automatic=False):
  k,v=d['device'],d['state'];allowed=self.auto_channels() if automatic else self.cfg.get('hardware_test_channels',[])
  if self.physical_stopping and v:raise Rejected('Ожидание отключения')
  if self.physical_armed and not automatic:raise Rejected('Для ручной проверки сначала выйдите из автоматики')
  if not self.cfg.get('allow_hardware_control') or not (self.auto_enabled() if automatic else self.cfg.get('hardware_test_enabled')) or not self.hardware or k not in RELAYS or k not in allowed or type(v)!=bool:raise Rejected('Стендовый канал не разрешён')
  if k in RELAYS[3:7] and v:raise Rejected('Дозаторы: включение запрещено до калибровки')
  if k in self.pending:raise Rejected('Ожидание подтверждения предыдущей команды')
  if v and self.relays[k] is None:raise Rejected('Нет обратной связи реле')
  if k=='pump' and v:
   if not self.water():raise Rejected('Нет достоверного уровня воды')
   if not self.cfg.get('pump_interlock_confirmed'):raise Rejected('Не подтверждена аппаратная защита')
   duration=min(3600,max(1,float(self.cfg.get('max_pump_run_seconds',900)))) if automatic else min(30,max(1,float(self.cfg.get('pump_test_seconds',5))))
  if k in ('valve_supply','valve_drain') and v:
   other='valve_drain' if k=='valve_supply' else 'valve_supply'
   if self.relays[other] is not False or other in self.pending:raise Rejected('Противоположный клапан не подтверждён закрытым')
  if not self.hardware.write(k,v):raise Rejected('Команда MQTT не принята')
  if k=='pump':self.pump_deadline=time.monotonic()+duration if v else 0
  self.pending[k]=(v,time.monotonic()+3,source)
  self.log('Команда',k,'ВКЛ' if v else 'ВЫКЛ',source,'Отправлено MQTT; ожидание обратной связи')
  return 'Принято; ожидание обратной связи'
 def physical_tick(self,now):
  allowed=self.permitted_channels()
  if not allowed:return
  if self.physical_stopping:
   if all(self.relays[k] is False and k not in self.pending for k in allowed):self.physical_stopping=False
   elif now-self.last_stop_attempt>=1:
    self.last_stop_attempt=now
    for k in allowed:
     if self.relays[k] is not False:self.hardware.write(k,False)
  for k,(v,deadline,source) in list(self.pending.items()):
   if self.relays[k] is v:
    del self.pending[k];self.log('Команда',k,'ВКЛ' if v else 'ВЫКЛ',source,'Состояние реле подтверждено')
   elif now>=deadline:
    del self.pending[k];self.log('Авария',k,'Нет подтверждения команды',source,'Тайм-аут')
    if v:
     self.hardware.write(k,False)
     if k=='pump':self.pump_deadline=0
  if 'pump' not in allowed:return
  # Force OFF on unsafe/unknown level, at startup, and after the limited test window.
  unsafe=not self.water() or now>=self.pump_deadline
  if unsafe and (self.relays['pump'] is not False or self.pending.get('pump',(False,))[0]):
   if now-self.last_force_off>=1:
    self.last_force_off=now;ok=self.hardware.write('pump',False);self.pending.pop('pump',None)
    if 'pump' not in self.physical_alarms:
     self.log('Авария','pump','Принудительный STOP: уровень/таймер/старт','система','Команда отправлена' if ok else 'Нет связи; требуется аппаратная защита');self.physical_alarms.add('pump')
  elif self.relays['pump'] is False:self.physical_alarms.discard('pump')
 def run_physical_schedule(self):
  if not self.physical_armed or self.physical_stopping or self.state['mode']!='auto':return
  if not self.hardware.is_connected():
   self.physical_stop();self.save();self.log('Авария','Автоматика','Потеря MQTT; требуется повторное разрешение','система','STOP');return
  t=self.now().strftime('%H:%M')
  for k in self.auto_channels():
   rows=[r for r in self.state['schedule'] if r['device']==k]
   desired=any(r['start']<=t<r['end'] if r['start']<r['end'] else t>=r['start'] or t<r['end'] for r in rows)
   previous=self.schedule_latch.get(k,False)
   if not desired:
    self.schedule_latch[k]=False
    if self.relays[k] is not False and k not in self.pending:self.hardware.write(k,False);self.pending[k]=(False,time.monotonic()+3,'система')
   elif not previous:
    self.schedule_latch[k]=True
    try:self.physical_relay({'device':k,'state':True},'система',automatic=True)
    except Rejected as e:self.log('Авария',k,str(e),'система','Пропуск события')
 def tick(self):
  with self.lock:
   now=time.monotonic()
   if self.hardware:
    self.sensors={k:self.hardware.read(k) for k in SENSORS};self.relays={k:self.hardware.read_switch(k) for k in RELAYS};self.physical_tick(now);self.run_physical_schedule()
   if self.cfg['simulation']:
    if not self.water() and (self.relays['pump'] or self.process['kind'] in ('mix','drain')):
     self.stop();self.state['mode']='check';self.save();self.log('Авария','pump','Отключение по уровню')
    p=self.process
    if now>=self.next and p['kind']=='drain':self.sensors['water_level']=max(0,self.sensors['water_level']-5);self.next=now+3
    elif now>=self.next and p['kind']=='mix':
     if p['step']==1:
      v=self.sensors['ph']
      if v is None:self.stop();self.log('Авария','ph','Нет данных')
      elif p['phMin']<=v<=p['phMax']:p['step']=2;self.next=now
      else:self.sensors['ph']=round(v+max(-.1,min(.1,(p['phMin']+p['phMax'])/2-v)),3);self.next=now+3;self.log('Действие','ph','Имитация коррекции')
     elif p['addedA']>=p['total'] and p['addedB']>=p['total']:self.stop();self.process={'kind':'done','step':3};self.log('Действие','Замес','Завершён')
     else:
      k='added'+p['turn'];amount=min(p['portion'],p['total']-p[k]);p[k]=min(p['total'],round(p[k]+amount,8));self.log('Действие',k,f'Имитация {amount} мл');p['turn']='B' if p['turn']=='A' else 'A';self.next=now+30
     if self.process['kind']=='mix':p['next']=int((time.time()+max(0,self.next-now))*1000)
    if self.state['mode']!='check' and self.process['kind'] not in ('mix','drain'):
     t=self.now().strftime('%H:%M')
     for k in ('pump','light1','light2','light3'):
      rows=[r for r in self.state['schedule'] if r['device']==k]
      if rows and k not in self.overrides:self.relay(k,(k!='pump' or self.water()) and any(r['start']<=t<r['end'] if r['start']<r['end'] else t>=r['start'] or t<r['end'] for r in rows))
   alarms=self.alarms()
   if alarms!=self.last_alarms:self.log('Отклонение','Датчики',', '.join(alarms) or 'Норма');self.last_alarms=alarms
   if now-self.last_sample>=self.cfg['sample_seconds']:self.log('Измерение','Датчики',json.dumps(self.sensors));self.last_sample=now
 def events(self,filters):
  with self.lock:
   rows=self.db.execute('select time,type,object,value,initiator,status from events order by id desc').fetchall()
  out=[]
  for t,typ,obj,v,src,st in rows:
   if filters.get('type') and typ!=filters['type']:continue
   if filters.get('from') and t[:10]<filters['from']:continue
   if filters.get('to') and t[:10]>filters['to']:continue
   msg=f'{obj}: {v}';
   if filters.get('q','').lower() not in (msg+' '+src+' '+st).lower():continue
   out.append(dict(time=t,type=typ,object=obj,value=v,initiator=src,status=st,message=msg))
  return out
