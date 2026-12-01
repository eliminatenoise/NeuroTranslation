import {cameraFrame,jointNames,loadModel,prepareHistory} from './bend-model.mjs';

const indices=[11,12,13,14,15,16,23,24,25,26,27,28];
const sampleMs=1000/15;
const empty=cameraFrame(indices.map(()=>null));

export function makeLiveHistory() {
  const rows=[];
  function reset(){rows.length=0;}
  function append(time,xy) {
    if(!Number.isFinite(time) || !Array.isArray(xy) || xy.length!==33)return false;
    if(rows.length && time<=rows.at(-1).time)return false;
    if(rows.length && time-rows.at(-1).time>1000)reset();
    const points=indices.map(i=>xy[i]?.length===2 && xy[i].every(Number.isFinite)?[xy[i][0],-xy[i][1]]:null);
    rows.push({time,frame:cameraFrame(points)});
    while(time-rows[0].time>8700)rows.shift();
    return true;
  }
  function history(joint) {
    if(!rows.length)return null;
    const latest=rows.at(-1).time, grid=Array(125).fill(null);
    for(const row of rows){
      const age=(latest-row.time)/sampleMs, slot=Math.floor(age+.5);
      if(slot>=grid.length)continue;
      const difference=Math.abs(age-slot);
      if(!grid[slot] || difference<grid[slot].difference)grid[slot]={difference,frame:row.frame};
    }
    return prepareHistory(age=>grid[age]?.frame ?? (latest-age*sampleMs>=rows[0].time?empty:null),joint);
  }
  return {append,history,reset};
}

export function bindLiveBends(doc) {
  const root=doc.createElement('fieldset'), legend=doc.createElement('legend');
  legend.textContent='NeuroTranslate joint angle';
  const toggle=doc.createElement('input');toggle.type='checkbox';
  const enable=doc.createElement('label');enable.append(toggle,' Show estimate');
  const select=doc.createElement('select');select.setAttribute('aria-label','Joint to estimate');
  for(const [i,name] of jointNames.entries()){
    const option=doc.createElement('option');option.value=String(i);option.textContent=name;select.append(option);
  }
  const drive=doc.createElement('input');drive.type='checkbox';
  const allow=doc.createElement('label');allow.append(drive,' Use the estimate on the avatar');
  const value=doc.createElement('output');
  value.setAttribute('aria-label','Estimated bend angle');
  const details=doc.createElement('div');details.append(select,allow,value);details.hidden=true;
  for(const el of [enable,allow,value])el.style.display='block';
  root.append(legend,enable,details);
  const history=makeLiveHistory();
  let model=null, generation=0, lastText=-Infinity;
  function reset(){
    history.reset();lastText=-Infinity;
    if(toggle.checked)value.textContent=model?'Waiting for a visible joint.':'Opening the local model…';
  }
  toggle.addEventListener('change',async()=>{
    const id=++generation;
    details.hidden=!toggle.checked;
    drive.checked=false;
    reset();
    if(!toggle.checked)return;
    try {
      const ready=await loadModel();
      if(id!==generation || !toggle.checked)return;
      model=ready;reset();
    }catch{
      if(id===generation)value.textContent='The model could not open. Turn the estimate off and on to retry.';
    }
  });
  select.addEventListener('change',()=>{drive.checked=false;lastText=-Infinity;});
  function observe(time, xy, pose) {
    if(!toggle.checked || root.hidden || !model)return pose;
    if(!history.append(time,xy)){
      reset();
      return pose;
    }
    const joint=Number(select.value);
    const result=model(history.history(joint),joint);
    if(!result){
      value.textContent='Waiting for three visible samples of this joint.';
      return pose;
    }
    const [bend,next]=result.compact;
    if(time-lastText>=180){
      value.textContent='At capture '+Math.round(bend)+'° · 0.47 s later '+Math.round(next)+'°';
      lastText=time;
    }
    if(!drive.checked || !pose)return pose;
    if(joint===0) return pose.leftArm?{...pose,leftArm:{...pose.leftArm,elbowDeg:Math.min(145,bend)}}:pose;
    const key=['','r_elbow_flex','knee_ext_L','knee_ext_R'][joint];
    if(!Number.isFinite(pose.joints?.[key]))return pose;
    return {...pose,joints:{...pose.joints,[key]:joint<2?Math.min(145,bend):-Math.min(135,bend)}};
  }
  return {element:root, wantsPoints:()=>toggle.checked && !root.hidden, observe, reset,
    source(isCamera){
      if(!isCamera && !root.hidden){toggle.checked=false;drive.checked=false;details.hidden=true;++generation;reset();}
      root.hidden=!isCamera;
    }};
}
