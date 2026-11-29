import {anatomyView,geometryRoot,checkpointURL} from './shared.mjs';
import {weights,decode,checkBytes} from './inference.mjs';
const el=id=>document.getElementById(id),url=n=>new URL(n,import.meta.url);
const get=async(path,kind)=>{const r=await fetch(path);if(!r.ok)throw Error('The study file could not open.');return r[kind]();};
let model=null,inGame=false,ready=false,meta,buf,skull,savedAnswers=null,lastEstimate=null,renderId=0,opened=false;
function chosen(){return meta.cases[Number(el('case').value)];}
function inputs(row){const i=row.offset;return [buf.subarray(i,i+1100),buf.subarray(i+1100,i+4136)];}
function percentages(row,p){
  el('firstLabel').textContent=row.choices[0];el('secondLabel').textContent=row.choices[1];
  el('first').textContent=(100*(1-p)).toFixed(1)+'%';el('second').textContent=(100*p).toFixed(1)+'%';
}
function drawScalp(){
  if(!ready)return;
  const r=chosen(),[power]=inputs(r),h=Number(el('lead').value),band=Number(el('band').value),site=Number(el('site').value);
  const changes=Array.from({length:22},(_,j)=>{
    let old=0,recent=0;
    for(let k=0;k<4;k++)old+=power[k*110+j*5+band]/4;
    for(let k=4;k<4+2*h;k++)recent+=power[k*110+j*5+band]/(2*h);
    return (10/Math.LN10)*(recent-old);
  });
  skull?.draw({code:'',scalp:[changes.map(v=>v/2)]},{amount:0,site,frame:0});
  el('power').textContent=meta.sites[site]+' · '+changes[site].toFixed(2)+' dB relative to the pre-cue period.';
}
function draw(){
  if(!ready)return;renderId++;opened=false;lastEstimate=null;el('estimated').hidden=true;
  const r=chosen(),h=Number(el('lead').value);
  el('answer').textContent='';el('reveal').textContent='Show recorded instruction';el('rehearse').hidden=true;el('practice').hidden=true;
  el('source').textContent=r.participant+' · run '+r.run+' · cue at '+r.cue_onset_s.toFixed(2)+' s · '+(r.kind%2?'imagined movement requested':'movement requested');
  percentages(r,r.issued.mixture[h-1]);drawScalp();
  el('status').textContent='Saved first-use forecast, made before opening the task labels.';
  el('calibration').textContent=r.earlier_labels+' labels were available from this person’s earlier run. With that calibration, the estimate for '+r.choices[1].toLowerCase()+' was '+(100*r.issued.cal_all_ridge_4[h-1]).toFixed(1)+'%.';
}
async function recalculate(file){
  const ticket=renderId;
  try{
    if(file||!model){
      if(!file&&!checkpointURL){el('fileWrap').hidden=false;el('status').textContent='Choose motor-cues.safetensors from the model download.';return;}
      el('status').textContent='Opening the fitted model…';
      const b=file?await file.arrayBuffer():await get(checkpointURL,'arrayBuffer');await checkBytes(b,meta.weight_sha256);model=weights(b);
    }
    if(ticket!==renderId)return;
    const r=chosen(),h=Number(el('lead').value),out=decode(model,...inputs(r),r.kind,h);
    lastEstimate={id:r.id,lead:h,probability:out.mixture};el('estimated').hidden=!inGame||out.mixture===.5;
    percentages(r,out.mixture);el('status').textContent='Recalculated from this EEG on this device.';document.body.dataset.computed=String(out.mixture);
  }catch(e){el('fileWrap').hidden=false;el('status').textContent=e.message+' Choose the published motor-cues.safetensors file.';}
}
function reveal(){
  if(!ready)return;
  if(opened){opened=false;el('answer').textContent='';el('reveal').textContent='Show recorded instruction';el('rehearse').hidden=true;el('practice').hidden=true;return;}
  const version=renderId,row=chosen();
  (savedAnswers?Promise.resolve(savedAnswers):get(url('answers.json'),'json')).then(a=>{
    savedAnswers=a;if(version!==renderId)return;
    opened=true;const item=a[row.id];el('answer').textContent='Recorded instruction · '+(item.condition==='imagery'?'Imagine opening and closing ':'Open and close ')+item.instruction.toLowerCase()+'.';
    el('reveal').textContent='Hide recorded instruction';el('rehearse').hidden=!inGame;el('practice').hidden=!inGame||item.instruction==='Both feet';
  }).catch(e=>el('status').textContent=e.message);
}
window.addEventListener('message',e=>{
  if(window.parent===window||e.source!==parent||e.origin!==location.origin)return;
  if(e.data==='ns-motor-cue-game'){inGame=true;el('estimated').hidden=!lastEstimate||lastEstimate.probability===.5;el('rehearse').hidden=!opened;el('practice').hidden=!opened||savedAnswers?.[chosen().id]?.instruction==='Both feet';}
  if(e.data?.type==='ns-motor-cue-error')el('status').textContent=e.data.message;
});
async function start(){
  const [m,features,geometry,mesh]=await Promise.all([get(url('samples.json'),'json'),get(url('samples.bin'),'arrayBuffer'),get(new URL('anatomy.json',geometryRoot),'json'),get(new URL('anatomy.bin',geometryRoot),'arrayBuffer')]);
  await checkBytes(features,m.feature_sha256);meta=m;buf=new Float32Array(features);
  skull=anatomyView(el('head'),'head',geometry,mesh,new Float32Array(0),m.xyz);
  m.cases.forEach((r,i)=>el('case').add(new Option(r.name,String(i))));m.sites.forEach((n,i)=>el('site').add(new Option(n,String(i))));
  const params=new URLSearchParams(location.search);
  const requested=m.cases.findIndex(r=>r.id===params.get('case'));
  if(requested>=0)el('case').value=String(requested);
  if(['1','2','3'].includes(params.get('lead')))el('lead').value=params.get('lead');
  el('site').value=String(m.sites.indexOf('C3'));el('lead').onchange=el('case').onchange=()=>{delete document.body.dataset.computed;draw();};
  el('band').onchange=el('site').onchange=drawScalp;el('reveal').onclick=reveal;el('calculate').onclick=()=>recalculate(null);
  el('weights').onchange=()=>{if(el('weights').files.length)recalculate(el('weights').files[0]);};
  el('rehearse').onclick=()=>{if(inGame&&opened)parent.postMessage({type:'ns-rehearse-motor-cue',id:chosen().id},location.origin);};
  el('estimated').onclick=()=>{if(inGame&&lastEstimate)parent.postMessage({type:'ns-estimated-motor-cue',...lastEstimate},location.origin);};
  el('practice').onclick=()=>{if(inGame&&opened)parent.postMessage({type:'ns-practice-motor-cue',id:chosen().id},location.origin);};
  ready=true;draw();document.body.dataset.ready='1';if(parent!==window)parent.postMessage('ns-motor-cue-ready',location.origin);
}
start().catch(e=>{el('status').textContent='The recorded study could not open. '+e.message;});
