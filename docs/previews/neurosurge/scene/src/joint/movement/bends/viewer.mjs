import {cameraFrame,loadModel,prepareHistory} from './bend-model.mjs';
import {anatomy,body,phone,viewBounds} from './draw-bend.mjs';
import {clipIds,jointNames,limbChoices,loadClip,rigPose} from './recorded-motion.mjs';

const el=id=>document.getElementById(id);
const embedded=window.parent!==window;
let selected=null,model=null,bones=[],bounds=null,cameras=[],timer=0,index=0,request=0,revealed=false,lastGame=null;

function stop(){
  cancelAnimationFrame(timer);timer=0;el('play').textContent='Play';
}
function format(v){return Number.isFinite(v)?v.toFixed(1)+'°':'Unavailable';}
function render(){
  if(!selected)return;
  const frame=selected.frames[index], joint=el('joint').selectedIndex, method=el('method').value;
  const source=cameras[frame.center-selected.camera_begin];
  const input=prepareHistory(age=>cameras[frame.center-selected.camera_begin-2*age],joint);
  const local=model(input,joint);
  el('export').disabled=!input;
  const measured=frame.joints[joint]?.measured?.[1];
  const estimate=method==='native'||method==='updated'?frame.joints[joint]?.[method]?.[1]:local?.[method]?.[1];
  const display={...frame,joints:frame.joints.map((saved,j)=>{
    if(j!==joint || !saved || !Number.isFinite(estimate))return saved;
    return {...saved,[method]:[saved[method]?.[0],estimate]};
  })};
  phone(el('phone'),source,selected.camera_bounds,joint);
  body(el('body'),display,bounds,Number(el('rotate').value),joint,method,revealed,el('bones').checked?bones:[]);
  el('angle-out').textContent=format(estimate);
  el('measured').textContent=revealed?format(measured):'Hidden';
  el('difference').textContent=revealed && Number.isFinite(measured) && Number.isFinite(estimate)?format(Math.abs(measured-estimate)):'—';
  el('reveal').textContent=revealed?'Hide measurement':'Reveal measurement';
  el('time').value=String(index);
  el('time-out').textContent=(index/15).toFixed(2)+' s';
  const who=jointNames[joint].toLowerCase();
  const status=Number.isFinite(estimate)?
    (method==='native'||method==='updated'?'Saved research forecast. ':'Calculated on this device. ')+
      'The target falls 133 ms after the simulated issue time in this archive.':
    'The camera supplied too few visible landmarks for the '+who+' at this time.';
  if(el('support').textContent!==status)el('support').textContent=status;
}
async function choose(id){
  stop();const generation=++request;
  selected=null;cameras=[];revealed=false;index=0;
  for(const k of ['play','time','reveal','avatar','export'])el(k).disabled=true;
  el('angle-out').textContent='—';el('measured').textContent='Hidden';el('difference').textContent='—';
  el('support').textContent='Opening the recording…';
  try{
    const [clip, asset, run, surfaces]=await Promise.all([
      loadClip(id),fetch(new URL('./cases/'+id+'.bin',import.meta.url)),loadModel(),boneRequest]);
    if (!asset.ok)throw new Error('The phone landmarks could not open.');
    const bytes=await asset.arrayBuffer();
    const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
    if(digest!==clip.pixels_sha256||bytes.byteLength!==clip.camera_rows*24*4)throw new Error('The phone track is incomplete.');
    if(generation!==request)return;
    const coords=new Float32Array(bytes);
    cameras=Array.from({length:clip.camera_rows},(_,t)=>cameraFrame(Array.from({length:12},(_,j)=>{
      const i=(t*12+j)*2;
      return [coords[i],coords[i+1]];
    })));
    selected=clip;model=run;bones=surfaces;bounds=viewBounds(clip);
    el('view-name').textContent=clip.view+' view · participant '+clip.participant;
    const counts=jointNames.map((_,j)=>clip.frames.filter(r=>r.joints[j]).length);
    el('joint').selectedIndex=counts.findIndex(n=>n>=3);
    for(const k of ['play','time','reveal'])el(k).disabled=false;
    updateAvailable();
    render();
  }catch(error){
    if(generation===request)el('support').textContent=error.message;
  }
}
function updateAvailable(){
  if(!selected)return;
  const limb=el('limbs').value, method=el('take-method').value;
  const coverage=limbChoices[limb].map(j=>selected.frames.filter(row=>{
    const key=['leftArm','rightArm','leftLeg','rightLeg'][j],pose=rigPose(row,method,key);
    return Boolean(pose.leftArm||pose.joints);
  }).length);
  el('take-status').textContent=limbChoices[limb].map((j,i)=>jointNames[j]+' '+coverage[i]+'/60').join(' · ');
  el('avatar').disabled=Math.max(...coverage)<2;
}
el('clip').addEventListener('change',()=>choose(el('clip').value));
el('play').addEventListener('click',()=>{
  if(timer){stop();return;}
  if(index===59)index=0;
  const start=performance.now()-index*1000/15;el('play').textContent='Pause';
  const step=now=>{
    const next=Math.min(59,Math.floor((now-start)*15/1000));
    if(next!==index){index=next;render();}
    if(now-start>=4000){stop();return;}
    timer=requestAnimationFrame(step);
  };
  timer=requestAnimationFrame(step);
});
el('time').addEventListener('input',()=>{stop();index=Number(el('time').value);render();});
el('rotate').addEventListener('input',render);
el('bones').addEventListener('change',render);
el('joint').addEventListener('change',()=>{revealed=false;render();});
el('method').addEventListener('change',()=>{revealed=false;render();});
el('reveal').addEventListener('click',()=>{revealed=!revealed;render();});
el('export').addEventListener('click',()=>{
  if(!selected)return;
  const joint=el('joint').selectedIndex,frame=selected.frames[index].center;
  const sample=prepareHistory(age=>cameras[frame-selected.camera_begin-2*age],joint);
  const context=selected.recurrent_contexts[String(Math.floor(frame/480))];
  if(!sample || !context || context.frame>frame)return;
  const rows=Array.from({length:8},(_,i)=>Array.from(sample.tokens.subarray(i*64,(i+1)*64)));
  const data={format:'neurotranslate-bend-input-1',joint,camera_frame:frame,tokens:rows,
              controls:Array.from(sample.controls),recurrent_context:context};
  const file=URL.createObjectURL(new Blob([JSON.stringify(data)+'\n'],{type:'application/json'}));
  const link=document.createElement('a');link.href=file;link.download='joint-bend-'+selected.slug+'-'+frame+'.json';
  link.click();setTimeout(()=>URL.revokeObjectURL(file),1000);
});
el('take-method').addEventListener('change',updateAvailable);
el('limbs').addEventListener('change',updateAvailable);
let drag=null;
el('body').addEventListener('pointerdown',e=>{
  if(e.button!==0)return;
  drag={id:e.pointerId,x:e.clientX,value:Number(el('rotate').value)};
  el('body').setPointerCapture(e.pointerId);
});
el('body').addEventListener('pointermove',e=>{
  if(drag?.id!==e.pointerId)return;
  el('rotate').value=String(Math.max(-180,Math.min(180,drag.value+(e.clientX-drag.x)*.55)));
  render();
});
el('body').addEventListener('lostpointercapture',()=>{drag=null;});
if(embedded){
  window.addEventListener('message',e=>{
    if(e.source!==window.parent || e.origin!==location.origin)return;
    if(e.data==='ns-bend-game'){lastGame=e.source;el('game-play').hidden=false;updateAvailable();}
    if(e.data?.type==='ns-bend-error'&&typeof e.data.message==='string'){
      el('take-status').textContent=e.data.message;
    }
  });
  window.parent.postMessage('ns-bend-player-ready',location.origin);
}
el('avatar').addEventListener('click',()=>{
  if(!lastGame || !selected || el('avatar').disabled)return;
  lastGame.postMessage({type:'ns-bend-replay',id:selected.slug,method:el('take-method').value,limb:el('limbs').value},location.origin);
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
const boneRequest=anatomy();
try {
  const response=await fetch(new URL('clips.json',import.meta.url));
  if(!response.ok)throw new Error('The recording list could not open.');
  const list=await response.json();
  for(const clip of list.clips){
    if(!clipIds.includes(clip.slug))throw new Error('Unknown recording in the list.');
    const option=document.createElement('option');option.value=clip.slug;option.textContent=clip.label;el('clip').append(option);
  }
  await choose(el('clip').value);
}catch(error){el('support').textContent=error.message;}
