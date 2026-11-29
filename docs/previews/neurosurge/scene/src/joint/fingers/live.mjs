import {cameraRow,forecasts,loadModel,MotionCorrection,predictors} from './model.mjs';
import {loadBlendSettings,RecentBlend} from './recent-blend.mjs';
import {handPose,jointNames} from './hand.mjs';

function interpolate(a,b,t){const f=(t-a.t)/(b.t-a.t);return a.q.map((v,i)=>v+f*(b.q[i]-v));}
function averageError(a,b){return a.slice(0,15).reduce((s,v,i)=>s+Math.abs(v-b[i]),0)/15;}
export class FingerHistory{
  constructor(model,blendSettings=null){this.model=model;this.correction=new MotionCorrection(model.spec);this.blend=blendSettings?new RecentBlend(blendSettings):null;this.reset();}
  reset(){this.frames=[];this.pending=[];this.errors=[];this.lastIssue=-Infinity;this.latest=null;this.correction.reset();this.blend?.reset();}
  observe(t,q){
    if(!Number.isFinite(t)||!cameraRow(q)){this.reset();return null;}
    const before=this.frames.at(-1);
    if(before&&(t<=before.t||t-before.t>150))this.reset();
    const prev=this.frames.at(-1);
    if(prev){
      while(this.pending.length&&this.pending[0].at<=t){
        const p=this.pending.shift();
        if(p.at<prev.t)continue;
        const actual=interpolate(prev,{t,q},p.at);
        this.correction.learn(p.carry,p.features,actual);
        if(this.blend)this.blend.observe(p.experts,actual);
        this.errors.push({model:averageError(p.predicted,actual),hold:averageError(p.carry,actual),
          blend:p.blended?averageError(p.blended,actual):null});
        if(this.errors.length>20)this.errors.shift();
      }
    }
    this.frames.push({t,q:Array.from(q)});while(this.frames.length>2&&this.frames[1].t<t-430)this.frames.shift();
    if(t-this.lastIssue<199.5)return this.latest;
    const frames=[];
    for(let i=0;i<8;i++){
      const desired=t-(7-i)*50;
      if(this.frames[0].t>desired+.001)return null;
      let j=this.frames.findIndex(r=>r.t>=desired);
      if(j<0)j=this.frames.length-1;
      const v=j===0||Math.abs(this.frames[j].t-desired)<.001?this.frames[j].q:interpolate(this.frames[j-1],this.frames[j],desired);
      frames.push(cameraRow(v));
    }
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
  const status=doc.createElement('output');status.style.cssText='display:block;max-width:29rem;line-height:1.4';
  controls.append(pick,method,drive.label,status);controls.hidden=true;box.append(legend,toggle.label,controls);
  let model=null,blendSettings=null,epoch=0,selection=null;
  const streams=new Map();
  const sides=[['leftHand','Left'],['rightHand','Right']];
  const activeParts=()=>sides.filter(([part])=>selection==='bothHands'||selection===part);
  function reset(){
    streams.clear();
    box.dataset.forecastHands='0';
    box.dataset.matured='0';
    for(const [part] of sides) delete box.dataset[part];
    if(toggle.input.checked)status.textContent='Show your hand for a moment to start the forecast.';
  }
  toggle.input.onchange=async()=>{
    const id=++epoch;controls.hidden=!toggle.input.checked;drive.input.checked=false;reset();
    if(!toggle.input.checked)return;
    try{
      const [m,weights]=await Promise.all([loadModel(),loadBlendSettings().catch(()=>null)]);
      if(id===epoch&&toggle.input.checked){
        model=m;blendSettings=weights;method.options[1].disabled=!weights;
        if(!weights)method.value='model';
        reset();
      }
    }
    catch(e){if(id===epoch)status.textContent='The finger model could not open. Turn the forecast off and on to retry.';}
  };
  const wants=()=>!box.hidden&&toggle.input.checked;
  function source(source,chosen){
    if(chosen!==selection){selection=chosen;reset();}
    const visible=source==='camera'&&['leftHand','rightHand','bothHands'].includes(selection);
    if(!visible){toggle.input.checked=false;drive.input.checked=false;controls.hidden=true;epoch++;reset();}
    box.hidden=!visible;
  }
  function observe(t,measurements,pose,sources={}){
    if(!wants()||!model)return pose;
    let updated=pose, ready=0;
    const lines=[];
    for(const [part,name] of activeParts()){
      const q=measurements?.[part],basis=pose?.[part];
      if(!q||!basis){
        streams.delete(part);
        const count=Object.keys(basis??{}).length;
        box.dataset[part]=count?'partial':'missing';
        lines.push(count ? name+' hand · '+count+' of 14 joint controls tracked. Show all five fingers to forecast.'
                         : name+' hand · bring your wrist and fingers into view.');
        continue;
      }
      if(!streams.has(part))streams.set(part,new FingerHistory(model,blendSettings));
      const history=streams.get(part),sample=history.observe(t,q);
      if(!sample){
        box.dataset[part]='collecting';
        lines.push(name+' hand · collecting finger positions for the first forecast.');
        continue;
      }
      ready++;
      const side=name.toLowerCase(),index=Number(pick.value),err=history.errors;
      const useBlend=method.value==='blend'&&sample.blended;
      const predicted=useBlend?sample.blended:sample.predicted;
      const cropped=sources?.[part]==='recentCrop'||sources?.[part]==='wristCrop';
      box.dataset[part]=cropped?'crop':'full';
      let text=name+' '+jointNames[index].toLowerCase()+' · '+q[index].toFixed(0)+'° now · '+predicted[index].toFixed(0)+'° forecast';
      if(cropped)text+=' · tracked in a close crop of the camera image';
      if(err.length){
        const avg=k=>err.reduce((s,v)=>s+v[k],0)/err.length;
        text+=' · recent error '+avg(useBlend?'blend':'model').toFixed(1)+'° (hold '+avg('hold').toFixed(1)+'°)';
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
