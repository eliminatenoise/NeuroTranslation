import {anatomyView,bones} from './shared.mjs';
import {handPose,jointNames,poseMatrices} from './hand.mjs';
import {loadModel,modes} from './model.mjs';
import {loadCases,cameraMethods,caseSeries,methods} from './recording.mjs';
import {drawAngleTrace} from './trace.mjs';

const byId=id=>document.getElementById(id);
const el=Object.fromEntries(['person','mode','method','side','joint','electrode','actual','predicted','time',
  'play','clock','angles','band','wrist','wrist-axis','trace','status','game','play-recorded','play-predicted'].map(id=>[id,byId(id)]));
const names={camera:'Finger angles from video',band:'Forearm electrodes','camera-band':'Angles and electrodes',
  'band-inertial':'Electrodes and wrist motion',all:'All recorded sensors',inertial:'Wrist motion'};
function options(select,items,preferred){
  select.replaceChildren(...items.map(([value,label])=>new Option(label,value)));
  if(items.some(([v])=>String(v)===String(preferred)))select.value=preferred;
}
function readings(list,rows){
  list.replaceChildren(...rows.map(([label,value])=>{
    const div=document.createElement('div'),term=document.createElement('dt'),entry=document.createElement('dd');
    term.textContent=label;entry.textContent=value;div.append(term,entry);return div;
  }));
}
async function file(url,type){
  const r=await fetch(url);if(!r.ok)throw Error('The hand geometry could not be opened.');return r[type]();
}
async function start(){
  const [model,{info,cases},rig,meta,buffer]=await Promise.all([loadModel(),loadCases(),
    file(new URL('hand-joints.json',import.meta.url),'json'),file(new URL('anatomy.json',bones),'json'),
    file(new URL('anatomy.bin',bones),'arrayBuffer')]);
  const parts=meta.parts.filter(p=>p.view==='hand'),scene={...meta,parts,codes:['WH'],steps:0};
  const views=['actual','predicted'].map(id=>{const matrices=new Float32Array(parts.length*16);
    return {matrices,view:anatomyView(el[id],'hand',scene,buffer,matrices,[])};});
  options(el.person,[...cases.keys()].map(n=>[n,'Recording '+n]));
  options(el.mode,modes.map(n=>[n,names[n]]),'camera');
  options(el.joint,jointNames.map((name,i)=>[i,name]),4);
  options(el.electrode,Array.from({length:8},(_,i)=>[i,'Position '+(i+1)]));
  options(el['wrist-axis'],['Rotation 1','Rotation 2','Rotation 3','Acceleration 1','Acceleration 2','Acceleration 3'].map((n,i)=>[i,n]));
  let rows=[],timer=null,inGame=false;
  function stop(){clearInterval(timer);timer=null;el.play.textContent='Play';}
  function draw(){
    if(!rows.length)return;
    const row=rows[Number(el.time.value)],method=el.method.value,side=el.side.value,p=row.p[method];
    const j=Number(el.joint.value),e=Number(el.electrode.value);
    [row.later,p].forEach((angles,i)=>{
      const pose=handPose(angles,info.angles_reference,'right');
      poseMatrices(rig,parts,pose.rightHand,views[i].matrices);
      views[i].view.draw({code:'WH'},{amount:0,side});
    });
    const deg=v=>v.toFixed(1)+'°';
    readings(el.angles,[['At issue',deg(row.obs[j])],['Forecast',deg(p[j])],
      ['Recorded 0.30 s later',deg(row.later[j])],['Absolute error',deg(Math.abs(p[j]-row.later[j]))]]);
    readings(el.band,[['Selected electrode at issue',Math.expm1(row.obs[23+e]).toFixed(2)+' ×'],
      ['Median at issue',Math.expm1(row.obs[17]).toFixed(2)+' ×'],
      ['Forecast median',Math.expm1(p[15]).toFixed(2)+' ×'],['Recorded median 0.30 s later',Math.expm1(row.later[17]).toFixed(2)+' ×']]);
    el.clock.textContent=(row.clock/1000).toFixed(2)+' s → '+((row.clock+300)/1000).toFixed(2)+' s';
    const axis=Number(el['wrist-axis'].value);
    readings(el.wrist,[['Mean at issue',row.obs[31+axis].toFixed(2)],['Root-mean-square amplitude at issue',Math.expm1(row.obs[37+axis]).toFixed(2)]]);
    drawAngleTrace(el.trace,rows,Number(el.time.value),j,method);
    document.body.dataset.sample=String(el.time.value);
  }
  function reload(){
    stop();const mode=el.mode.value;
    let chosen=el.method.value;
    if(!chosen||(mode!=='camera'&&cameraMethods.includes(chosen)))chosen=mode==='camera'?'calibrated':'attention';
    options(el.method,Object.entries(methods).filter(([n])=>(mode==='camera'||!cameraMethods.includes(n))&&(n!=='recent_error_blend'||cases.get(Number(el.person.value)).blendSettings)),chosen);
    rows=caseSeries(model,cases.get(Number(el.person.value)),mode);el.time.max=String(rows.length-1);el.time.value='0';draw();
  }
  for(const n of ['person','mode'])el[n].addEventListener('change',reload);
  for(const n of ['method','side','electrode','joint','wrist-axis'])el[n].addEventListener('change',draw);
  el.time.addEventListener('input',()=>{stop();draw();});
  el.play.onclick=()=>{
    if(timer){stop();return;}
    if(+el.time.value===rows.length-1)el.time.value='0';
    draw();el.play.textContent='Pause';
    timer=setInterval(()=>{if(+el.time.value===rows.length-1){stop();return;}el.time.value=String(+el.time.value+1);draw();},200);
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  window.addEventListener('resize',draw);
  function send(method){
    if(inGame)window.parent.postMessage({type:'ns-finger-replay',person:Number(el.person.value),
      side:el.side.value,method,mode:el.mode.value},location.origin);
  }
  el['play-recorded'].onclick=()=>send('recorded');el['play-predicted'].onclick=()=>send(el.method.value);
  window.addEventListener('message',e=>{
    if(e.source!==window.parent||e.origin!==location.origin)return;
    if(e.data==='ns-finger-game'){inGame=true;el.game.hidden=false;}
    if(e.data?.type==='ns-finger-error')el.status.textContent=String(e.data.message);
  });
  if(window.parent!==window)window.parent.postMessage('ns-finger-player-ready',location.origin);
  reload();el.status.textContent=views.every(v=>v.view.available)?'':'3D graphics are unavailable. The measurements and forecasts are shown above.';
  document.body.dataset.ready='1';
}
start().catch(error=>{el.status.textContent=error.message;});
