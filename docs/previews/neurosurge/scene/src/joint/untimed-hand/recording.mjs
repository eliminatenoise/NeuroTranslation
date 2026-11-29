import {BodyFeedback,LEADS,loadEngine} from './engine.mjs';
import {handPose} from './shared.mjs';

export const methods={adaptive:'Blend with earlier feedback',fixed:'Fixed blend',hold:'Keep the last angle',physical:'Continue recent motion',linear:'Linear model',attention:'Attention model'};
const experts=['hold','physical','linear','attention'];
const cache=new Map();
const binMs=50;
export function resource(file,kind='json'){
  if(!/^[A-Za-z0-9.-]+$/.test(file))throw Error('Invalid recording file.');
  if(!cache.has(file)){
    cache.set(file,fetch(new URL(file,import.meta.url)).then(reply=>{
      if(!reply.ok)throw Error('Could not open '+file+'.');
      return reply[kind]();
    }).catch(error=>{cache.delete(file);throw error;}));
  }
  return cache.get(file);
}
export function validSelection(selection){
  return ['postures','grasps'].includes(selection?.id)&&['middle','body'].includes(selection.mode)
    &&Object.hasOwn(methods,selection.method)&&Number.isInteger(selection.horizon)&&selection.horizon>=0&&selection.horizon<3
    &&Number.isInteger(selection.bin)&&selection.bin>=9&&selection.bin+12<440&&(selection.bin-9)%5===0;
}
export async function openRecording(id){
  const manifest=await resource('recordings.json'), row=manifest.examples.find(item=>item.id===id);
  if(!row)throw Error('Select a listed recording.');
  const blob=await resource(row.file,'arrayBuffer');
  if(blob.byteLength!==row.frames*12*4)throw Error('Incomplete glove recording.');
  if(globalThis.crypto?.subtle){
    const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',blob));
    const hash=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
    if(hash!==row.sha256)throw Error('The recording and its index have different fingerprints.');
  }
  const data=new DataView(blob);
  function level(at){
    if(!Number.isInteger(at)||at<0||at>=row.frames)throw Error('Requested time outside the recording.');
    return Array.from({length:12},(_,j)=>data.getFloat32(4*(at*12+j),true));
  }
  return {row,level};
}
export function historyRun(engine,record,mode){
  const feedback=new BodyFeedback(engine,'motion',mode),issued=new Map();
  return function at(bin){
    if(!Number.isInteger(bin)||bin<9||bin>=record.row.frames||(bin-9)%5)throw Error('Select a scheduled forecast.');
    while(feedback.bin<bin){
      const reading=record.level(feedback.bin+1);
      const result=feedback.step([...reading,...Array(6).fill(NaN)]);
      if(result)issued.set(result.bin,result);
    }
    return issued.get(bin);
  };
}
export function difference(issue,method,horizon){
  const output=method==='adaptive'?issue.adaptive:method==='fixed'?issue.fixed:issue.experts[experts.indexOf(method)];
  if(!output||!LEADS[horizon])throw Error('Select a listed forecast and time.');
  return Array.from(output[horizon]).slice(0,12);
}
export const mappedHand=angles=>handPose([null,null,null,...angles],Array(15).fill(0),'right');
export async function archivedHand(request){
  if(!validSelection(request)||!['forecast','measurement'].includes(request.play))throw Error('Select a valid hand forecast.');
  const record=await openRecording(request.id),lead=LEADS[request.horizon],initial=record.level(request.bin);
  let changes;
  if(request.play==='forecast'){
    const forecast=historyRun(await loadEngine(),record,request.mode)(request.bin);
    changes=difference(forecast,request.method,request.horizon);
  }
  const frames=Array.from({length:lead+1},(_,j)=>{
    const angles=changes?initial.map((x,k)=>x+j*changes[k]/lead):record.level(request.bin+j);
    return {time:j*binMs,pose:mappedHand(angles)};
  });
  const label=record.row.title+' · '+(changes?methods[request.method]:'measured glove movement')+' · '+lead*binMs+' ms';
  return {label,take:{source:'archive',kind:'continuous-hand',name:label,limb:'rightHand',frames,count:frames.length,counts:[frames.length],duration:(lead+1)*binMs}};
}
