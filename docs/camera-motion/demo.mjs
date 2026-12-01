import {humanCameraForecast} from './runtime/human-camera.mjs';
const get=id=>document.getElementById(id);
const det=[11,12,13,14,15,16,23,24,25,26,27,28],bones=[[0,1],[0,2],[2,4],[1,3],[3,5],[0,6],[1,7],[6,7],[6,8],[8,10],[7,9],[9,11]];
const names=['Left shoulder','Right shoulder','Left elbow','Right elbow','Left wrist','Right wrist','Left hip','Right hip','Left knee','Right knee','Left ankle','Right ankle'];
let source,revision=0,angle=-.35,pressed=null,reveal=false,timer=null;
async function json(path){const r=await fetch(new URL(path,import.meta.url));if(!r.ok)throw Error('A recording file could not be opened.');return r.json();}
function project(p){
  const scale=158/source.initial_body_radius_mm,cos=Math.cos(angle),sin=Math.sin(angle);
  return [360+scale*(p[0]*cos-p[1]*sin),275-scale*(p[2]*.98+(p[0]*sin+p[1]*cos)*.18)];
}
function calculate(){
  if(!source)return;
  const f=Number(get('frame').value),j=Number(get('point').value);
  const rows=Array.from({length:5},(_,i)=>{const k=f-4+i,xy=Array(33).fill(null);
    for(let p=0;p<12;p++)xy[det[p]]=project(source.xyz_mm[k][p]);
    return {t:source.time_s[k],xy};});
  const current=rows.at(-1).xy[det[j]],model=get('method').value;
  const forecast=model==='human'?humanCameraForecast(rows,det[j]).position:current;
  const observed=project(source.later_xyz_mm[f][j]);
  const cv=get('body'),ctx=cv.getContext('2d');
  ctx.clearRect(0,0,cv.width,cv.height);const points=det.map(i=>rows.at(-1).xy[i]);
  ctx.lineCap='round';ctx.lineWidth=3;ctx.strokeStyle='#5e7771';
  for(const [l,r] of bones){ctx.beginPath();ctx.moveTo(...points[l]);ctx.lineTo(...points[r]);ctx.stroke();}
  for(const [k,p] of points.entries()){ctx.fillStyle=k===j?'#202c2a':'#879d96';ctx.beginPath();ctx.arc(...p,k===j?5.5:3.8,0,Math.PI*2);ctx.fill();}
  ctx.lineWidth=2.5;ctx.strokeStyle='#007866';ctx.setLineDash([5,4]);ctx.beginPath();ctx.moveTo(...current);ctx.lineTo(...forecast);ctx.stroke();ctx.setLineDash([]);
  ctx.beginPath();ctx.arc(...forecast,8,0,Math.PI*2);ctx.stroke();
  if(reveal){const [x,y]=observed;ctx.strokeStyle='#a94c12';ctx.beginPath();ctx.moveTo(x-6,y-6);ctx.lineTo(x+6,y+6);ctx.moveTo(x+6,y-6);ctx.lineTo(x-6,y+6);ctx.stroke();}
  const fmt=v=>v.map(n=>n.toFixed(1)).join(', ');
  const err=Math.hypot(forecast[0]-observed[0],forecast[1]-observed[1]);
  get('forecast').textContent=fmt(forecast)+' px';get('forecast').dataset.xy=JSON.stringify(forecast);
  get('observed').textContent=reveal?'Later position · '+fmt(observed)+' px. Forecast error · '+err.toFixed(2)+' px.':'';
  get('reveal').textContent=reveal?'Hide later position':'Reveal later position';get('reveal').setAttribute('aria-pressed',String(reveal));
  get('time').textContent=source.time_s[f].toFixed(2)+' s';
}
function stop(){if(timer!==null)clearInterval(timer);timer=null;get('play').textContent='Play recording';}
async function choose(){
  stop();const rev=++revision;source=null;get('status').textContent='Loading recorded markers…';
  try{const r=await json(get('clip').value);if(rev!==revision)return;source=r;reveal=false;angle=-.35;
    get('frame').max=source.time_s.length-1;get('frame').value=4;
    get('source').href=source.source_url;get('status').textContent='';calculate();}
  catch(e){if(rev===revision)get('status').textContent=e.message;}
}
for(const [j,n] of names.entries())get('point').add(new Option(n,String(j)));get('point').value='5';
get('clip').onchange=choose;get('point').onchange=get('method').onchange=()=>{reveal=false;calculate();};
get('frame').oninput=calculate;get('left').onclick=()=>{angle-=.20;calculate();};get('right').onclick=()=>{angle+=.20;calculate();};
get('reset').onclick=()=>{angle=-.35;calculate();};get('reveal').onclick=()=>{if(source){reveal=!reveal;calculate();}};
get('play').onclick=()=>{if(timer!==null){stop();return;}if(!source)return;
  if(get('frame').value===get('frame').max)get('frame').value=4;
  get('play').textContent='Pause recording';timer=setInterval(()=>{if(Number(get('frame').value)>=Number(get('frame').max)){stop();return;}
    get('frame').value=Number(get('frame').value)+1;calculate();},1000/30);};
const cv=get('body');cv.onpointerdown=e=>{pressed=e.clientX;cv.setPointerCapture(e.pointerId);};
cv.onpointermove=e=>{if(pressed===null)return;angle+=(e.clientX-pressed)*.009;pressed=e.clientX;calculate();};
cv.onpointerup=cv.onpointercancel=cv.onlostpointercapture=()=>{pressed=null;};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
try{const meta=await json('examples.json');
  for(const c of meta.examples)get('clip').add(new Option('CMU '+c.id,c.file));
  await choose();
}catch(e){get('status').textContent=e.message;}
