import {block,dense,layernorm,weightsFromFile} from './shared.mjs';
export const PIP=[1,4,7,10], LEADS=[2,6,12], JOINTS=['Index','Middle','Ring','Little'];
const clip=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
const finite=Number.isFinite;
const mean=values=>values.length?values.reduce((a,b)=>a+b,0)/values.length:NaN;
const median=items=>{const a=items.filter(finite).sort((x,y)=>x-y),n=a.length;return n?(a[(n-1)>>1]+a[n>>1])/2:NaN;};
const zeros=(a,b)=>Array.from({length:a},()=>new Float64Array(b));
const base=new URL('.',import.meta.url);
let pending;
async function bytes(name){
  const r=await fetch(new URL(name,base));if(!r.ok)throw Error('The hand model file '+name+' could not be opened.');return r.arrayBuffer();
}
async function verify(buffer,expected){
  if(globalThis.crypto?.subtle){
    const hash=Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',buffer)),v=>v.toString(16).padStart(2,'0')).join('');
    if(hash!==expected)throw Error('The downloaded model files have different versions.');
  }
}
export function unpack(config,history,camera,ridge){
  const weights=weightsFromFile(history),adapter=weightsFromFile(camera);
  const matrices={};for(const [key,spec] of Object.entries(config.ridge)){
    matrices[key]={...spec,data:new Float64Array(ridge,spec.offset,spec.rows*spec.columns)};
  }
  if(weights['input.weight'].length!==85*48||adapter['input.weight'].length!==16*48)throw Error('Incompatible attention weights.');
  return {config,weights,adapter,matrices};
}
export function loadEngine(){
  pending??=Promise.all(['engine.json','history.safetensors','camera.safetensors','ridge.bin'].map(bytes)).then(async ([meta,h,c,r])=>{
    const cfg=JSON.parse(new TextDecoder().decode(meta));
    await Promise.all([verify(h,cfg.network_sha256),verify(c,cfg.camera.weights_sha256),verify(r,cfg.ridge_sha256)]);
    return unpack(cfg,h,c,r);
  }).catch(e=>{pending=null;throw e;});
  return pending;
}
function encode(tokens,w,passes){
  let z=tokens;
  for(let p=0;p<passes;p++)for(let k=0;k<2;k++)z=block(z,w,k);
  const last=z.at(-1);
  const h=Float32Array.from(last,(v,k)=>v+.25*z.reduce((a,t)=>a+t[k],0)/z.length);
  return layernorm(h,w['norm.weight'],w['norm.bias']);
}
function angleAt(row,i){const v=row?.[i];return finite(v)?v:NaN;}
function historyFeatures(hist,kind,mode){
  const chosen=kind==='force'?[12,13,14,15,16,17]:mode==='middle'?PIP:Array.from({length:12},(_,i)=>i);
  const latest=hist.at(-1),tokens=[];
  for(let t=1;t<9;t++){
    const x=new Float32Array(85);
    for(const j of chosen){
      const cur=angleAt(hist[t],j),last=angleAt(latest,j),prev=angleAt(hist[t-1],j);
      if(finite(cur)&&finite(last)){
        x[j]=clip((cur-last)/15,-8,8);x[18+j]=finite(prev)?clip((cur-prev)/10,-8,8):0;x[36+j]=1;
      }
    }
    x[82]=1;tokens.push(x);
  }
  return {tokens,chosen};
}
function velocity(hist,windows,damping,chosen){
  const out=zeros(3,18),last=hist.at(-1);
  for(let h=0;h<3;h++)for(const j of chosen){
    const a=angleAt(last,j),b=angleAt(hist[8-windows[h]],j);
    out[h][j]=finite(a)&&finite(b)?(a-b)/windows[h]*LEADS[h]*damping[h]:0;
  }
  return out;
}
function ridgeRow(tokens,ch){
  const out=[1],T=tokens;
  for(const which of ['latest','last3','all','first','curve','mask'])for(const j of ch){
    const v=which==='latest'?T[7][18+j]:which==='last3'?mean(T.slice(-3).map(r=>r[18+j])):
      which==='all'?mean(T.map(r=>r[18+j])):which==='first'?T[0][j]:
      which==='curve'?T[2][j]-2*T[4][j]+T[6][j]:T[7][36+j];
    out.push(v);
  }
  return out;
}
export function bodyExperts(engine,hist,kind='motion',mode='middle'){
  if(hist.length!==9)throw Error('Nine 50 ms observation bins are needed.');
  if(!['motion_body','motion_middle','force_body'].includes(kind+'_'+mode))throw Error('Unsupported browser observation mode.');
  const {config,weights:w,matrices}=engine,{tokens,chosen}=historyFeatures(hist,kind,mode);
  const nominal=velocity(hist,[2,2,2],[.6,.4,.2],chosen);
  const [windows,damp]=[0,1].map(i=>config.physical[kind].map(a=>a[i]));
  const simple=velocity(hist,windows,damp,chosen);const task=kind==='force'?1:0;
  const input=tokens.map((x,t)=>dense(x,w['input.weight'],w['input.bias'],48)
    .map((v,k)=>v+w.position[t*48+k]+w['task.weight'][task*48+k]));
  const h=encode(input,w,config.passes);
  const net=zeros(3,18);
  if(config.autoregressive){
    let prev=new Float32Array(18);
    for(let l=0;l<3;l++){
      const p=dense(prev.map(v=>v/12),w['previous.weight'],null,48);
      const z=layernorm(h.map((v,j)=>v+w['lead.weight'][48*l+j]+p[j]),w['norm.weight'],w['norm.bias']);
      const delta=dense(z,w['next.weight'],w['next.bias'],18);
      prev=Float32Array.from(delta,(v,j)=>nominal[l][j]+12*v);net[l].set(prev);
    }
  }else{
    const delta=dense(h,w['output.weight'],w['output.bias'],54);
    for(let l=0;l<3;l++)for(let j=0;j<18;j++)net[l][j]=Math.fround(nominal[l][j]+12*delta[l*18+j]);
  }
  const linear=nominal.map(row=>Float64Array.from(row));
  const matrix=matrices[kind+'_'+mode],design=ridgeRow(tokens,chosen);
  if(design.length!==matrix.rows)throw Error('Linear predictor shape differs from the observation schema.');
  const targets=kind==='force'?[12,13,14,15,16,17]:Array.from({length:12},(_,i)=>i);
  for(let l=0;l<3;l++)for(const [j,at] of targets.entries()){
    let delta=0;for(let k=0;k<design.length;k++)delta+=design[k]*matrix.data[k*matrix.columns+l*targets.length+j];
    linear[l][at]=Math.fround(linear[l][at]+Math.fround(delta));
  }
  return [zeros(3,18),simple,linear,net];
}
export function motionGroup(history,kind){
  const ch=kind==='force'?[12,13,14,15,16,17]:PIP;const values=[];
  for(let t=history.length-3;t<history.length;t++)for(const j of ch){
    const a=angleAt(history[t],j),b=angleAt(history[t-1],j);if(finite(a)&&finite(b))values.push(Math.abs(a-b));
  }
  const rate=mean(values)||0,levels=kind==='force'?[.5,3]:[.35,1.5];
  return rate<=levels[0]?0:rate<=levels[1]?1:2;
}
const minIndex=a=>a.reduce((best,v,i)=>v<a[best]?i:best,0);
function mixed(experts,weights,h){
  return Float32Array.from({length:18},(_,j)=>weights.reduce((a,w,k)=>a+w*experts[k][h][j],0));
}
export class BodyFeedback {
  constructor(engine,kind='motion',mode='middle'){
    this.engine=engine;this.kind=kind;this.mode=mode;this.route=engine.config.routes[kind+'_'+mode];
    if(!this.route)throw Error('No measured validation prior for that mode.');
    this.reset();
  }
  reset(){
    this.hist=[];this.pending=[];this.ready=[];this.bin=-1;this.lastPair=null;
    const K=this.engine.config.grid.length;
    this.state=LEADS.map(()=>Array.from({length:4},()=>({sum:new Float64Array(K),n:0})));
    this.count=[0,0,0];
  }
  update(event){
    const {h,group,loss}=event,p=this.route.params.full,decay=Math.pow(2,-1/p.half_life);
    for(const s of [this.state[h][0],this.state[h][1+group]]){
      for(let k=0;k<s.sum.length;k++)s.sum[k]=s.sum[k]*decay+loss[k];
      s.n=s.n*decay+1;
    }
    this.count[h]++;
  }
  step(level){
    const t=++this.bin;
    for(const event of this.ready)this.update(event);
    this.ready=[];this.hist.push(Array.from(level,v=>finite(v)?v:NaN));if(this.hist.length>9)this.hist.shift();
    let issue=null;
    if(t>=9&&(t-9)%5===0){
      const ex=bodyExperts(this.engine,this.hist,this.kind,this.mode),g=motionGroup(this.hist,this.kind);
      const fixed=[],adaptive=[],weights=[];
      for(let h=0;h<3;h++){
        const p=this.route.params.full,all=this.state[h][0],sub=this.state[h][1+g],n=p.prior_count;
        const risk=this.route.prior[h].map((prior,i)=>{
          const pooled=(all.sum[i]+n*prior)/(all.n+n);
          return p.context?(sub.sum[i]+n*pooled)/(sub.n+n):pooled;
        });
        const w=this.engine.config.grid[minIndex(risk)];weights.push(w.slice());
        fixed.push(mixed(ex,this.engine.config.grid[this.route.grid_fixed[h]],h));adaptive.push(mixed(ex,w,h));
        this.pending.push({due:t+LEADS[h],h,group:g,base:this.hist.at(-1).slice(),ex});
      }
      issue={bin:t,experts:ex,fixed,adaptive,weights,count:this.count.slice(),group:g,current:this.hist.at(-1).slice()};
    }
    const ch=this.kind==='force'?[12,13,14,15,16,17]:PIP;
    for(const old of this.pending.filter(v=>v.due===t)){
      const actual=ch.map(j=>angleAt(level,j)-angleAt(old.base,j));const seen=actual.map(finite);
      if(!seen.some(Boolean))continue;
      const loss=this.engine.config.grid.map(w=>{
        const d=mixed(old.ex,w,old.h);return mean(ch.map((j,i)=>seen[i]?Math.abs(actual[i]-d[j]):NaN).filter(finite));
      });
      this.ready.push({h:old.h,group:old.group,loss});
    }
    this.pending=this.pending.filter(v=>v.due>t);
    return issue;
  }
}
export function noiseForecast(engine,angles,seen){
  const {config,adapter:w}=engine,last=angles[8],tokens=[],jitter=[],med=[],trend=[],count=[];
  let observations=0;
  for(let j=0;j<4;j++){
    const r=median([6,7,8].map(t=>seen[t][j]?angles[t][j]:NaN)),e=median([0,1,2].map(t=>seen[t][j]?angles[t][j]:NaN));
    med[j]=finite(r)&&finite(last[j])?r-last[j]:0;trend[j]=finite(e)&&finite(r)?clip(r-e,-36,36):0;
    count[j]=seen.reduce((n,r)=>n+Number(Boolean(r[j])),0);observations+=count[j];
  }
  for(let t=0;t<9;t++){
    const x=new Float32Array(16);
    for(let j=0;j<4;j++){
      const q=angles[t][j],z=last[j],valid=finite(q)&&finite(z);
      x[j]=valid?clip((q-z)/25,-5,5):0;
      x[4+j]=t&&finite(q)&&finite(angles[t-1][j])?clip((q-angles[t-1][j])/15,-5,5):0;
      x[8+j]=Number(valid);x[12+j]=Number(valid&&seen[t][j]);
      if(t>=2&&[q,angles[t-1][j],angles[t-2][j]].every(finite))jitter.push(Math.abs(q-2*angles[t-1][j]+angles[t-2][j]));
    }
    tokens.push(dense(x,w['input.weight'],w['input.bias'],48).map((v,k)=>v+w.position[t*48+k]));
  }
  const noise=median(jitter);const g=observations<18?2:!finite(noise)?2:noise<=3?0:noise<=10?1:2;
  const out=dense(encode(tokens,w,config.camera.passes),w['output.weight'],w['output.bias'],16);
  const robust=[med,...LEADS.map((n,h)=>trend.map(v=>v*[.26,.26,.20][h]*n/6))];
  const learned=robust.map((row,h)=>row.map((v,j)=>count[j]<2?0:v+12*out[4*h+j]));
  const mixedOut=learned.map((row,h)=>row.map((v,j)=>{
    if(count[j]<2)return 0;const blend=config.camera.mixtures[g][h];return blend[1]*robust[h][j]+blend[2]*v;
  }));
  return {offset:mixedOut[0],deltas:mixedOut.slice(1),robust,learned,group:g};
}
