const sensors={temperature:['Температура воздуха','°C'],humidity:['Влажность','%'],water_temperature:['Температура раствора','°C'],ph:['Кислотность','pH'],ec:['Электропроводность','мСм/см'],water_level:['Уровень раствора','%']};
const devices={pump:'Циркуляционный насос',light:'Освещение',fan:'Вентиляция',aerator:'Аэрация'};
let states={},busy=false,connected=false;
for(const [key,[label,unit]] of Object.entries(sensors)){
 const el=document.createElement('div');el.className='card';el.innerHTML=`${label}<strong id="${key}">—</strong>${unit}`;document.querySelector('#sensors').append(el);
}
for(const [key,label] of Object.entries(devices)){
 const el=document.createElement('div');el.className='device';el.textContent=label;const b=document.createElement('button');b.id=key;b.disabled=true;b.textContent='—';b.onclick=()=>toggle(key);el.append(b);document.querySelector('#devices').append(el);
}
function show(){for(const key of Object.keys(devices)){const b=document.getElementById(key),v=states[key];b.disabled=busy||!connected||typeof v!=='boolean';b.textContent=typeof v!=='boolean'?'Нет данных':v?'ВКЛ':'ВЫКЛ';b.classList.toggle('active',v===true);}}
async function update(){try{const r=await fetch('/api/status',{cache:'no-store',signal:AbortSignal.timeout(3000)});if(!r.ok)throw Error();const d=await r.json();connected=d.connected;states=d.actuators;for(const k of Object.keys(sensors))document.getElementById(k).textContent=d.sensors[k]??'—';document.querySelector('#connection').textContent=d.simulation?'Симуляция — оборудование не подключено':connected?'MQTT подключён':'Нет связи с MQTT';}catch{connected=false;states={};for(const k of Object.keys(sensors))document.getElementById(k).textContent='—';document.querySelector('#connection').textContent='Нет связи с сервером';}show();}
async function toggle(key){if(busy||!connected||typeof states[key]!=='boolean')return;busy=true;show();try{const r=await fetch('/api/control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({device:key,state:!states[key]}),signal:AbortSignal.timeout(5000)});const d=await r.json();if(!r.ok)throw Error(d.error||r.status);document.querySelector('#message').textContent=r.status===202?'Команда отправлена; ожидается обратная связь':'Состояние симуляции изменено';}catch(e){document.querySelector('#message').textContent='Ошибка: '+e.message;}finally{await update();busy=false;show();}}
async function poll(){if(!busy){busy=true;try{await update();}finally{busy=false;show();}}setTimeout(poll,2000);}poll();
