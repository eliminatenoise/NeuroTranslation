import {loadForecaster} from './forecast.mjs';
import {optical, phone, referenceLegs} from './draw.mjs';

const el=id=>document.getElementById(id);
let predict, bones, catalog, item, inputs, position=0, revealed=false, timer=null, generation=0;
const cases=new Map();
const selectedKnee=()=>Number(el('knee').value);
const mm=v=>Number.isFinite(v)?(v>0?'+':'')+v.toFixed(2)+' mm':'Unavailable';
function stop() {
  clearTimeout(timer);timer=null;el('play').textContent='Play';el('play').setAttribute('aria-pressed','false');
}
function showMeasurement(value){
  revealed=value;el('reveal').setAttribute('aria-pressed',String(value));
  el('reveal').textContent=value?'Hide measurement':'Reveal measurement';
}
function current() {
  if(!item)return null;
  const row=item.frames[position], knee=selectedKnee(), reading=row.knees[knee];
  if(!reading)return {row,knee};
  const start=reading.input*512, tokens=inputs.subarray(start,start+512);
  const outputs=predict(tokens,reading.recent,reading.phase);
  const method=el('method').value;
  const value=method==='native'?reading.native:method==='frozen_native'?reading.frozen_native:outputs[method];
  return {row,knee,reading,tokens,value,method};
}
function display() {
  const c=current();
  if(!c)return;
  const {row,knee,reading,value,method}=c;
  const angle=Number(el('angle').value), later=reading?.reference;
  el('degrees').textContent=angle+'°';
  optical(el('optical'),row,item.center,angle,knee,value,revealed,el('bones').checked?bones:null);
  phone(el('phone'),row,item,knee);
  el('frame').value=position;
  el('forecast').textContent=mm(value);
  el('actual').textContent=revealed?mm(later):'Hidden';
  el('error').textContent=revealed&&Number.isFinite(later)&&Number.isFinite(value)?Math.abs(value-later).toFixed(2)+' mm':'—';
  el('measured-key').hidden=!(revealed&&Number.isFinite(later));
  el('reveal').disabled=!Number.isFinite(later);
  el('save').disabled=!reading;
  el('view').textContent=item.view==='front'?'Front view':'Side view';
  el('phone-time').textContent='Last input position at '+(row.phoneFrame/30).toFixed(2)+' s.';
  el('time').textContent='Participant '+item.person+' · forecast issued at '+(row.frame/30).toFixed(2)+' s for '+((row.frame+4)/30).toFixed(2)+' s on the phone clock.';
  el('status').textContent=!reading?'A continuous, confident knee track is missing at this time.':
    method==='native'||method==='frozen_native'?'Saved forecast from the full three-pass Research Edition.':
    'Calculated on this device. Positive values mean upward movement.';
}
async function openCase(id) {
  stop();showMeasurement(false);
  const version=++generation;item=null;inputs=null;
  el('status').textContent='Loading the recording.';el('local-result').textContent='';
  for(const n of ['play','frame','reveal','save'])el(n).disabled=true;
  try {
    if(!cases.has(id)){
      const [js,bin]=await Promise.all([fetch('./cases/'+id+'.json'),fetch('./cases/'+id+'.bin')]);
      if(!js.ok||!bin.ok)throw Error('The recording files could not be opened.');
      const data=await js.json(), bytes=await bin.arrayBuffer();
      const digest=await crypto.subtle.digest('SHA-256',bytes);
      const hash=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
      if(hash!==data.inputSha256||bytes.byteLength%2048)throw Error('The camera measurements are incomplete.');
      cases.set(id,{data,values:new Float32Array(bytes)});
    }
    if(version!==generation)return;
    ({data:item,values:inputs}=cases.get(id));
    position=0;
    el('frame').max=item.frames.length-1;
    if(!item.frames[0].knees[selectedKnee()]&&item.frames[0].knees[1-selectedKnee()])el('knee').value=String(1-selectedKnee());
    for(const n of ['play','frame'])el(n).disabled=false;
    display();
  }catch(error){if(version===generation)el('status').textContent=error.message;}
}
function play(){
  if(timer!==null){stop();return;}
  if(!item)return;
  if(position===item.frames.length-1)position=0;
  el('play').textContent='Pause';el('play').setAttribute('aria-pressed','true');
  const start=performance.now(), first=item.frames[position].frame;
  function tick() {
    const f=first+(performance.now()-start)*.03;
    while(position<item.frames.length-1 && item.frames[position+1].frame<=f)position++;
    display();
    if(position===item.frames.length-1){stop();return;}
    timer=setTimeout(tick,Math.max(5,(item.frames[position+1].frame-f)*1000/30));
  }
  tick();
}
el('record').onchange=()=>openCase(el('record').value);
el('frame').oninput=()=>{stop();position=Number(el('frame').value);display();};
el('knee').onchange=()=>{showMeasurement(false);display();};
el('method').onchange=display;el('bones').onchange=display;el('angle').oninput=display;
el('play').onclick=play;el('reveal').onclick=()=>{showMeasurement(!revealed);display();};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
let drag;
const surface=el('optical');
surface.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag={id:e.pointerId,x:e.clientX,angle:Number(el('angle').value)};surface.setPointerCapture(e.pointerId);});
surface.addEventListener('pointermove',e=>{
  if(!drag||e.pointerId!==drag.id)return;
  el('angle').value=String(Math.max(-180,Math.min(180,Math.round(drag.angle+(e.clientX-drag.x)*.6))));display();
});
for(const event of ['pointerup','pointercancel','lostpointercapture'])surface.addEventListener(event,()=>{drag=null;});
el('save').onclick=()=>{
  const c=current();if(!c?.reading)return;
  const record={format:'neurotranslate-phone-knee-1',tokens:Array.from({length:8},(_,i)=>Array.from(c.tokens.subarray(i*64,(i+1)*64))),
    recent_mm:c.reading.recent,phase:c.reading.phase,issue_frame:c.row.frame,
    native_context:item.contexts[c.reading.context]};
  const u=URL.createObjectURL(new Blob([JSON.stringify(record)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=u;a.download='knee-input.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),3000);
};
let upload=0;
el('local').onchange=async()=>{
  const file=el('local').files?.[0], id=++upload;if(!file)return;
  try{
    if(file.size>1024*1024)throw Error('Choose one camera forecast input smaller than 1 MB.');
    const r=JSON.parse(await file.text());
    if(r.format!=='neurotranslate-phone-knee-1'||!Array.isArray(r.tokens)||r.tokens.length!==8||
       !r.tokens.every(row=>Array.isArray(row)&&row.length===64&&row.every(Number.isFinite))||
       !Array.isArray(r.recent_mm)||!Array.isArray(r.phase))throw Error('This file does not contain a compatible knee forecast input.');
    const result=predict(Float32Array.from(r.tokens.flat()),r.recent_mm,r.phase);
    if(id===upload)el('local-result').textContent='Shared attention forecast '+mm(result.compact)+'. Earlier repetition '+mm(result.replay)+'.';
  }catch(error){if(id===upload)el('local-result').textContent=error.message;}
  finally{el('local').value='';}
};
try{
  el('local').disabled=true;
  [predict,bones,catalog]=await Promise.all([loadForecaster(),referenceLegs(),fetch('./catalog.json').then(r=>{if(!r.ok)throw Error('Could not open the recording list.');return r.json();})]);
  el('record').replaceChildren(...catalog.cases.map(r=>new Option(r.label,r.id)));
  el('local').disabled=false;
  await openCase(catalog.cases[0].id);
}catch(error){el('status').textContent=error.message;}
