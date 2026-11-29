import {block,dense,layernorm,weightsFromFile} from './shared.mjs';
export const DIGITS=['Thumb','Index','Middle','Ring','Little'];
export const LEADS=[2,6,12];
export const INPUTS={bend:'Finger bends',load:'Fingertip load',paired:'Bends and load',body:'Bends and hand geometry','body-load':'Hand geometry and load'};
export const METHODS={blend:'Combined forecast',raw:'Last measurement or fitting median',hold:'Range-limited hold or fitting median',physical:'Damped motion or load change',linear:'Linear model',attention:'Attention model'};
const active={bend:[0],load:[1],paired:[0,1],body:[0,2],'body-load':[0,1,2]};
const F=30,H=48;
const fmt=Math.fround,finite=Number.isFinite,clip=v=>Math.max(-8,Math.min(8,v));
let loaded;
export async function resource(name,kind='arrayBuffer'){
  if(!/^[a-z0-9.-]+$/i.test(name))throw Error('Unrecognized study resource.');
  const res=await fetch(new URL(name,import.meta.url));
  if(!res.ok)throw Error('The study file '+name+' could not be opened.');
  return res[kind]();
}
async function check(bytes,hash){
  if(!globalThis.crypto?.subtle)return;
  const id=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
  if(id!==hash)throw Error('The model and its data have different versions.');
}
export function unpack(config,weights,coeffs,world){
  const net=weightsFromFile(weights),co={},heads={};
  for(const [name,v] of Object.entries(config.linear)){
    co[name]={...v,coef:new Float64Array(coeffs,v.offset,v.rows.length*30)};
  }
  for(const [name,v] of Object.entries(config.world.arrays)){
    heads[name]={rows:v.rows,coef:new Float64Array(world,v.offset,v.rows*3)};
  }
  return {config,net,co,heads};
}
export function openEngine(){
  loaded??=Promise.all([resource('model.json','json'),resource('grasp.safetensors'),resource('linear.bin'),resource('bottle.bin')]).then(async([cfg,w,c,b])=>{
    await Promise.all([check(w,cfg.weights_sha256),check(c,cfg.linear_sha256),check(b,cfg.world.sha256)]);
    return unpack(cfg,w,c,b);
  }).catch(e=>{loaded=null;throw e;});
  return loaded;
}
export function features(cfg,past,mode){
  if(!Object.hasOwn(active,mode)||past.length!==9)throw Error('Select a supported input and nine previous bins.');
  const use=active[mode],c=cfg.scale.center,s=cfg.scale.scale;
  const z=past.map(row=>Float32Array.from({length:F},(_,j)=>{
    const group=j<5?0:j<10?1:j<20?2:3;
    return use.includes(group)&&finite(row[j])?fmt(fmt(row[j]-c[j])/s[j]):NaN;
  }));
  const tok=[];
  for(let t=1;t<9;t++){
    const a=new Float32Array(F*4);
    for(let j=0;j<F;j++){
      const v=z[t][j],last=z[8][j],prev=z[t-1][j];
      if(!finite(v))continue;
      a[j]=clip(v);a[3*F+j]=1;
      if(finite(last))a[F+j]=clip(fmt(v-last));
      if(finite(prev))a[2*F+j]=clip(fmt(v-prev));
    }
    tok.push(a);
  }
  return tok;
}
function hidden(e,tokens,ctx){
  const w=e.net,c=dense(ctx,w['context.weight'],null,H);
  let z=tokens.map((x,t)=>dense(x,w['input.weight'],w['input.bias'],H).map((v,k)=>fmt(fmt(v+w.position[t*H+k])+w['domain.weight'][k])+c[k]));
  for(let n=0;n<e.config.passes;n++)for(let k=0;k<2;k++)z=block(z,w,k);
  return layernorm(z[7].map((v,j)=>v+.25*z.reduce((sum,t)=>sum+t[j],0)/8),w['norm.weight'],w['norm.bias']);
}
function initial(t,wins){
  const a=t[7];return LEADS.map((lead,h)=>Float32Array.from({length:10},(_,j)=>{
    const [win,damp]=wins[h][Number(j>=5)],prev=t[7-win];
    return a[j]+fmt(a[j]-prev[j])*a[90+j]*prev[90+j]*lead*damp/win;
  }));
}
function linDesign(t,ctx){
  const values=[1],last=t[7];
  for(const feature of ['level','step','last3','all','initial','curve','mask'])for(let j=0;j<F;j++){
    switch(feature){
      case 'level':values.push(last[j]);break;
      case 'step':values.push(last[60+j]);break;
      case 'last3':values.push(fmt(t.slice(5).reduce((a,v)=>a+v[60+j],0)/3));break;
      case 'all':values.push(fmt(t.reduce((a,v)=>a+v[60+j],0)/8));break;
      case 'initial':values.push(t[0][30+j]);break;
      case 'curve':values.push(fmt(t[2][j]-2*t[4][j]+t[6][j]));break;
      case 'mask':values.push(t.reduce((a,v)=>a+v[90+j],0)/8);break;
    }
  }
  return values.concat(Array.from(ctx));
}
function outputHead(e,h,anchor){
  const w=e.net,ar=e.config.autoregressive,n=ar?10:30,result=[];
  const mul=(v,col)=>{
    let out=w.bias[col];for(let k=0;k<H;k++)out+=v[k]*w.readout[k*n+col];return fmt(out);
  };
  let previous=new Float32Array(10);
  for(let l=0;l<3;l++){
    let z=h;
    if(ar){
      const earlier=dense(previous,w['previous.weight'],null,H);
      z=layernorm(h.map((v,i)=>v+w['lead.weight'][l*H+i]+earlier[i]),w['norm.weight'],w['norm.bias']);
    }
    previous=Float32Array.from({length:10},(_,j)=>anchor[l][j]+mul(z,ar?j:l*10+j));result.push(previous);
  }
  return result;
}
export function predict(e,past,mode,context=null){
  const cfg=e.config,ctx=Float32Array.from(context??Array(10).fill(0)),given=context?'given':'hidden';
  const t=features(cfg,past,mode),h=hidden(e,t,ctx),last=t[7];
  const hold=LEADS.map(()=>last.slice(0,10)),phys=initial(t,cfg.physical);
  const regAnchor=initial(t,[[[2,.6],[2,.6]],[[2,.4],[2,.4]],[[2,.2],[2,.2]]]);
  const net=outputHead(e,h,regAnchor),r=e.co[mode],x=linDesign(t,ctx);
  if(!r)throw Error('The selected input has no qualified linear reading.');
  const linear=LEADS.map((_,l)=>Float32Array.from({length:10},(_,j)=>{
    let sum=0;for(let i=0;i<r.rows.length;i++)sum+=x[r.rows[i]]*r.coef[i*30+l*10+j];
    return regAnchor[l][j]+sum;
  }));
  const experts=[hold,phys,linear,net],weights=cfg.blends[mode][given];
  const blend=LEADS.map((_,l)=>Float32Array.from({length:10},(_,j)=>weights[l][Number(j>=5)].reduce((a,v,i)=>a+v*experts[i][l][j],0)));
  const units=series=>series.map(row=>Array.from(row,(v,j)=>fmt(fmt(v*cfg.scale.scale[j])+cfg.scale.center[j])));
  const recent=past.at(-1);
  const raw=LEADS.map(()=>Array.from({length:10},(_,j)=>
    active[mode].includes(Number(j>=5))&&finite(recent[j])?recent[j]:cfg.scale.center[j]));
  return {predictions:{raw,hold:units(hold),physical:units(phys),linear:units(linear),attention:units(net),blend:units(blend)},weights,hidden:h,tokens:t};
}
const mean=a=>{const v=a.filter(finite);return v.length?v.reduce((a,b)=>a+b,0)/v.length:NaN;};
export function bottleHeight(e,past,heights,mode){
  const cfg=e.config.world,route=cfg.settings[mode];if(!route)throw Error('Select a listed bottle input.');
  const withObject=mode==='height'||mode==='paired-height',row=[1];
  if(mode!=='height'){
    const c=Float32Array.from({length:10},()=>0),tokens=features(e.config,past,mode==='paired-height'?'paired':mode);
    row.push(...hidden(e,tokens,c),...tokens[7].slice(0,10));
    for(let j=0;j<10;j++)row.push(fmt(mean(tokens.slice(5).map(t=>t[60+j]))));
    row.push(...tokens[0].slice(30,40));
  }
  const last=heights.at(-1),steps=heights.slice(1).map((v,i)=>fmt(v-heights[i]));
  if(withObject){
    const state=[last,...heights.map(v=>fmt(v-last)),...steps,mean(steps.slice(-3)),mean(steps)];
    row.push(...state.map(v=>finite(v)?v/30:0),...heights.map(v=>Number(finite(v))));
  }
  const w=e.heads[mode+'_linear'],log=e.heads[mode+'_event'];if(row.length!==w.rows)throw Error('Bottle readout does not match its sensor model.');
  const value=[],prob=[];
  for(let k=0;k<3;k++){
    const base=withObject&&finite(last)?last:cfg.priors.level[k];
    const [window,damp]=route.window[k];const earlier=heights[8-window];
    const physical=base+(withObject&&finite(earlier)&&finite(last)?(last-earlier)*damp*LEADS[k]/window:0);
    let correction=0,score=0;
    row.forEach((v,i)=>{correction+=v*w.coef[i*3+k];score+=v*log.coef[i*3+k];});
    const blend=route.blend[k],p=route.p_model[k],baseEvent=withObject&&finite(last)?Number(last>=20):cfg.priors.event[k];
    value.push(blend[0]*base+blend[1]*physical+blend[2]*(base+30*correction));prob.push(p/(1+Math.exp(-score))+(1-p)*baseEvent);
  }
  return {height:value,raisedProbability:prob};
}
