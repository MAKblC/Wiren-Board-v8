'use strict';
// Демонстрационное состояние. Для реального контроллера замените функции
// readStatus() и sendCommand() запросами к вашему серверному API.
const $ = id => document.getElementById(id);
const state = {mode:'Ручной',running:false,relays:[false,false,false,false],output:50,temperature:24.5,humidity:65,pressure:101.3,level:75,min:20,max:28,alerts:true,time:'08:00',profile:'Основной'};
const history = Array.from({length:30},(_,i)=>24+Math.sin(i/4)*0.7);
const events=[];
function log(object,action,status='OK'){
  events.unshift({time:new Date().toLocaleTimeString('ru-RU'),object,action,status});
  if(events.length>100)events.pop();
  $('log').replaceChildren(...events.map(e=>{const tr=document.createElement('tr');for(const v of Object.values(e)){const td=document.createElement('td');td.textContent=v;tr.append(td)}return tr}));
}
async function readStatus(){return {...state,relays:[...state.relays]};}
async function sendCommand(command,value){
  switch(command){
    case 'relay': state.relays[value.index]=value.on;break;
    case 'allOff': state.relays.fill(false);break;
    case 'mode': state.mode=value;if(value==='Остановлен'){state.running=false;state.relays.fill(false)}break;
    case 'run': state.running=value;if(!value){state.relays.fill(false);state.mode='Остановлен'}else if(state.mode==='Остановлен')state.mode='Ручной';break;
    case 'output': state.output=value;break;
    case 'settings': Object.assign(state,value);break;
    case 'reset': state.running=false;state.relays.fill(false);state.output=0;state.mode='Остановлен';$('output').value=0;$('outputValue').textContent='0 %';break;
    default: throw Error('Неизвестная команда');
  }
  log(command,typeof value==='object'?JSON.stringify(value):String(value??'Выполнено'));
}
async function refresh(){
  const s=await readStatus();
  for(const key of ['temperature','humidity','pressure','level'])$(key).textContent=s[key];
  $('levelBar').value=s.level;$('mode').textContent=s.mode;$('runState').textContent=s.running?'Работает':'Остановлен';$('appliedOutput').textContent=s.output+' %';
  document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===s.mode)));
  document.querySelectorAll('.switch').forEach((b,i)=>{b.setAttribute('aria-checked',String(s.relays[i]));b.previousElementSibling.querySelector('small').textContent=s.relays[i]?'Включён':'Выключен';b.disabled=s.mode==='Остановлен'});
  const bad=s.temperature<s.min||s.temperature>s.max;$('tempStatus').textContent=bad?'Отклонение':'Норма';$('tempStatus').classList.toggle('bad',bad);
  $('notice').classList.toggle('warning',bad&&s.alerts);$('notice').textContent=bad&&s.alerts?'Внимание: температура вне уставок (демо).':'Демонстрационный режим: команды не отправляются оборудованию.';
}
async function command(name,value){try{await sendCommand(name,value);await refresh()}catch(e){log(name,e.message,'Ошибка');$('notice').textContent=e.message}}
for(let i=0;i<4;i++){const row=document.createElement('div');row.className='relay';const label=document.createElement('div');label.textContent='Канал '+(i+1);label.append(document.createElement('small'));const b=document.createElement('button');b.className='switch';b.type='button';b.setAttribute('role','switch');b.setAttribute('aria-label','Канал '+(i+1));b.addEventListener('click',()=>command('relay',{index:i,on:!state.relays[i]}));row.append(label,b);$('relays').append(row)}
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>command('mode',b.dataset.mode));$('allOff').onclick=()=>command('allOff');$('start').onclick=()=>command('run',true);$('stop').onclick=()=>command('run',false);$('reset').onclick=()=>command('reset');$('output').oninput=e=>$('outputValue').textContent=e.target.value+' %';$('applyOutput').onclick=()=>command('output',Number($('output').value));
$('settings').onsubmit=e=>{e.preventDefault();const min=Number($('min').value),max=Number($('max').value);if(min>=max){$('max').setCustomValidity('Максимум должен быть больше минимума');$('max').reportValidity();return}command('settings',{min,max,time:$('time').value,profile:$('profile').value,alerts:$('alerts').checked})};['min','max'].forEach(id=>$(id).oninput=()=>$('max').setCustomValidity(''));
$('clearLog').onclick=()=>{events.length=0;$('log').replaceChildren();log('Журнал','Очищен')};
function drawChart(){const lo=Math.floor(Math.min(...history)-1),hi=Math.ceil(Math.max(...history)+1),x=i=>45+i*580/(history.length-1),y=v=>155-(v-lo)*135/(hi-lo);let grid='';for(let i=0;i<=4;i++){const v=lo+(hi-lo)*i/4;grid+=`<line x1="45" x2="625" y1="${y(v)}" y2="${y(v)}" stroke="#34464d"/><text x="38" y="${y(v)+4}" text-anchor="end" fill="#a5b5bb" font-size="11">${v.toFixed(1)}</text>`}$('chart').innerHTML=grid+`<polyline fill="none" stroke="#51d58b" stroke-width="2.5" points="${history.map((v,i)=>`${x(i)},${y(v)}`).join(' ')}"/><text x="45" y="180" fill="#a5b5bb" font-size="11">30 измерений назад</text><text x="625" y="180" text-anchor="end" fill="#a5b5bb" font-size="11">Сейчас</text>`}
function sample(){state.temperature=+(23+Math.random()*6).toFixed(1);state.humidity=Math.round(55+Math.random()*15);state.pressure=+(100+Math.random()*2).toFixed(1);state.level=Math.round(65+Math.random()*15);history.push(state.temperature);history.shift();drawChart();refresh()}
$('sample').onclick=()=>{sample();log('Датчики','Обновлены')};function clock(){$('clock').textContent=new Date().toLocaleString('ru-RU')}clock();setInterval(clock,1000);setInterval(sample,5000);drawChart();refresh();log('Система','Демонстрация запущена');
