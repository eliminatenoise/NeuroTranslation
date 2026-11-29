import {cameraRow,forecasts,loadModel,MotionCorrection,predictors} from './model.mjs';
import {loadBlendSettings,RecentBlend} from './recent-blend.mjs';
import {handPose,jointNames} from './hand.mjs';
import {loadPartialModel,partialForecast,validAngles} from './partial-forecast.mjs';
import {CameraRange,loadRangeCalibration} from './range.mjs';

function interpolate(a,b,t){
  if(Math.abs(t-a.t)<.001)return a.q;
  if(Math.abs(t-b.t)<.001)return b.q;
  const f=(t-a.t)/(b.t-a.t);
  return Array.from(a.q,(v,i)=>Number.isFinite(v)&&Number.isFinite(b.q[i])?v+f*(b.q[i]-v):null);
}
function jointErrors(prediction,actual){
  return Array.from({length:15},(_,i)=>Number.isFinite(prediction?.[i])&&Number.isFinite(actual[i])?Math.abs(prediction[i]-actual[i]):null);
}
function average(values){const seen=values.filter(Number.isFinite);return seen.length?seen.reduce((a,b)=>a+b,0)/seen.length:null;}
const sameVisibility=(a,b)=>a&&b&&a.every((v,i)=>Number.isFinite(v)===Number.isFinite(b[i]));
export class FingerHistory{
  constructor(model,blendSettings=null,partialModel=null){this.model=model;this.partialModel=partialModel;this.correction=new MotionCorrection(model.spec);this.blend=blendSettings?new RecentBlend(blendSettings):null;this.reset();}
  reset(){this.frames=[];this.pending=[];this.errors=[];this.lastIssue=-Infinity;this.latest=null;this.correction.reset();this.blend?.reset();}
  observe(t,q){
    if(!Number.isFinite(t)||!validAngles(q)){this.reset();return null;}
    const before=this.frames.at(-1);
    if(before&&(t<=before.t||t-before.t>150))this.reset();
    const prev=this.frames.at(-1);
    if(prev){
      while(this.pending.length&&this.pending[0].at<=t){
        const p=this.pending.shift();
        if(p.at<prev.t)continue;
        const actual=interpolate(prev,{t,q},p.at);
        if(p.features&&actual.every(Number.isFinite)){
          this.correction.learn(p.carry,p.features,actual);
          if(this.blend)this.blend.observe(p.experts,actual);
        }
        const joints={model:jointErrors(p.predicted,actual),hold:jointErrors(p.carry,actual),blend:jointErrors(p.blended,actual)};
        this.errors.push({model:average(joints.model),hold:average(joints.hold),blend:average(joints.blend),joints,partial:Boolean(p.partial),issueAt:p.at-300});
        if(this.errors.length>20)this.errors.shift();
      }
    }
    this.frames.push({t,q:Array.from(q)});while(this.frames.length>2&&this.frames[1].t<t-430)this.frames.shift();
    if(t-this.lastIssue<199.5)return sameVisibility(this.latest?.observed,q)?this.latest:null;
    const samples=[];
    for(let i=0;i<8;i++){
      const desired=t-(7-i)*50;
      if(this.frames[0].t>desired+.001)return null;
      let j=this.frames.findIndex(r=>r.t>=desired);
      if(j<0)j=this.frames.length-1;
      const v=j===0||Math.abs(this.frames[j].t-desired)<.001?this.frames[j].q:interpolate(this.frames[j-1],this.frames[j],desired);
      if(!validAngles(v))return null;
      samples.push(v);
    }
    if(samples.some(row=>row.some(v=>v===null))){
      const hold=Array.from(q);
      const estimate=this.partialModel?partialForecast(this.partialModel,samples).selected:null;
      const predicted=estimate?hold.map((v,i)=>v===null?null:estimate[i]):null;
      this.latest={at:t,partial:true,predicted,hold,observed:hold,method:'partial'};
      this.pending.push({at:t+300,partial:true,predicted,carry:hold});
      this.lastIssue=t;return this.latest;
    }
    const frames=samples.map(cameraRow);
    const f=forecasts(this.model,frames,'camera'),features=predictors(frames,f.attention);
    const fixed=this.correction.apply(f.carry,features,f.attention[15],false);
    const adaptive=this.correction.apply(f.carry,features,f.attention[15]);
    const methods={...f,learned_motion:fixed,calibrated:adaptive};
    const predicted=methods[this.model.spec.live_default]??f.carry;
    const experts=[f.carry,f.ridge,adaptive];
    const blended=this.blend?.predict(experts)??null;
    this.latest={at:t,blended,predicted:Array.from(predicted).slice(0,15),observed:Array.from(q),hold:Array.from(f.carry).slice(0,15),method:this.model.spec.live_default};
    this.pending.push({at:t+300,features,experts,blended,carry:f.carry,predicted:this.latest.predicted});
    this.lastIssue=t;return this.latest;
  }
}

export function bindFingerFeedback(doc){
  const box=doc.createElement('fieldset');box.className='ns-finger-feedback';box.hidden=true;
  const legend=doc.createElement('legend');legend.textContent='Finger forecast';
  const choice=(text)=>{const label=doc.createElement('label'),input=doc.createElement('input');input.type='checkbox';label.append(input,' '+text);return {label,input};};
  const toggle=choice('Predict finger bends 0.30 s ahead'),drive=choice('Use the forecast on the virtual hand');
  const controls=doc.createElement('div'),pick=doc.createElement('select');
  pick.setAttribute('aria-label','Finger joint to follow');jointNames.forEach((n,i)=>pick.add(new Option(n,String(i))));pick.value='4';
  const method=doc.createElement('select');
  method.setAttribute('aria-label','Finger forecast method');
  method.add(new Option('Personalized forecast','model'));
  method.add(new Option('Blend using recent errors','blend'));
  method.options[1].disabled=true;
  const partialLabel=doc.createElement('label'),partialChoice=doc.createElement('select');
  partialLabel.append('When part of the hand is missing ',partialChoice);
  partialChoice.add(new Option('Hold the last estimated bends','hold'));
  partialChoice.add(new Option('Try the partial-hand forecast','model'));
  partialChoice.options[1].disabled=true;
  const status=doc.createElement('output');status.style.cssText='display:block;max-width:29rem;line-height:1.4';
  const rangeChoice=choice('Show the range for a camera estimate');
  rangeChoice.input.disabled=true;
  const rangeStatus=doc.createElement('output');
  rangeStatus.className='ns-camera-range';rangeStatus.hidden=true;
  controls.append(pick,method,partialLabel,drive.label,status,rangeChoice.label,rangeStatus);controls.hidden=true;box.append(legend,toggle.label,controls);
  let model=null,blendSettings=null,partialModel=null,epoch=0,selection=null;
  let rangeSettings=null,inputSource=null;
  const streams=new Map(),ranges=new Map();
  const sides=[['leftHand','Left'],['rightHand','Right']];
  const activeParts=()=>sides.filter(([part])=>selection==='bothHands'||selection===part);
  function reset(){
    streams.clear();
    ranges.clear();
    rangeStatus.textContent='';delete rangeStatus.dataset.issued;
    box.dataset.forecastHands='0';
    box.dataset.matured='0';
    for(const [part] of sides) delete box.dataset[part];
    if(toggle.input.checked)status.textContent='Show your hand for a moment to start the forecast.';
  }
  toggle.input.onchange=async()=>{
    const id=++epoch;controls.hidden=!toggle.input.checked;drive.input.checked=false;
    rangeChoice.input.checked=false;rangeStatus.hidden=true;reset();
    if(!toggle.input.checked)return;
    try{
      const [m,weights,partial,settings]=await Promise.all([loadModel(),loadBlendSettings().catch(()=>null),loadPartialModel().catch(()=>null),loadRangeCalibration().catch(()=>null)]);
      if(id===epoch&&toggle.input.checked){
        model=m;blendSettings=weights;method.options[1].disabled=!weights;
        partialModel=partial;partialChoice.options[1].disabled=!partial;
        rangeSettings=settings;rangeChoice.input.disabled=!settings;
        if(!partial)partialChoice.value='hold';
        if(!weights)method.value='model';
        reset();
      }
    }
    catch(e){if(id===epoch)status.textContent='The finger model could not open. Turn the forecast off and on to retry.';}
  };
  rangeChoice.input.onchange=()=>{
    ranges.clear();delete rangeStatus.dataset.issued;
    rangeStatus.hidden=!rangeChoice.input.checked;
    rangeStatus.textContent=rangeChoice.input.checked?'Waiting for a complete hand.':'';
  };
  const wants=()=>!box.hidden&&toggle.input.checked;
  function source(source,chosen){
    if(chosen!==selection || source!==inputSource){selection=chosen;inputSource=source;reset();}
    const visible=(source==='camera'||source==='clip')&&['leftHand','rightHand','bothHands'].includes(selection);
    if(!visible){toggle.input.checked=false;drive.input.checked=false;rangeChoice.input.checked=false;rangeStatus.hidden=true;controls.hidden=true;epoch++;reset();}
    box.hidden=!visible;
  }
  function showRanges(t,measurements,pose){
    if(!rangeChoice.input.checked || !rangeSettings)return;
    const index=Number(pick.value),j=rangeSettings.joints.indexOf(index),lines=[];
    let issued=0;
    for(const [part,name] of activeParts()){
      if(!ranges.has(part))ranges.set(part,new CameraRange(model,rangeSettings));
      const range=ranges.get(part),q=pose?.[part]?measurements?.[part]:null;
      range.observe(t,q);
      const forecast=range.latest;
      if(j<0)continue;
      if(!forecast || !Number.isFinite(q?.[index]) || t-forecast.issue>range.period+1){
        lines.push(name+' hand · waiting for a complete tracking history.');
        continue;
      }
      issued++;
      const [lo,hi]=forecast.adaptive[j],ago=(t-forecast.issue)/1000;
      lines.push(name+' '+jointNames[index].toLowerCase()+' · camera-range forecast '+forecast.point[j].toFixed(1)+'°'+
        ' · range '+lo.toFixed(1)+'° to '+hi.toFixed(1)+'° · '+forecast.counts[j]+' earlier checks'+
        ' · issued '+ago.toFixed(2)+' s ago for a bend 0.30 s later.');
    }
    rangeStatus.dataset.issued=String(issued);
    rangeStatus.textContent=j<0?'Choose a middle joint, fingertip or thumb knuckle to see its range.':lines.join(' / ');
  }
  function observe(t,measurements,pose,sources={}){
    if(!wants()||!model)return pose;
    showRanges(t,measurements,pose);
    let updated=pose, ready=0;
    const lines=[];
    for(const [part,name] of activeParts()){
      const q=measurements?.[part],basis=pose?.[part];
      if(!q||!basis){
        streams.delete(part);
        const count=Object.keys(basis??{}).length;
        box.dataset[part]=count?'partial':'missing';
        lines.push(count ? name+' hand · '+count+' of 14 joint controls tracked. Keep your wrist and a finger joint in view to start the forecast.'
                         : name+' hand · bring your wrist and fingers into view.');
        continue;
      }
      if(!streams.has(part))streams.set(part,new FingerHistory(model,blendSettings,partialModel));
      const history=streams.get(part),sample=history.observe(t,q);
      if(!sample){
        box.dataset[part]='collecting';
        lines.push(name+' hand · '+q.filter(Number.isFinite).length+' of 15 bend estimates available. Collecting positions for the next forecast.');
        continue;
      }
      ready++;
      const side=name.toLowerCase(),index=Number(pick.value),err=history.errors;
      const useBlend=!sample.partial&&method.value==='blend'&&sample.blended;
      const useHold=sample.partial&&(partialChoice.value==='hold'||!sample.predicted);
      const predicted=useHold?sample.hold:useBlend?sample.blended:sample.predicted;
      const cropped=['recentCrop','wristCrop','imageSearch'].includes(sources?.[part]);
      box.dataset[part]=sample.partial?'partial':cropped?'crop':'full';
      const remaining=Math.max(0,(sample.at+300-t)/1000);
      let text=name+' '+jointNames[index].toLowerCase()+' · ';
      if(Number.isFinite(q[index])&&Number.isFinite(predicted[index])){
        text+=q[index].toFixed(0)+'° now · '+predicted[index].toFixed(0)+'° forecast in '+remaining.toFixed(2)+' s';
      }else{text+='no bend estimate';}
      if(sample.partial){
        const count=q.filter(Number.isFinite).length;
        text+=count===15?' · all bend estimates available again after a gap':' · '+count+' of 15 bend estimates available';
        text+=' · '+(useHold?'holding the last estimated bends':'partial-hand model');
      }
      if(cropped)text+=' · tracked in a close crop of the camera image';
      if(err.length&&Number.isFinite(q[index])){
        const key=useHold?'hold':useBlend?'blend':'model';
        const matched=err.filter(r=>r.partial===Boolean(sample.partial)&&Number.isFinite(r.joints[key][index])&&Number.isFinite(r.joints.hold[index]));
        if(matched.length)text+=' · recent error for this joint '+average(matched.map(r=>r.joints[key][index])).toFixed(1)+'° (hold '+average(matched.map(r=>r.joints.hold[index])).toFixed(1)+'°)';
      }
      lines.push(text);
      if(drive.input.checked){
        const mapped=handPose(predicted,null,side,basis,q);
        updated={...updated,...mapped,...(mapped.joints?{joints:{...updated?.joints,...mapped.joints}}:{})};
      }
    }
    status.textContent=lines.join(' / ');
    box.dataset.forecastHands=String(ready);
    box.dataset.matured=String([...streams.values()].reduce((n,h)=>n+h.correction.updates,0));
    return updated;
  }
  return {element:box,wants,observe,source,reset};
}
