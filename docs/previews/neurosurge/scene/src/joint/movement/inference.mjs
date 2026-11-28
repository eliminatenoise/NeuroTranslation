/** Local forecasts from one trained temporal network across five recording systems. */
import {dense,layernorm,gelu,block} from './math.mjs';
export const sources=['M1-A','M1-B','WAY','B1','HVC'];
export const modes=['neural','body','combined'];
export const methods=['shared','linear','clock','mean'];
export const edges=[250,500,1000,1500,2200,3200,4800,7000,10000];
const widths=[86,86,86,93,20],N=48,R=8;
const v=n=>new Float32Array(n),f=Math.fround;
const binEnds=[-280,-240,-200,-160,-120,-80,-40,0];
function rows(value,width,nullable=false){
  if(!Array.isArray(value)||value.length!==8)throw Error('Supply eight rows of measurements.');
  return value.map(line=>{
    if(!Array.isArray(line)||line.length!==width||line.some(x=>!(nullable&&x===null)&&(!Number.isFinite(x)||!Number.isFinite(f(x)))))throw Error('A row needs '+width+' valid measurements.');
    return Float32Array.from(line,x=>x===null?NaN:x);
  });
}
const empty=(width,missing=false)=>Array.from({length:8},()=>missing?v(width).fill(NaN):v(width));
function norm(row,mean,sd,mask=false){
  const c=row.length,out=v(c*(mask?2:1));
  for(let i=0;i<c;i++)if(Number.isFinite(row[i])){
    out[i]=Math.min(8,Math.max(-8,f(f(row[i]-mean[i])/sd[i])));if(mask)out[c+i]=1;
  }
  return out;
}
export function pooled(row){
  const values=Array.from(row).sort((a,b)=>a-b),n=values.length;
  const avg=values.reduce((s,x)=>s+x,0)/n;
  const q=p=>{const j=(n-1)*p,k=Math.floor(j);return values[k]+(j-k)*(values[Math.ceil(j)]-values[k]);};
  return Float32Array.from([avg,Math.sqrt(values.reduce((s,x)=>s+(x-avg)**2,0)/n),
    values.filter(x=>x>0).length/n,values.filter(x=>x>=2).length/n,...[.1,.25,.5,.75,.9,.95].map(q),
    Math.sqrt(values.reduce((s,x)=>s+x*x,0)/n),values[n-1]]);
}
const tables=new Map();
export function bands(pcm,rate){
  if(![25000,30000].includes(rate)||!Array.isArray(pcm)||pcm.length!==rate*8/25||!pcm.every(Number.isFinite))throw Error('Supply 320 ms of finite microphone samples at this recording system’s original rate.');
  const n=rate/50;
  if(!tables.has(n)){
    const win=Float64Array.from({length:n},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(n-1)));
    const cos=new Float64Array(200*n),sin=new Float64Array(200*n);
    for(let k=5;k<200;k++)for(let i=0;i<n;i++){const a=2*Math.PI*k*i/n;cos[k*n+i]=Math.cos(a);sin[k*n+i]=Math.sin(a);}
    tables.set(n,{win,cos,sin,scale:2/(n*win.reduce((s,x)=>s+x*x,0))});
  }
  const {win,cos,sin,scale}=tables.get(n);
  return Array.from({length:8},(_,t)=>{
    const origin=2*n*t+n;let mean=0;for(let i=0;i<n;i++)mean+=pcm[origin+i]/n;
    const a=win.map((w,i)=>(pcm[origin+i]-mean)*w),out=new Float64Array(8);let b=0;
    for(let k=5;k<200;k++){while(k*50>=edges[b+1])b++;
      let re=0,im=0;for(let i=0;i<n;i++){re+=a[i]*cos[k*n+i];im-=a[i]*sin[k*n+i];}
      out[b]+=scale*(re*re+im*im);}
    return Float32Array.from(out,Math.log1p);
  });
}
function pair(a,k){
  const out=v(4*k);for(let t=0;t<4;t++)for(let j=0;j<k;j++)out[t*k+j]=f(a[2*t][j]+a[2*t+1][j])*.5;return out;
}
function masks(a,k){
  const out=v(k);for(const x of a)for(let j=0;j<k;j++)out[j]+=x[k+j]/8;return out;
}
export function inputs(source,row,mode,w){
  const d=sources.indexOf(source),useN=mode!=='body',useB=mode!=='neural';
  if(d<3){
    const nr=useN&&row.neural!=null?rows(row.neural,64,true):empty(64,true);
    const br=useB&&row.body!=null?rows(row.body,22,true):empty(22,true);
    if(![nr,br].some(a=>a.some(b=>b.some(Number.isFinite))))throw Error('The selected inputs contain no measured values.');
    const n=nr.map(x=>norm(x,w.n_mean,w.n_sd,true)),b=br.map(x=>norm(x,w.b_mean,w.b_sd,true));
    return {n,b,pop:empty(1),design:Float32Array.from([1,...pair(n,64),...masks(n,64),...pair(b,22),...masks(b,22)])};
  }
  let counts=empty(d===3?85:1),summary=empty(12),sound=empty(8);
  if(useN){
    if(d===4&&row.population_summary!=null&&row.event_counts==null){
      summary=rows(row.population_summary,12);
      if(summary.some(a=>a.some(x=>x<0)||a[2]>1||a[3]>1))throw Error('Population summaries need nonnegative values and valid fractions.');
    }else{
      if(row.population_summary!=null)throw Error('Supply local counts or one HVC population summary per bin.');
      const width=d===3?85:row.event_counts?.[0]?.length;
      if(!Number.isInteger(width)||width<1)throw Error('Supply the local per-channel event counts.');
      counts=rows(row.event_counts,width);
      if(counts.some(a=>a.some(x=>x<0||!Number.isInteger(x))))throw Error('Event counts must be nonnegative integers.');
      summary=counts.map(pooled);
    }
  }
  if(useB){
    if(row.band_energy!=null&&row.microphone_samples!=null)throw Error('Choose raw sound or band energies.');
    if(row.band_energy!=null){sound=rows(row.band_energy,8);if(sound.some(a=>a.some(x=>x<0)))throw Error('Measured band energies must be nonnegative.');}
    else{const rate=d===3?25000:30000;if(row.sample_rate_hz!==rate)throw Error('Use the source microphone rate of '+rate+' Hz.');sound=bands(row.microphone_samples,rate);}
  }
  const n=d===3?counts.map(x=>norm(x.map(y=>y*25),w.neural_mean,w.neural_sd)):empty(1);
  const b=sound.map(x=>norm(x,w.sound_mean,w.sound_sd)),pop=summary.map(x=>norm(x,w.pop_mean,w.pop_sd));
  const neural=d===3?n:pop;
  return {n,b,pop,design:Float32Array.from([...pair(neural,neural[0].length),...pair(b,8)])};
}
function right(x,w,offset,columns,stride=columns,bias=null){
  const out=v(columns);
  for(let j=0;j<columns;j++){let sum=bias?bias[j]:0;
    for(let i=0;i<x.length;i++)sum+=x[i]*w[offset+i*stride+j];out[j]=sum;}
  return out;
}
function temporal(net,d,p,md,anchor){
  let tokens=p.n.map((x,t)=>{
    const a=right(x,net.neural,d*128*N,N),b=right(p.b[t],net.body,d*44*N,N);
    if(d>=3){
      const v1=dense(p.pop[t],net['vocal_population.weight'],null,N),v2=dense(p.b[t],net['vocal_sound.weight'],null,N);
      for(let j=0;j<N;j++){a[j]+=v1[j];b[j]+=v2[j];}
    }
    return Float32Array.from(a,(z,i)=>(md===1?0:z)+(md===0?0:b[i])+net['domain.weight'][d*N+i]+net['mode.weight'][md*N+i]+net.times[t*N+i]);
  });
  for(let index=0;index<2;index++){
    tokens=block(tokens,net,index);
    const offset=(index*5+d)*N*R;
    tokens=tokens.map(x=>{
      const delta=right(right(x,net.down,offset,R).map(gelu),net.up,offset,N);
      return x.map((v,j)=>v+delta[j]);
    });
  }
  const z=layernorm(tokens[7],net['norm.weight'],net['norm.bias']);
  const delta=right(z,net.readout,d*N*93,widths[d],93,net.bias.subarray(d*93));
  if(d>=3){const shared=dense(z,net['vocal_readout.weight'],null,8);for(let i=0;i<8;i++)delta[i]+=shared[i];}
  return delta.map((x,j)=>x+anchor[j]);
}
function roundEven(x){const k=Math.floor(x);return x-k===.5?k+k%2:Math.round(x);}
export async function createForecaster(spec,buffer){
  if(buffer.byteLength!==spec.bytes)throw Error('Incomplete weights file.');
  const hash=await crypto.subtle.digest('SHA-256',buffer);
  if(Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')!==spec.sha256)throw Error('The stored weights differ from their fingerprint.');
  const all={};
  for(const [group,fields] of Object.entries(spec.weights)){
    all[group]={};for(const [k,a] of Object.entries(fields)){
      if(!Number.isSafeInteger(a.offset)||a.offset<0||a.shape.reduce((x,y)=>x*y,1)!==a.length||4*(a.offset+a.length)>buffer.byteLength)throw Error('Invalid stored parameter '+k);
      all[group][k]=new Float32Array(buffer,a.offset*4,a.length);
    }
  }
  return function forecast(source,row,mode='combined',method='shared'){
    const d=sources.indexOf(source),md=modes.indexOf(mode);
    if(d<0||md<0||!methods.includes(method))throw Error('Choose a listed source, input and model.');
    const w=all[source],width=widths[d];let raw;
    if(method==='mean')raw=v(width);
    else if(method==='clock'){
      if(!Number.isFinite(row.elapsed_s)||row.elapsed_s<0)throw Error('Supply elapsed_s from the known trial onset.');
      const i=d<3?Math.floor(f(f(row.elapsed_s)/f(.2))):roundEven(f(f(row.elapsed_s)*100));
      if(d>=3&&i>=w.clock.length/width)throw Error('Elapsed time exceeds the fitted motif clock.');
      const lo=Math.min(i,w.clock.length/width-1)*width;raw=w.clock.subarray(lo,lo+width);
    }else{
      const p=inputs(source,row,mode,w),offset=md*p.design.length*width;
      const anchor=right(p.design,d<3?w.ridge:w.weights,offset,width,width,d<3?null:w.offset.subarray(md*width));
      raw=method==='shared'?temporal(all.joint,d,p,md,anchor):anchor;
    }
    const values=Float32Array.from(raw,(x,i)=>f(x*w.y_sd[i])+w.y_mean[i]);
    if(!values.every(Number.isFinite))throw Error('The forecast contained a nonfinite value.');
    if(d!==2){for(let j=d<2?22:8;j<values.length;j++)values[j]=Math.max(0,values[j]);}
    if(d===4){values[10]=Math.min(1,values[10]);values[11]=Math.min(1,values[11]);}
    return {normalized:Array.from(raw),values:Array.from(values)};
  };
}
export function recordingFormat(r,mode=null){
  if(r?.format!==1||!sources.includes(r.source)||!Array.isArray(r.history_end_ms)||r.history_end_ms.length!==8||
    !r.history_end_ms.every((x,i)=>x===binEnds[i])||!Array.isArray(r.windows)||!r.windows.length)throw Error('Supply a format 1 recording with the source and eight 40 ms history bins.');
  let time=-Infinity,trial,roster=null;const seen=new Set();
  for(const w of r.windows){if(!Number.isFinite(w?.time_s)||w.time_s<=time||!Number.isInteger(w.trial))throw Error('Recording times must increase and trial IDs must be whole numbers.');
    if(r.source==='HVC'&&mode&&mode!=='body'&&w.event_counts!=null){
      const counts=w.event_counts;
      if(!Array.isArray(counts)||counts.length!==8||!Array.isArray(counts[0])||!counts[0].length)throw Error('HVC counts require eight rows from the same local cluster roster.');
      const width=counts[0].length;
      if(roster!==null&&width!==roster)throw Error('The number of local HVC clusters must stay the same across recording windows.');
      roster=width;
    }
    if(w.trial!==trial){if(seen.has(w.trial))throw Error('Keep each trial together in order.');seen.add(w.trial);trial=w.trial;}time=w.time_s;}
  return r;
}
