import {cameraRow, forecasts} from './model.mjs';

const cap = value => Math.max(0, Math.min(180, value));
const valid = value => Number.isFinite(value) && value >= 0 && value <= 180;
const interpolate = (a,b,at) => {
  if (Math.abs(at-a.t) < .001) return a.q;
  if (Math.abs(at-b.t) < .001) return b.q;
  const f = (at-a.t)/(b.t-a.t);
  return a.q.map((q,i)=> valid(q) && valid(b.q[i]) ? q + (b.q[i]-q)*f : null);
};

let calibration;
export function loadRangeCalibration(){
  return calibration ??= fetch(new URL('range-calibration.json',import.meta.url))
    .then(r=>{if(!r.ok)throw Error('The camera range settings could not open.');return r.json();})
    .catch(error=>{calibration=null;throw error;});
}

export class CameraRange {
  constructor(model,settings,period=1000) {
    this.model=model;
    this.settings=settings;
    this.period=period;
    this.reset();
  }
  resetMeasurements(){
    this.frames=[];
    this.pending=[];
    this.errors=this.settings.joints.map(()=>[]);
    this.counts=this.settings.joints.map(()=>0);
    this.latest=null;
  }
  reset(){
    this.origin=null;
    this.lastTime=null;
    this.slot=-1;
    this.resetMeasurements();
  }
  observe(t,angles){
    const result={scheduled:false,issued:null,returned:[]};
    if(!Number.isFinite(t)){this.reset();return result;}
    if(this.lastTime!==null && t<=this.lastTime)this.reset();
    if(this.lastTime!==null && t-this.lastTime>150)this.resetMeasurements();
    this.origin ??= t;
    this.lastTime=t;
    const slot=Math.floor((t-this.origin-350+.001)/this.period);
    result.scheduled=slot>=0 && slot>this.slot;
    if(result.scheduled)this.slot=slot;
    if(angles?.length!==15 || !Array.from(angles).some(valid)){
      this.resetMeasurements();
      return result;
    }
    const now={t,q:Array.from(angles,q=>valid(q)?q:null)},prev=this.frames.at(-1);
    while(this.pending.length && this.pending[0].due<=t+.001){
      const prior=this.pending.shift();
      if(!prev || prior.due<prev.t-.001)continue;
      const observed=interpolate(prev,now,prior.due);
      const values=this.settings.joints.map(index=>observed[index]);
      for(let j=0;j<values.length;j++){
        if(!valid(values[j]))continue;
        const errors=this.errors[j];
        errors.push(Math.abs(values[j]-prior.point[j]));
        if(errors.length>24)errors.shift();
        this.counts[j]++;
      }
      result.returned.push({issue:prior.issue,due:prior.due,at:t,observed:values});
    }
    this.frames.push(now);
    while(this.frames.length>2 && this.frames[1].t<t-350-.001)this.frames.shift();
    if(!result.scheduled || this.frames[0].t>t-350+.001)return result;
    const past=[];
    for(let k=0;k<8;k++){
      const at=t-(7-k)*50;
      const j=this.frames.findIndex(f=>f.t>=at-.001);
      if(j<0)return result;
      const values=j===0?this.frames[0].q:interpolate(this.frames[j-1],this.frames[j],at);
      const frame=cameraRow(values);
      if(!frame)return result;
      past.push(frame);
    }
    const {carry,attention}=forecasts(this.model,past,'camera');
    const {joints,weight,prior,radius}=this.settings;
    const point=joints.map(k=>cap(carry[k]+weight*(attention[k]-carry[k])));
    const bound=(c,r)=>[cap(c-r),cap(c+r)];
    const fixed=point.map((c,j)=>bound(c,radius[j]));
    const adaptive=point.map((c,j)=>{
      const recent=this.errors[j];
      if(recent.length<4)return [...fixed[j]];
      const values=[...prior.map(row=>row[j]),...recent].sort((a,b)=>a-b);
      return bound(c,values[Math.ceil(.8*values.length)-1]);
    });
    this.latest={issue:t,due:t+300,point,fixed,adaptive,counts:[...this.counts]};
    result.issued=this.latest;
    this.pending.push(this.latest);
    return result;
  }
}
