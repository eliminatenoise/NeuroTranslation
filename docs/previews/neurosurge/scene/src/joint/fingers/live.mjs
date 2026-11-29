import {cameraRow,forecasts,loadModel,MotionCorrection,predictors} from './model.mjs';
import {handPose,jointNames} from './hand.mjs';

function interpolate(a,b,t){const f=(t-a.t)/(b.t-a.t);return a.q.map((v,i)=>v+f*(b.q[i]-v));}
function averageError(a,b){return a.slice(0,15).reduce((s,v,i)=>s+Math.abs(v-b[i]),0)/15;}
export class FingerHistory{
  constructor(model){this.model=model;this.correction=new MotionCorrection(model.spec);this.reset();}
  reset(){this.frames=[];this.pending=[];this.errors=[];this.lastIssue=-Infinity;this.latest=null;this.correction.reset();}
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
        this.errors.push({model:averageError(p.predicted,actual),hold:averageError(p.carry,actual)});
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
    this.latest={at:t,predicted:Array.from(predicted).slice(0,15),observed:Array.from(q),hold:Array.from(f.carry).slice(0,15),method:this.model.spec.live_default};
    this.pending.push({at:t+300,features,carry:f.carry,predicted:this.latest.predicted});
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
  const status=doc.createElement('output');status.style.cssText='display:block;max-width:29rem;line-height:1.4';
  controls.append(pick,drive.label,status);controls.hidden=true;box.append(legend,toggle.label,controls);
  let model=null,epoch=0,streams=new Map();
  function reset(){for(const stream of streams.values())stream.reset();streams.clear();if(toggle.input.checked)status.textContent='Keep a hand in view for half a second.';}
  toggle.input.onchange=async()=>{
    const id=++epoch;controls.hidden=!toggle.input.checked;drive.input.checked=false;reset();
    if(!toggle.input.checked)return;
    try{const m=await loadModel();if(id===epoch&&toggle.input.checked){model=m;reset();}}
    catch(e){if(id===epoch)status.textContent='The finger model could not open. Turn the forecast off and on to retry.';}
  };
  const wants=()=>!box.hidden&&toggle.input.checked;
  function source(source,selection){
    const visible=source==='camera'&&['leftHand','rightHand','bothHands'].includes(selection);
    if(!visible){toggle.input.checked=false;drive.input.checked=false;controls.hidden=true;epoch++;reset();}
    box.hidden=!visible;
  }
  function observe(t,measurements,pose){
    if(!wants()||!model)return pose;
    let updated=pose;const lines=[];
    for(const [part,side] of [['leftHand','left'],['rightHand','right']]){
      const q=measurements?.[part],basis=pose?.[part];
      if(!q||!basis){streams.delete(part);continue;}
      if(!streams.has(part))streams.set(part,new FingerHistory(model));
      const history=streams.get(part),sample=history.observe(t,q);
      if(!sample)continue;
      const index=Number(pick.value),err=history.errors;
      let text=side[0].toUpperCase()+side.slice(1)+' '+jointNames[index].toLowerCase()+' · '+q[index].toFixed(0)+'° now · '+sample.predicted[index].toFixed(0)+'° forecast';
      if(err.length){
        const avg=k=>err.reduce((s,v)=>s+v[k],0)/err.length;
        text+=' · recent error '+avg('model').toFixed(1)+'° (hold '+avg('hold').toFixed(1)+'°)';
      }
      lines.push(text);
      if(drive.input.checked){
        const mapped=handPose(sample.predicted,null,side,basis,q);
        updated={...updated,...mapped,...(mapped.joints?{joints:{...updated?.joints,...mapped.joints}}:{})};
      }
    }
    status.textContent=lines.join(' / ')||'Waiting for directly tracked hand landmarks.';
    box.dataset.forecastHands=String(lines.length);box.dataset.matured=String([...streams.values()].reduce((a,x)=>a+x.correction.updates,0));
    return updated;
  }
  return {element:box,wants,observe,source,reset};
}
