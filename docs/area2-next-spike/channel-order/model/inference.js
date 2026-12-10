/* Offline inference for the compact Area 2 unit-token transformers. */
(() => {
  'use strict';
  const N = 49, WIDTH = 16, f32 = Math.fround;
  const conditions = ['ordinary','scrambled','correctly_labelled','calibrated_rate','calibrated_rate_body'];
  const canonical = Array.from({length:N},(_,i)=>i);
  const cache = new WeakMap();

  function check(condition,message) {
    if (!condition) throw new TypeError(message);
  }
  function vector(value,n,name,accept) {
    check(Array.isArray(value) && value.length===n && Array.from(value).every(accept),name+' must have '+n+' valid entries.');
    return value;
  }
  function rows(value,n,m,name,accept) {
    check(Array.isArray(value) && value.length===n,name+' must have '+n+' rows.');
    value.forEach(row=>vector(row,m,name,accept));
  }
  function inputFeatures(input,data,hideBody) {
    check(input && typeof input==='object','Provide a window object.');
    let counts=input.counts,ages=input.ageBins;
    if ('spikesMs' in input) {
      check(counts===undefined && ages===undefined,'Choose raw spike times or binned counts and ages.');
      vector(input.spikesMs,N,'spikesMs',Array.isArray);
      counts=Array.from({length:8},()=>Array(N).fill(0));
      ages=input.spikesMs.map((train,unit)=>{
        let previous=-Infinity;
        for(const t of train) {
          check(Number.isFinite(t) && t<0 && t>=previous,'Spike times must be finite, ordered and strictly before the forecast cutoff.');
          previous=t;
          if(t>=-400) counts[8+Math.floor(t/50)][unit]++;
        }
        return data.ageCutoffsMs.filter(edge=>-previous>=edge).length;
      });
    }
    rows(counts,8,N,'counts',v=>Number.isSafeInteger(v)&&v>=0);
    vector(ages,N,'ageBins',v=>Number.isInteger(v)&&v>=0&&v<=8);
    rows(input.present,8,5,'present',v=>typeof v==='boolean');
    rows(input.body,8,5,'body',v=>v===null||Number.isFinite(v));
    const neural=canonical.map(unit=>{
      const f=new Float32Array(17);
      for(let i=0;i<8;i++) f[i]=Math.log1p(counts[i][unit]);
      f[8+ages[unit]]=1;
      return f;
    });
    const body=new Float32Array(80);
    for(let bin=0;bin<8;bin++) for(let k=0;k<5;k++) {
      if(!input.present[bin][k]) continue;
      const value=input.body[bin][k];
      check(Number.isFinite(value),'An available body reading needs a finite number.');
      const raw=f32(value),normalized=f32((raw-data.mean[k])/data.scale[k]);
      check(Number.isFinite(raw)&&Number.isFinite(normalized),'A body reading exceeds the model’s numeric range.');
      if(!hideBody) {
        body[10*bin+k]=normalized;
        body[10*bin+5+k]=1;
      }
    }
    return {neural,body};
  }
  function decoded(record) {
    if(cache.has(record)) return cache.get(record);
    const tensors={};
    for(const [name,t] of Object.entries(record.tensors)) {
      const raw=Uint8Array.from(atob(t.f32le),c=>c.charCodeAt(0));
      const n=t.shape.reduce((a,b)=>a*b,1);
      check(raw.length===4*n,'Invalid weight byte count.');
      const view=new DataView(raw.buffer);
      tensors[name]={shape:t.shape,values:Float32Array.from({length:n},(_,i)=>view.getFloat32(4*i,true))};
    }
    cache.set(record,tensors);
    return tensors;
  }
  function linear(v,w,b) {
    const [nout,nin]=w.shape, out=new Float32Array(nout);
    for(let i=0;i<nout;i++) {
      let sum=b.values[i];
      for(let j=0;j<nin;j++) sum+=w.values[i*nin+j]*v[j];
      out[i]=sum;
    }
    return out;
  }
  function normalize(v,weight,bias) {
    let mean=0,variance=0;
    for(const value of v) mean+=value;
    mean/=v.length;
    for(const value of v) variance+=(value-mean)**2;
    const inv=1/Math.sqrt(variance/v.length+1e-5);
    return Float32Array.from(v,(a,i)=>(a-mean)*inv*weight.values[i]+bias.values[i]);
  }
  function softmax(logits) {
    const peak=Math.max(...logits);
    const exp=Float64Array.from(logits,v=>Math.exp(v-peak));
    let sum=0;for(const v of exp) sum+=v;
    return Array.from(exp,v=>v/sum);
  }
  function gelu(x) {
    // Gaussian error function approximation 7.1.26 (Abramowitz and Stegun).
    const z=Math.abs(x)/Math.SQRT2,t=1/(1+0.3275911*z);
    const p=(((((1.061405429*t-1.453152027)*t+1.421413741)*t-0.284496736)*t+0.254829592)*t);
    return .5*x*(1+Math.sign(x)*(1-p*Math.exp(-z*z)));
  }
  function forward(record,features,order,labels) {
    const t=decoded(record);
    const affine=(v,k)=>linear(v,t[k+'.weight'],t[k+'.bias']);
    const norm=(v,k)=>normalize(v,t[k+'.weight'],t[k+'.bias']);
    const body=affine(features.body,'body'), embed=t['identities.weight'];
    const tokens=order.map((source,i)=>{
      const z=affine(features.neural[source],'history');
      for(let j=0;j<WIDTH;j++) {
        if(embed) z[j]=z[j]+embed.values[WIDTH*labels[i]+j];
        z[j]+=body[j];
      }
      return z;
    });
    const qkv=tokens.map(v=>linear(norm(v,'norm'),t['attn.in_proj_weight'],t['attn.in_proj_bias']));
    const pooled=new Float32Array(WIDTH),logits=[];
    for(let i=0;i<N;i++) {
      const mix=new Float32Array(WIDTH);
      for(let head=0;head<4;head++) {
        const offset=head*4, scores=[];
        for(let j=0;j<N;j++) {
          let dot=0;
          for(let d=0;d<4;d++) dot+=qkv[i][offset+d]*qkv[j][WIDTH+offset+d];
          scores.push(f32(dot/2));
        }
        const attention=softmax(scores).map(f32);
        for(let d=0;d<4;d++) {
          let value=0;
          for(let j=0;j<N;j++) value+=attention[j]*qkv[j][2*WIDTH+offset+d];
          mix[offset+d]=value;
        }
      }
      const z=affine(mix,'attn.out_proj');
      for(let j=0;j<WIDTH;j++) z[j]+=tokens[i][j];
      const ff=affine(affine(norm(z,'ff.0'),'ff.1').map(gelu),'ff.3');
      for(let j=0;j<WIDTH;j++) {z[j]+=ff[j];pooled[j]+=z[j];}
      logits.push(affine(z,'score')[0]);
    }
    logits.push(affine(pooled.map(v=>v/N),'quiet')[0]);
    const slotProb=softmax(logits),physical=Array(N+1);
    order.forEach((source,i)=>{physical[source]=slotProb[i];});
    physical[N]=slotProb[N];
    return physical;
  }
  function forecast(input,{arm='named_body',condition='ordinary',hideBody=false}={},data=globalThis.Area2Data) {
    check(data?.format===1,'Load the version 1 model weights first.');
    check(arm==='named_body'||arm==='shared_body','Unknown model.');
    check(conditions.includes(condition),'Unknown channel assignment.');
    const exp=data.experiment,features=inputFeatures(input,data,hideBody);
    const order=condition==='ordinary'?canonical:exp.wireToSource;
    const labels=condition==='correctly_labelled'?order:condition==='calibrated_rate'?exp.rateLabels:
      condition==='calibrated_rate_body'?exp.rateBodyLabels:canonical;
    const bySeed=data.weights[arm].map(seed=>forward(seed,features,order,labels));
    for(const probabilities of bySeed) {
      check(probabilities.every(v=>Number.isFinite(v)&&v>=0&&v<=1),'The model could not produce finite probabilities for this input.');
    }
    const probability=bySeed[0].map((v,i)=>(v+bySeed[1][i])/2);
    return {units:data.units,silenceIndex:N,probability,bySeed};
  }
  globalThis.Area2Forecast=Object.freeze({forecast,inputFeatures,conditions});
})();
