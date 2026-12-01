/** Browser and Node inference for the published FALCON B1 temporal models. */
export const inputs=['neural','sound','both'];
export const methods=['selected','scratch','transfer','linear','last','clock','mean'];
export const edges=[250,500,1000,1500,2200,3200,4800,7000,10000];
const N=48,T=8,H=4,D=12;
const arr=size=>new Float32Array(size);

function matrix(value,rows,cols,integer=false) {
  if(!Array.isArray(value)||value.length!==rows)throw Error('Expected '+rows+' measurement rows.');
  return value.map(row=>{
    if(!Array.isArray(row)||row.length!==cols||!row.every(x=>Number.isFinite(x)&&x>=0&&(!integer||Number.isInteger(x))))throw Error('Invalid measurement row. Expected '+cols+' nonnegative '+(integer?'integer counts.':'band values.'));
    const out=Float32Array.from(row);if(!out.every(Number.isFinite))throw Error('Reading exceeds floating-point range.');
    return out;
  });
}
let fourier;
export function microphoneBands(samples) {
  if(!Array.isArray(samples)||samples.length!==8000||!samples.every(Number.isFinite))throw Error('Supply exactly 8,000 finite microphone samples at 25 kHz.');
  if(!fourier){
    const window=Float64Array.from({length:500},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/499));
    const cos=new Float64Array(200*500),sin=new Float64Array(200*500);
    for(let k=5;k<200;k++)for(let i=0;i<500;i++){const a=2*Math.PI*k*i/500;cos[k*500+i]=Math.cos(a);sin[k*500+i]=Math.sin(a);}
    fourier={window,cos,sin,scale:2/(500*window.reduce((z,v)=>z+v*v,0))};
  }
  const {window,cos,sin,scale}=fourier,result=[];
  for(let t=0;t<T;t++){
    const start=1000*t+500;let mean=0;
    for(let i=0;i<500;i++)mean+=samples[start+i]/500;
    const signal=window.map((v,i)=>v*(samples[start+i]-mean));const power=new Float64Array(8);let band=0;
    for(let k=5;k<200;k++){
      while(k*50>=edges[band+1])band++;
      let real=0,imag=0;for(let i=0;i<500;i++){real+=signal[i]*cos[k*500+i];imag-=signal[i]*sin[k*500+i];}
      power[band]+=scale*(real*real+imag*imag);
    }
    result.push(Float32Array.from(power,Math.log1p));
  }
  return result;
}
function normalize(row,mean,sd,factor=1){
  return Float32Array.from(row,(v,i)=>Math.max(-8,Math.min(8,Math.fround(Math.fround(v*factor)-mean[i])/sd[i])));
}
function dense(x,weight,bias,width){
  const y=arr(width);
  for(let j=0;j<width;j++){let sum=bias?bias[j]:0;const offset=j*x.length;for(let i=0;i<x.length;i++)sum+=weight[offset+i]*x[i];y[j]=sum;}
  return y;
}
function layernorm(x,weight,bias) {
  let mean=0;for(const v of x)mean+=v;mean/=x.length;
  let variance=0;for(const v of x)variance+=(v-mean)**2;
  const inv=1/Math.sqrt(variance/x.length+1e-5);
  return Float32Array.from(x,(v,i)=>(v-mean)*inv*weight[i]+bias[i]);
}
function gelu(v){
  const a=Math.abs(v)/Math.SQRT2,t=1/(1+.3275911*a);
  const erf=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*Math.exp(-a*a);
  return .5*v*(1+Math.sign(v)*erf);
}
function block(values,w,layer){
  const get=name=>w['blocks.'+layer+'.'+name];
  const qkv=values.map(x=>dense(layernorm(x,get('norm1.weight'),get('norm1.bias')),get('qkv.weight'),get('qkv.bias'),3*N));
  return values.map((x,t)=>{
    const mixed=arr(N);
    for(let head=0;head<H;head++){
      const scores=new Float64Array(T);let top=-Infinity;
      for(let j=0;j<T;j++){
        let dot=0;for(let k=0;k<D;k++)dot+=qkv[t][head*D+k]*qkv[j][N+head*D+k];
        scores[j]=dot/Math.sqrt(D);top=Math.max(top,scores[j]);
      }
      let total=0;for(let j=0;j<T;j++){scores[j]=Math.exp(scores[j]-top);total+=scores[j];}
      for(let k=0;k<D;k++){let sum=0;for(let j=0;j<T;j++)sum+=scores[j]*qkv[j][2*N+head*D+k]/total;mixed[head*D+k]=sum;}
    }
    const projected=dense(mixed,get('proj.weight'),get('proj.bias'),N);
    const residual=Float32Array.from(x,(v,i)=>v+projected[i]);
    const hidden=dense(layernorm(residual,get('norm2.weight'),get('norm2.bias')),get('ff.0.weight'),get('ff.0.bias'),96).map(gelu);
    const correction=dense(hidden,get('ff.2.weight'),get('ff.2.bias'),N);
    return residual.map((v,i)=>v+correction[i]);
  });
}
function network(w,neural,sound,m,anchor){
  let x=neural.map((row,t)=>{
    const a=dense(row,w['neural.weight'],null,N),b=dense(sound[t],w['sound.weight'],null,N);
    return Float32Array.from(a,(v,i)=>(m===1?0:v)+(m===0?0:b[i])+w['mode.weight'][m*N+i]+w.times[t*N+i]);
  });
  x=block(block(x,w,0),w,1);
  const result=dense(layernorm(x[7],w['norm.weight'],w['norm.bias']),w['output.weight'],w['output.bias'],93);
  return result.map((v,i)=>v+anchor[i]);
}
function design(neural,sound){
  const x=arr(372);let j=0;
  for(const stream of [neural,sound]){
    for(let t=0;t<T;t+=2)for(let k=0;k<stream[0].length;k++)x[j++]=(stream[t][k]+stream[t+1][k])*.5;
  }
  return x;
}
function linear(x,w,m){
  const y=arr(93);const offset=m*372*93;
  for(let j=0;j<93;j++){
    let total=w.offset[m*93+j];for(let i=0;i<372;i++)total+=x[i]*w.weights[offset+i*93+j];y[j]=total;
  }
  return y;
}
function roundEven(x){const floor=Math.floor(x);return x-floor===.5?floor+(floor%2):Math.round(x);}

export async function createForecaster(spec,buffer){
  if(buffer.byteLength!==spec.bytes)throw Error('Weights file has an unexpected size.');
  const hash=await crypto.subtle.digest('SHA-256',buffer);
  if(Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')!==spec.sha256)throw Error('Weights fingerprint did not match.');
  const groups={};
  for(const [name,fields] of Object.entries(spec.arrays)){
    groups[name]={};for(const [key,f] of Object.entries(fields)){
      if(f.shape.reduce((a,b)=>a*b,1)!==f.length||f.offset<0||4*(f.offset+f.length)>buffer.byteLength)throw Error('Invalid stored tensor '+key);
      groups[name][key]=new Float32Array(buffer,4*f.offset,f.length);
    }
  }
  const w=groups.linear;
  return function predict(record,mode='both',method='selected'){
    if(record?.format!==1||!Array.isArray(record.history_end_ms)||record.history_end_ms.length!==8||
       !record.history_end_ms.every((v,i)=>v===(i-7)*40)||!inputs.includes(mode)||!methods.includes(method))throw Error('Choose a listed mode and supply eight 40 ms bins ending at the forecast time.');
    const reference=method==='mean'||method==='clock';
    let counts=Array.from({length:8},()=>arr(85)),audio=Array.from({length:8},()=>arr(8));
    if(mode!=='sound'&&!reference)counts=matrix(record.event_counts,8,85,true);
    if(mode!=='neural'&&!reference){
      if(record.band_energy!==undefined&&record.microphone_samples!==undefined)throw Error('Supply band energies or raw microphone samples, once.');
      if(record.band_energy!==undefined)audio=matrix(record.band_energy,8,8);
      else{if(record.sample_rate_hz!==25000)throw Error('Raw audio requires a 25 kHz sample rate.');audio=microphoneBands(record.microphone_samples);}
    }
    const n=counts.map(row=>normalize(row,w.neural_mean,w.neural_sd,25)),s=audio.map(row=>normalize(row,w.sound_mean,w.sound_sd));
    const x=design(n,s),rules=method==='selected'?spec.selected[mode]:
      {energy:['mean','last','clock'].includes(method)?method:method+'_'+mode,counts_standardized:['mean','last','clock'].includes(method)?method:method+'_'+mode};
    const done=new Map();
    for(const rule of Object.values(rules)){
      if(done.has(rule))continue;
      let out;
      if(rule==='mean')out=w.y_mean;
      else if(rule==='last')out=Float32Array.from([...audio.at(-1),...counts.at(-1)]);
      else{
        let normalized;
        if(rule==='clock'){
          if(!Number.isFinite(record.elapsed_ms)||record.elapsed_ms<0||record.elapsed_ms>900)throw Error('The clock reference requires elapsed_ms from 0 to 900.');
          const ix=roundEven(record.elapsed_ms/10);normalized=groups.clock.clock.subarray(ix*93,(ix+1)*93);
        }else{
          const [kind,allowed]=rule.split('_'),m=inputs.indexOf(allowed),anchor=linear(x,w,m);
          if(kind==='linear')normalized=anchor;
          else{
            const members=spec.seeds.map(seed=>network(groups[kind+'-'+seed],n,s,m,anchor));
            normalized=arr(93);for(let i=0;i<93;i++)normalized[i]=(members[0][i]+members[1][i]+members[2][i])/3;
          }
        }
        out=Float32Array.from(normalized,(v,i)=>v*w.y_sd[i]+w.y_mean[i]);
      }
      if(!out.every(Number.isFinite))throw Error('Forecast contains a nonfinite number.');done.set(rule,out);
    }
    return {source:'FALCON B1',input_mode:mode,method,used:rules,energy_window_ms:[20,40],event_window_ms:[0,40],band_edges_hz:edges,
      band_energy:method==='last'&&mode==='neural'?null:Array.from(done.get(rules.energy).subarray(0,8)),
      expected_events:method==='last'&&mode==='sound'?null:Array.from(done.get(rules.counts_standardized).subarray(8),v=>Math.max(0,v))};
  };
}
export async function loadBrowserModel(){
  const [manifest,weights]=await Promise.all([fetch(new URL('weights.json',import.meta.url)),fetch(new URL('weights.bin',import.meta.url))]);
  if(!manifest.ok||!weights.ok)throw Error('The model files could not be read.');
  return createForecaster(await manifest.json(),await weights.arrayBuffer());
}
