import {humanCameraForecast} from './runtime/human-camera.mjs';
import {bindMovementView} from './view-controls.mjs';
import {drawBody,drawDetail,fitImage} from './plot.mjs';

const get=id=>document.getElementById(id);
const det=[11,12,13,14,15,16,23,24,25,26,27,28];
const names=['Left shoulder','Right shoulder','Left elbow','Right elbow','Left wrist','Right wrist','Left hip','Right hip','Left knee','Right knee','Left ankle','Right ankle'];
const canvas=get('body'),frame=get('frame'),site=get('point'),method=get('method'),clip=get('clip');
let source=null,revision=0,angle=-.35,reveal=false,timer=null;
let markerPixels=[],reading=null,peak=null;
const startTilt=Math.atan2(.18,.98)*180/Math.PI,tiltScale=Math.hypot(.98,.18);
let tilt=startTilt,lift=[.98,.18];
function setTilt(degrees){
  tilt=Math.max(-89,Math.min(89,degrees));
  const r=tilt*Math.PI/180;
  lift=Math.abs(tilt-startTilt)<1e-9?[.98,.18]:[tiltScale*Math.cos(r),tiltScale*Math.sin(r)];
}
async function json(path){
  const r=await fetch(new URL(path,import.meta.url));
  if(!r.ok)throw Error('A recording file could not be opened.');
  return r.json();
}
// Preserve the 720 × 540 projection used by the released compact forecast.
function project(p){
  const scale=158/source.initial_body_radius_mm,cos=Math.cos(angle),sin=Math.sin(angle);
  return [360+scale*(p[0]*cos-p[1]*sin),275-scale*(p[2]*lift[0]+(p[0]*sin+p[1]*cos)*lift[1])];
}
function evaluate(f,j){
  const rows=Array.from({length:5},(_,i)=>{
    const k=f-4+i,xy=Array(33).fill(null);
    for(let p=0;p<12;p++)xy[det[p]]=project(source.xyz_mm[k][p]);
    return {t:source.time_s[k],xy};
  });
  const history=rows.map(row=>row.xy[det[j]]);
  const current=history.at(-1);
  const forecast=method.value==='human'?humanCameraForecast(rows,det[j]).position:current;
  const points=det.map(index=>rows.at(-1).xy[index]);
  // The later sample is an independent comparison, never a forecast input.
  const observed=reveal?project(source.later_xyz_mm[f][j]):null;
  const error=observed?Math.hypot(forecast[0]-observed[0],forecast[1]-observed[1]):null;
  return {points,history,current,forecast,observed,error,joint:j,name:names[j]};
}
const fmt=xy=>xy.map(n=>n.toFixed(1)).join(', ')+' px';
const clock=f=>source.time_s[f].toFixed(2)+' s';
function draw(){
  if(!source||!reading)return;
  markerPixels=drawBody(canvas,get('halo'),reading,controls.state);
  const {width,height}=canvas.getBoundingClientRect();
  get('outside').hidden=!markerPixels.some(([x,y])=>x<0||x>width||y<0||y>height);
  drawDetail(get('detail'),get('scale'),reading);
}
function calculate(){
  if(!source)return;
  const f=Number(frame.value),j=Number(site.value);
  reading=evaluate(f,j);
  const cos=Math.cos(angle),sin=Math.sin(angle);
  reading.depth=source.xyz_mm[f].map(([x,y,z])=>z*lift[1]-(x*sin+y*cos)*lift[0]);
  const {current,forecast,observed,error,name}=reading;
  get('site').textContent=name;
  get('selection').hidden=false;
  get('current').textContent=fmt(current);
  get('forecast').textContent=fmt(forecast);
  get('forecast').dataset.xy=JSON.stringify(forecast);
  get('key-later').hidden=get('later').hidden=get('observed').hidden=get('largest').hidden=!reveal;
  get('actual').textContent=observed?fmt(observed):'';
  get('observed').textContent=observed?'Forecast error '+error.toFixed(2)+' px':'';
  get('reveal').textContent=reveal?'Hide later position':'Reveal later position';
  get('reveal').setAttribute('aria-pressed',String(reveal));
  get('time').textContent=clock(f);
  frame.setAttribute('aria-valuetext',source.time_s[f].toFixed(3)+' seconds');
  get('previous').disabled=f<=Number(frame.min);
  get('next').disabled=f>=Number(frame.max);
  get('summary').textContent=peak?'The largest error for this marker was '+peak.error.toFixed(2)+' px at '+clock(peak.f)+' across '+(source.time_s.length-4)+' forecasts.':'';
  const label=name+' at '+clock(f)+'. Current '+fmt(current)+'. Forecast '+fmt(forecast)+'.';
  canvas.setAttribute('aria-label',label+(observed?' Cross at the later recording '+fmt(observed)+'. '+get('observed').textContent+'.':'')+' Choose a point with the Body point menu or tap a marker.');
  get('detail').setAttribute('aria-label',label+(observed?' Later '+fmt(observed)+'. '+get('observed').textContent+'.':''));
  draw();
}
function compareFrames(){
  if(!peak){
    const joint=Number(site.value);
    // Compare only the current recording, point, projection and forecasting rule.
    for(let f=Number(frame.min);f<=Number(frame.max);f++){
      const {error}=evaluate(f,joint);
      if(!peak||error>peak.error)peak={error,f};
    }
  }
}
function findLargest(){
  if(!source||!reveal)return;
  stop();
  compareFrames();
  frame.value=peak.f;
  calculate();
}
function stop(){
  if(timer!==null)clearInterval(timer);
  timer=null;get('play').textContent='Play recording';get('observed').setAttribute('aria-live','polite');
}
function resetProjection(){
  angle=-.35;setTilt(startTilt);peak=null;calculate();
}
function turn(dx,dy){
  angle+=dx;setTilt(tilt+dy);peak=null;calculate();
}
function pick(event){
  const rect=canvas.getBoundingClientRect();
  const x=event.clientX-rect.left,y=event.clientY-rect.top;
  let nearest=-1,radius=event.pointerType==='touch'?22:14;
  markerPixels.forEach(([px,py],i)=>{
    if(px<0||px>rect.width||py<0||py>rect.height)return;
    const d=Math.hypot(px-x,py-y);
    if(d<radius){nearest=i;radius=d;}
  });
  if(nearest<0)return;
  stop();
  if(Number(site.value)!==nearest){site.value=String(nearest);changeTask();}
}
function showChoices(){
  // Read the native options, including picks made directly on the figure.
  for(const control of [get('clip'),site,method]){
    const value=control.selectedOptions[0]?.text||'';
    get('value-'+control.id).textContent=value;
    if(source&&control!==site)get('selected-'+control.id).textContent=value;
  }
}
function changeTask(){
  showChoices();
  peak=null;reveal=false;calculate();
}
function clearReading(){
  markerPixels=[];reading=peak=null;reveal=false;
  frame.disabled=get('previous').disabled=get('next').disabled=get('play').disabled=get('reveal').disabled=true;
  frame.removeAttribute('aria-valuetext');
  for(const id of ['current','forecast','actual','observed','summary','scale','time'])get(id).textContent='';
  delete get('forecast').dataset.xy;
  get('site').textContent='Marker detail';
  get('selection').hidden=true;
  get('selected-clip').textContent=get('selected-method').textContent='';
  get('outside').hidden=get('halo').hidden=get('key-later').hidden=get('later').hidden=get('observed').hidden=get('largest').hidden=true;
  get('reveal').textContent='Reveal later position';
  get('reveal').setAttribute('aria-pressed','false');
  get('source').removeAttribute('href');
  for(const el of [canvas,get('detail')]){
    const c=el.getContext('2d');
    c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,el.width,el.height);
    el.setAttribute('aria-label','Waiting for a recording');
  }
}
// A guide and the viewer have separate history entries. Keep only the choices
// on this entry, so a fresh visit never inherits another visit's comparison.
function remember(){
  stop();
  const {zoom,panX,panY}=controls.state;
  const width=canvas.getBoundingClientRect().width||previousWidth;
  const cameraMotion=source&&reading?{
    file:clip.value,recording:source.source_sha256,site:site.value,method:method.value,
    frame:Number(frame.value),reveal,compared:!!peak,angle,tilt,
    zoom,panX,panY,width,panMode:controls.panMode
  }:null;
  try{history.replaceState({...history.state,cameraMotion},'');}
  catch{/* The guide still opens if the browser disallows history changes. */}
}
function returningView(examples){
  if(performance.getEntriesByType('navigation')[0]?.type!=='back_forward')return null;
  const v=history.state?.cameraMotion;
  if(!v)return null;
  const example=examples.find(c=>c.file===v.file);
  if(!example||!Number.isInteger(v.frame)||v.frame<4||v.frame>=example.frames||
     ![...site.options].some(o=>o.value===v.site)||![...method.options].some(o=>o.value===v.method)||
     ![v.reveal,v.compared,v.panMode].every(x=>typeof x==='boolean')||
     ![v.angle,v.tilt,v.zoom,v.panX,v.panY,v.width].every(Number.isFinite)||
     Math.abs(v.tilt)>89||v.zoom<.4||v.zoom>6||v.width<=0)return null;
  clip.value=v.file;site.value=v.site;method.value=v.method;
  return v;
}
async function choose(saved=null){
  stop();
  const rev=++revision;source=null;clearReading();showChoices();
  get('status').textContent='Loading recorded markers…';
  try{
    const file=clip.value;
    const r=await json(file);
    if(rev!==revision)return;
    if(file!==r.id+'.json')throw Error();
    source=r;showChoices();controls.resetOffsets();
    frame.disabled=get('play').disabled=get('reveal').disabled=false;
    frame.max=source.time_s.length-1;frame.value=4;
    get('source').href=source.source_url;
    get('status').textContent='';
    if(saved&&saved.recording===r.source_sha256&&saved.frame<r.time_s.length&&
       site.value===saved.site&&method.value===saved.method){
      angle=saved.angle;setTilt(saved.tilt);
      frame.value=saved.frame;reveal=saved.reveal;
      // A reader can step away from the largest error while keeping its summary.
      if(reveal&&saved.compared)compareFrames();
      const scale=(canvas.getBoundingClientRect().width||previousWidth)/saved.width;
      controls.frameImage(saved.zoom,saved.panX*scale,saved.panY*scale,saved.panMode);
      calculate();
    }else resetProjection();
  }catch(e){
    if(rev===revision){source=null;clearReading();get('status').textContent='Could not open this recording. Choose another recording or reload the page.';}
  }
}
for(const [j,n] of names.entries())site.add(new Option(n,String(j)));
site.value='5';
clip.onchange=()=>choose();site.onchange=method.onchange=changeTask;
get('left').onclick=()=>turn(-.20,0);
get('right').onclick=()=>turn(.20,0);
get('recover').onclick=get('fit').onclick=()=>{if(source)fitImage(canvas,controls,source.xyz_mm.flatMap(row=>row.map(project)));};
get('reveal').onclick=()=>{if(source){reveal=!reveal;peak=null;calculate();}};
get('largest').onclick=findLargest;
frame.oninput=()=>{stop();calculate();};
for(const [id,step] of [['previous',-1],['next',1]]){
  get(id).onclick=()=>{if(source){stop();frame.value=Number(frame.value)+step;calculate();}};
}
get('play').onclick=()=>{
  if(timer!==null){stop();return;}
  if(!source)return;
  if(frame.value===frame.max){frame.value=4;calculate();}
  get('observed').setAttribute('aria-live','off');
  get('play').textContent='Pause recording';
  timer=setInterval(()=>{
    if(Number(frame.value)>=Number(frame.max)){stop();return;}
    frame.value=Number(frame.value)+1;calculate();
  },1000/30);
};
const controls=bindMovementView(canvas,{
  enabled:()=>!!source,draw,pick,resetButton:get('reset'),
  orbit(dx,dy){turn(dx*Math.PI/180,dy);},home:resetProjection
});
const tools=document.querySelector('.tools');
tools.prepend(document.querySelector('.camera [role=group]'));
for(const link of document.querySelectorAll('nav a'))link.addEventListener('click',event=>{
  if(!event.defaultPrevented&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey)remember();
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
let previousWidth=canvas.getBoundingClientRect().width;
const observer=new ResizeObserver(()=>{
  const width=canvas.getBoundingClientRect().width;
  if(previousWidth && width && previousWidth!==width){
    const relative=width/previousWidth;
    controls.state.panX*=relative;controls.state.panY*=relative;
  }
  previousWidth=width||previousWidth;
  draw();
});
observer.observe(canvas);observer.observe(get('detail'));
try{
  const meta=await json('examples.json');
  for(const c of meta.examples)clip.add(new Option('CMU '+c.id,c.file));
  await choose(returningView(meta.examples));
}catch(e){get('status').textContent='Could not open the recording list. Reload the page to try again.';}
