import {resource,openEngine,predict,LEADS,INPUTS,METHODS,bottleHeight} from './engine.mjs';
import {handPose} from './shared.mjs';
const known=new Map();let manifest;
export async function catalogue(){return manifest??=await resource('recordings.json','json');}
export async function openCase(id){
  if(known.has(id))return known.get(id);
  const meta=(await catalogue()).examples.find(r=>r.id===id);
  if(!meta)throw Error('Choose a recorded grasp.');
  const bytes=await resource(meta.file);
  if(bytes.byteLength!==meta.bins*93*4)throw Error('The recorded trial is incomplete.');
  if(globalThis.crypto?.subtle){
    const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
    if(digest!==meta.sha256)throw Error('The recording differs from its published fingerprint.');
  }
  const data=new DataView(bytes);
  const result={meta,row(t){
    if(!Number.isInteger(t)||t<0||t>=meta.bins)throw Error('Choose a time in the recording.');
    const at=(start,end)=>Array.from({length:end-start},(_,j)=>data.getFloat32(4*(t*93+start+j),true));
    return {values:at(0,20).concat(Array(10).fill(NaN)),markers:at(20,80),height:data.getFloat32(4*(t*93+80),true),object:at(81,93)};
  }};
  known.set(id,result);return result;
}
export function validate(s,meta=null){
  return /^case-[1-6]$/.test(s?.id)&&Object.hasOwn(INPUTS,s.mode)&&Object.hasOwn(METHODS,s.method)&&typeof s.context==='boolean'&&Number.isInteger(s.bin)&&s.bin>=9&&(s.bin-9)%5===0&&s.bin<5000&&[0,1,2].includes(s.lead)&&(!meta||s.bin+LEADS[s.lead]<meta.bins);
}
export function forecastAt(engine,rec,s){
  if(!validate(s,rec.meta))throw Error('Select an available forecast time.');
  const prefix=Array.from({length:9},(_,i)=>rec.row(s.bin-8+i)),past=prefix.map(r=>r.values);
  const model=predict(engine,past,s.mode,s.context?rec.meta.context:null);
  return {model,levels:model.predictions[s.method][s.lead],current:prefix[8],past,heights:prefix.map(r=>r.height)};
}
export function pose(bends,side){
  const a=Array(15).fill(null);
  [2,4,7,10,13].forEach((i,j)=>{if(Number.isFinite(bends[j]))a[i]=bends[j];});
  return handPose(a,Array(15).fill(0),side);
}
export async function take(request){
  const r=await openCase(request.id),s=request;
  if(!validate(s,r.meta)||!['forecast','measured'].includes(s.play))throw Error('Select a listed grasp and time.');
  const current=r.row(s.bin).values,lead=LEADS[s.lead],side=r.meta.side;
  const predicted=s.play==='forecast'?forecastAt(await openEngine(),r,s).levels:null;
  const frames=Array.from({length:lead+1},(_,i)=>{
    const v=predicted?current.slice(0,5).map((a,j)=>a+(predicted[j]-a)*i/lead):r.row(s.bin+i).values.slice(0,5);
    return {time:50*i,pose:pose(v,side)};
  });
  const label=r.meta.object+' · '+side+' virtual hand · '+(predicted?'forecast':'optical replay');
  return {label,take:{source:'archive',kind:'recorded-grasp-load',name:label,limb:side+'Hand',frames,count:frames.length,counts:[frames.length],duration:50*(lead+1)}};
}
export async function practiceTarget(s){
  const r=await openCase(s.id);if(!validate(s,r.meta))throw Error('Select a listed grasp.');
  const a=r.row(s.bin).values,b=r.row(s.bin+LEADS[s.lead]).values;
  const target=[1,2,3,4].map(j=>b[j]-a[j]);
  if(!target.every(Number.isFinite))throw Error('One of the four recorded finger bends is missing. Choose a different time.');
  return {kind:'optical-marker',label:r.meta.object+' · recorded '+r.meta.side+' hand',side:r.meta.side+'Hand',target,lead:50*LEADS[s.lead]};
}
