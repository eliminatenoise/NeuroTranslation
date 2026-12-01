import {anatomyView,bones} from './shared.mjs';
import {handPose,jointNames,poseMatrices} from './hand.mjs';
import {loadPartialModel,partialForecast,maskPartialHistory} from './partial-forecast.mjs';

const byId=id=>document.getElementById(id);
const conditions=['One fingertip','Two fingertips','Last two points on one finger','One whole finger','Fingertip lost near the end','Fingertip visible again near the end'];
const digits=['thumb','index','middle','ring','little'];
const methods=['last','joint_linear','cross_joint_linear','masked_attention'];
const degrees=v=>v.toFixed(2)+'°';
async function read(url,kind){
  const r=await fetch(url);
  if(!r.ok)throw Error('The recording or hand geometry could not open.');
  return r[kind]();
}
function list(id,pairs){
  byId(id).replaceChildren(...pairs.map(([key,value])=>{
    const row=document.createElement('div'),a=document.createElement('dt'),b=document.createElement('dd');
    a.textContent=key;b.textContent=value;row.append(a,b);return row;
  }));
}
function uncertainSegments(rig,visible){
  const missing=new Set();
  for(const [id,part] of Object.entries(rig.segments)){
    const [,finger,bone]=id.split('_');
    const index=digits.indexOf(finger);
    const offset=(finger==='thumb'?['mc','pp','dp']:['pp','mp','dp']).indexOf(bone);
    if(index>=0&&offset>=0&&(!visible[3*index+offset]||missing.has(part.parent)))missing.add(id);
  }
  return missing;
}
async function start(){
  const [study,model,rig,anatomy,buffer]=await Promise.all([read(new URL('partial-recordings.json',import.meta.url),'json'),loadPartialModel(),
    read(new URL('hand-joints.json',import.meta.url),'json'),read(new URL('anatomy.json',bones),'json'),read(new URL('anatomy.bin',bones),'arrayBuffer')]);
  const parts=anatomy.parts.filter(part=>part.view==='hand'),scene={...anatomy,codes:['WH'],steps:0,parts};
  const hands=['actual','predicted'].map(id=>{
    const matrices=new Float32Array(parts.length*16);return {matrices,view:anatomyView(byId(id),'hand',scene,buffer,matrices,[])};
  });
  const people=[...new Set(study.cases.map(row=>row.person))];
  byId('person').replaceChildren(...people.map(p=>new Option('Recording '+p,String(p))));
  byId('condition').replaceChildren(...study.conditions.map((s,i)=>new Option(conditions[i],s)));
  byId('override').replaceChildren(new Option('Original test pattern','recorded'),...study.conditions.map((s,i)=>new Option(conditions[i],s)));
  byId('digit').replaceChildren(...digits.map((name,i)=>new Option(name[0].toUpperCase()+name.slice(1),String(i))));
  byId('joint').replaceChildren(...jointNames.map((s,i)=>new Option(s,String(i))));
  byId('joint').value='4';
  let lastRow,lastPattern,lastDigit,calculation,history;
  function draw(){
    const cases=study.cases.filter(r=>r.person===Number(byId('person').value)&&r.condition===byId('condition').value);
    const sample=byId('sample');sample.max=String(cases.length-1);
    const row=cases[Number(sample.value)],recorded=byId('override').value==='recorded';
    const pattern=recorded?row.condition:byId('override').value,digit=recorded?row.digit:Number(byId('digit').value);
    byId('digit').disabled=recorded;
    if(recorded)byId('digit').value=String(row.digit);
    if(row!==lastRow||pattern!==lastPattern||digit!==lastDigit){
      history=recorded?row.history:maskPartialHistory(row.earlier,pattern,digit);
      calculation=partialForecast(model,history);lastRow=row;lastPattern=pattern;lastDigit=digit;
    }
    const now=history[7];
    const mode=byId('method').value,forecast=mode==='selected'?calculation.selected:calculation.methods[methods.indexOf(mode)];
    const j=Number(byId('joint').value),show=byId('hidden').checked,active=calculation.visible[j];
    const which=uncertainSegments(rig,calculation.visible);
    [row.later,forecast].forEach((angles,i)=>{
      poseMatrices(rig,parts,handPose(angles,study.reference,'right').rightHand,hands[i].matrices);
      const state={amount:0,side:'right'};
      if(i)state[show?'estimatedSegments':'hiddenSegments']=which;
      hands[i].view.draw({code:'WH'},state);
    });
    const label=conditions[study.conditions.indexOf(pattern)];
    byId('coverage').textContent=(recorded?'Original test pattern · ':'Changed at the same time · ')+label+' · '+(pattern==='two-tips'?digits[digit]+' and '+digits[(digit+1)%5]:digits[digit])+' · '+calculation.visible.filter(Boolean).length+' of 15 bends visible at forecast time.';
    const reveal=active||show;
    list('angles',[['At forecast time',active?degrees(now[j]):'Out of view'],['Recorded 0.30 s later',degrees(row.later[j])],
       [active?'Forecast':'Estimate for hidden bend',reveal?degrees(forecast[j]):'Hidden']]);
    list('errors',[['Selected method',reveal?degrees(Math.abs(forecast[j]-row.later[j])):'Hidden'],
       ['Last observation or training median',reveal?degrees(Math.abs(calculation.methods[0][j]-row.later[j])):'Hidden']]);
    byId('clock').textContent=(Number(sample.value)+1)+' of '+cases.length+' · '+(row.issue_ms/1000).toFixed(2)+' s → '+((row.issue_ms+300)/1000).toFixed(2)+' s';
    document.body.dataset.visible=String(calculation.visible.filter(Boolean).length);
  }
  for(const id of ['person','condition'])byId(id).onchange=()=>{byId('sample').value='0';draw();};
  for(const id of ['joint','hidden','method','override','digit'])byId(id).onchange=draw;
  byId('sample').oninput=draw;draw();
  byId('status').textContent=hands.every(h=>h.view.available)?'':'The numerical results are available. This browser could not draw the 3D hand.';
  document.body.dataset.ready='1';
}
start().catch(error=>{byId('status').textContent=error.message;});
