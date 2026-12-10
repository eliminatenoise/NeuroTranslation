/* Optional compact ensemble; load the adjacent base model and blend-data first. */
(() => {
  'use strict';
  const f32=Math.fround,N=49,ordered=Array.from({length:N},(_,i)=>i),cache=new WeakMap();
  function requireValue(test,message){if(!test)throw new TypeError(message);}
  function array(tensor,shape){
    requireValue(tensor.shape.join(',')===shape.join(','),'Unexpected linear coefficient dimensions.');
    const bytes=Uint8Array.from(atob(tensor.f64le),c=>c.charCodeAt(0)),dv=new DataView(bytes.buffer);
    const length=shape.reduce((x,y)=>x*y,1);
    requireValue(bytes.length===8*length,'Invalid linear coefficient size.');
    const out=Float64Array.from({length},(_,i)=>dv.getFloat64(8*i,true));
    requireValue(out.every(Number.isFinite),'Invalid linear coefficient.');
    return out;
  }
  function weights(d){
    if(!cache.has(d)) cache.set(d,{clock:array(d.clock,[21,50]),w:array(d.weights,[114,49]),mean:array(d.center,[113]),scale:array(d.scale,[113])});
    return cache.get(d);
  }
  function checkRow(row,n,accept,message){
    requireValue(Array.isArray(row)&&row.length===n&&Array.from(row).every(accept),message);
  }
  function prepare(input,d){
    requireValue(input && typeof input==='object','Supply one forecast window.');
    requireValue(Number.isSafeInteger(input.tick)&&input.tick>=0,'tick must be a nonnegative integer counting 50 ms forecast steps.');
    requireValue(Array.isArray(input.body)&&input.body.length===8&&Array.isArray(input.present)&&input.present.length===8,'Supply eight time bins of measured hand and force readings.');
    const warnings=new Set();
    if(input.tick>d.fitTickRange[1])warnings.add('The tick exceeds the range seen in fitting. The clock uses its final bin.');
    const body=input.body.map((row,j)=>{
      checkRow(input.present[j],5,v=>v===true,'The linear model requires all five measured signals in every bin.');
      checkRow(row,5,v=>Number.isFinite(v)&&Number.isFinite(f32(v)),'Hand and force readings must be finite FP32 values.');
      return row.map((v,k)=>{
        const x=f32(v);
        if(x<d.fitBodyMinimum[k]||x>d.fitBodyMaximum[k])warnings.add('At least one hand or force reading is outside the fitting range.');
        return x;
      });
    });
    let counts,ages;
    if('spikesMs' in input){
      requireValue(!('counts' in input||'ageBins' in input),'Supply spike times or binned counts and ages.');
      checkRow(input.spikesMs,N,Array.isArray,'Supply 49 spike-time arrays.');
      counts=Array.from({length:8},()=>Array(N).fill(0));
      ages=input.spikesMs.map((times,k)=>{
        let last=-Infinity;
        for(const t of times){
          requireValue(Number.isFinite(t)&&t<0&&t>=last,'Spike times must be ordered, finite and strictly earlier than the cutoff.');
          if(t>=-400)counts[8+Math.floor(t/50)][k]++;
          last=t;
        }
        return Area2Data.ageCutoffsMs.filter(edge=>-last>=edge).length;
      });
    }else{counts=input.counts;ages=input.ageBins;}
    requireValue(Array.isArray(counts)&&counts.length===8,'Supply eight rows of spike counts.');
    for(const row of counts){
      checkRow(row,N,v=>Number.isSafeInteger(v)&&v>=0&&v<=32767,'Each spike count must fit the source recording format (0–32,767).');
      if(row.some(v=>v>d.fitMaxCount))warnings.add('At least one spike count exceeds the fitting range.');
    }
    checkRow(ages,N,v=>Number.isInteger(v)&&v>=0&&v<=8,'Supply 49 last-spike age categories from 0 to 8.');
    return {counts,ages,body,tick:input.tick,warnings:[...warnings]};
  }
  function softmax(logits){
    requireValue(logits.every(Number.isFinite),'The linear model exceeded its numerical range.');
    const peak=Math.max(...logits),exp=logits.map(x=>Math.exp(x-peak)),sum=exp.reduce((a,b)=>a+b,0);
    return exp.map(v=>v/sum);
  }
  function linear(input,condition,d){
    const {counts,ages,body,tick}=input;
    const w=weights(d),xp=Area2Data.experiment,clockBin=Math.min(Math.floor(tick/2),20);
    const slotToSource=condition==='ordinary'?ordered:xp.wireToSource;
    const labels=condition==='correctly_labelled'?slotToSource:condition==='calibrated_rate'?xp.rateLabels:condition==='calibrated_rate_body'?xp.rateBodyLabels:ordered;
    const trainingToSource=new Array(N),sourceToTraining=new Array(N);
    slotToSource.forEach((source,i)=>{const label=labels[i];sourceToTraining[source]=label;trainingToSource[label]=source;});
    requireValue(new Set(trainingToSource).size===N&&!trainingToSource.includes(undefined),'Invalid saved channel assignment.');
    const features=[],prev=[],atten=[],silence=w.clock[clockBin*50+49];
    let rates=0;
    for(let k=0;k<N;k++){
      const source=trainingToSource[k],last=counts[7][source];
      let before=0;for(let j=0;j<7;j++)before+=counts[j][source];
      features.push(Math.sqrt(last));prev.push(Math.sqrt(before));
      atten[k]=last+before+d.strength*w.clock[clockBin*50+k]/(1-silence);rates+=atten[k];
    }
    features.push(...prev);
    for(const fields of [[0,1],[2,3,4]]){
      for(const lag of [0,1,4]) for(const k of fields)features.push(lag?body[7][k]-body[7-lag][k]:body[7][k]);
    }
    requireValue(features.length===113,'Invalid linear feature width.');
    const normalized=features.map((v,i)=>(v-w.mean[i])/w.scale[i]);
    const ageTerms=atten.map((v,k)=>Math.log((v/rates)*(1-silence))+d.ageCoefficients[ages[trainingToSource[k]]]);
    const ageConditional=softmax(ageTerms);
    const adjusted=ageConditional.map((v,k)=>{
      let correction=w.w[113*N+k];
      for(let j=0;j<113;j++)correction+=normalized[j]*w.w[j*N+k];
      return Math.log(v*(1-silence))+correction;
    });
    const p=softmax(adjusted);
    return [...sourceToTraining.map(k=>p[k]*(1-silence)),silence];
  }
  function forecast(input,options={},d=globalThis.Area2BlendData){
    requireValue(options&&typeof options==='object'&&!Array.isArray(options)&&Object.keys(options).every(k=>k==='condition'),'The blend accepts only the channel-assignment option.');
    const condition=options.condition??'ordinary';
    requireValue(Area2Forecast.conditions.includes(condition),'Unknown channel assignment.');
    const prepared=prepare(input,d),linearProbability=linear(prepared,condition,d);
    const transformer=Area2Forecast.forecast({counts:prepared.counts,ageBins:prepared.ages,body:prepared.body,present:input.present},{arm:'named_body',condition}).probability;
    const probability=linearProbability.map((v,i)=>(1-d.weightTransformer)*v+d.weightTransformer*transformer[i]);
    for(const vector of [linearProbability,transformer,probability]){
      requireValue(vector.every(v=>Number.isFinite(v)&&v>=0&&v<=1)&&Math.abs(vector.reduce((a,b)=>a+b,0)-1)<1e-9,'This input produced an invalid probability vector.');
    }
    return {condition,tick:prepared.tick,clockBin:Math.min(Math.floor(prepared.tick/2),20),physicalUnitOrder:Area2Data.units,
      weightTransformer:d.weightTransformer,silenceIndex:N,linearProbability,transformerProbability:transformer,probability,warnings:prepared.warnings};
  }
  globalThis.Area2Blend=Object.freeze({forecast});
})();
