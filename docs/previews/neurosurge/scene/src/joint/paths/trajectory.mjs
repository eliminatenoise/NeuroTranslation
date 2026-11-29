import {block,dense,layernorm,weightsFromFile} from './shared.mjs';

let model;
export function loadPathModel() {
  return model ??= fetch(new URL('path.safetensors',import.meta.url)).then(async r=>{
    if(!r.ok)throw Error('The movement model could not open.');
    return weightsFromFile(await r.arrayBuffer());
  }).catch(error=>{model=null;throw error;});
}

export function predictPath(w,x,limb) {
  if(x?.length!==8 || ![2,3].includes(x[0]?.length) || !Number.isInteger(limb) || limb<0 || limb>3)
    throw Error('Use eight two- or three-dimensional movements from one wrist or ankle.');
  const dimensions=x[0].length,kind=Math.floor(limb/2);
  if(!x.every(v=>v.length===dimensions && Array.from(v).every(Number.isFinite)))throw Error('Missing movement history.');
  const gram=x.map(a=>x.map(b=>a.reduce((sum,v,j)=>sum+v*b[j],0)));
  const size=gram.reduce((s,v,i)=>s+v[i],0)/8 || 1;
  let z=gram.map((g,t)=>{
    const hidden=dense(g.map(v=>v/size),w['input.weight'],w['input.bias'],48);
    return hidden.map((v,j)=>v+w.position[48*t+j]+w['part.weight'][48*kind+j]);
  });
  for(let pass=0;pass<2;pass++)for(let layer=0;layer<2;layer++)z=block(z,w,layer);
  const coeff=z.map(v=>dense(layernorm(v,w['norm.weight'],w['norm.bias']),w['coefficients.weight'],w['coefficients.bias'],3));
  return [0,1,2].map(h=>Array.from({length:dimensions},(_,k)=>
    x.reduce((s,v,i)=>s+v[k]*(w.ridge[(kind*3+h)*8+i]+coeff[i][h]),0)));
}

export function accumulate(origin,increments) {
  let p=[...origin];
  return increments.map(v=>{p=p.map((u,j)=>u+v[j]);return p;});
}

function interpolate(a,b,t) {
  if(Math.abs(t-a.t)<.001)return a.p;
  if(Math.abs(t-b.t)<.001)return b.p;
  const ratio=(t-a.t)/(b.t-a.t);
  return a.p.map((v,i)=>v+ratio*(b.p[i]-v));
}

export class PathHistory {
  constructor(weights,limb){this.weights=weights;this.limb=limb;this.reset();}
  clearTrack(){this.frames=[];this.pending=[];this.history=[[],[],[]];this.latest=null;this.lastError=null;}
  reset(){this.origin=null;this.last=null;this.slot=-1;this.clearTrack();}
  observe(time,point){
    if(!Number.isFinite(time)){this.reset();return null;}
    if(this.last!==null && time<=this.last)this.reset();
    if(this.last!==null && time-this.last>150.001)this.clearTrack();
    this.origin??=time;this.last=time;
    const slot=Math.floor((time-this.origin-320+.001)/1000);
    const due=slot>=0 && slot>this.slot;
    if(due)this.slot=slot;
    if(point?.length!==2 || !point.every(Number.isFinite)){this.clearTrack();return null;}
    const current={t:time,p:[...point]},previous=this.frames.at(-1);
    while(this.pending.length && this.pending[0].time<=time+.001){
      const q=this.pending.shift();
      if(!previous || q.time<previous.t-.001)continue;
      const y=interpolate(previous,current,q.time),d=y.map((v,i)=>v-q.origin[i]);
      const queue=this.history[q.h];
      queue.push([q.shift[0]*d[0]+q.shift[1]*d[1],q.shift[0]**2+q.shift[1]**2]);
      if(queue.length>24)queue.shift();
      if(q.h===2)this.lastError={time:q.time,hold:Math.hypot(...d),
        recurrent:Math.hypot(...q.shift.map((v,i)=>v-d[i])),
        adaptive:Math.hypot(...q.shift.map((v,i)=>v*q.weight-d[i]))};
    }
    this.frames.push(current);
    while(this.frames.length>2&&this.frames[1].t<time-320-.001)this.frames.shift();
    if(!due||this.frames[0].t>time-320+.001)return this.latest;
    const past=[];
    for(let k=0;k<9;k++){
      const target=time-(8-k)*40;
      const i=this.frames.findIndex(f=>f.t>=target-.001);
      if(i<0)return this.latest;
      past.push(i===0?this.frames[0].p:interpolate(this.frames[i-1],this.frames[i],target));
    }
    const delta=past.slice(1).map((v,i)=>v.map((z,j)=>z-past[i][j]));
    const shifts=accumulate([0,0],predictPath(this.weights,delta,this.limb));
    const fraction=this.history.map(queue=>{
      const [cross,power]=queue.reduce(([a,b],[c,d])=>[a+c,b+d],[0,0]);
      return power>0?queue.length/(queue.length+4)*Math.max(0,Math.min(1,cross/power)):0;
    });
    const ends=(weights)=>shifts.map((v,h)=>v.map((z,j)=>point[j]+weights[h]*z));
    this.latest={time,past,origin:[...point],hold:ends([0,0,0]),recurrent:ends([1,1,1]),adaptive:ends(fraction),
      fraction,counts:this.history.map(q=>q.length)};
    for(let h=0;h<3;h++)this.pending.push({time:time+(h+1)*100,h,origin:[...point],shift:shifts[h],weight:fraction[h]});
    return this.latest;
  }
}
