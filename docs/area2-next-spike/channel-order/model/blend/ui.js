(() => {
  'use strict';
  const el=k=>document.getElementById(k);
  const labels={
    ordinary:'The recording retains its original channel order.',
    scrambled:'A fixed permutation moves the channels. Both models use the wrong identity labels.',
    correctly_labelled:'The same permutation moves the channels and their correct identities together.',
    calibrated_rate:'The saved firing-rate assignment recovered 14 of 49 identities in the earlier calibration.',
    calibrated_rate_body:'The saved rate, hand and force assignment recovered 32 of 49 identities in the earlier calibration.'};
  const name=i=>i===49?'Silence':'Unit '+Area2Data.units[i];
  const pct=p=>(100*p).toLocaleString(undefined,{maximumFractionDigits:p<.001?4:2})+'%';
  const example=el('example'),cond=el('condition'),tick=el('tick');
  Area2Data.examples.forEach(e=>example.add(new Option(e.label[0].toUpperCase()+e.label.slice(1),e.key)));
  let imported=null,output=null;
  const source=()=>example.value==='imported'?imported:Area2Data.examples.find(e=>e.key===example.value);
  const originalTick=()=>example.value==='imported'?imported.tick:Area2BlendData.exampleTicks[example.value];
  function outcomeOK(v){
    if(v===undefined)return true;
    return Array.isArray(v)&&v.length>0&&new Set(v).size===v.length&&v.every(x=>Number.isInteger(x)&&x>=0&&x<=49)&&(!v.includes(49)||v.length===1);
  }
  function windowAtTick(){return {...source(),tick:tick.value===''?NaN:tick.valueAsNumber};}
  function save(body,filename){
    const url=URL.createObjectURL(new Blob([JSON.stringify(body,null,2)+'\n'],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
  }
  function update(notice=''){
    const current=windowAtTick(),condition=cond.value;
    el('mappingInfo').textContent=labels[condition]+(condition.startsWith('calibrated_')?' The original assignment used 16 development trials and is reused here for the same channel swap.':'');
    el('ranks').replaceChildren();el('status').textContent=notice;
    try{
      output=Area2Blend.forecast(current,{condition});
      const indices=output.probability.map((v,i)=>i).sort((a,b)=>output.probability[b]-output.probability[a]);
      el('winner').textContent=name(indices[0]);el('confidence').textContent=pct(output.probability[indices[0]])+' forecast probability';
      const actual=current.earliest,changedTick=current.tick!==originalTick();
      el('observed').textContent=actual?.length?actual.map(name).join(' + '):'Unavailable';
      el('mass').textContent=actual?.length?pct(actual.reduce((a,i)=>a+output.probability[i],0))+
        (changedTick?' assigned to the original recorded outcome. Trial time was edited.':' assigned to the recorded outcome.'):'No recorded outcome was supplied.';
      for(const i of indices.slice(0,5)){
        const row=el('ranks').insertRow();
        [name(i),pct(output.probability[i]),pct(output.transformerProbability[i]),pct(output.linearProbability[i])].forEach(v=>row.insertCell().textContent=v);
      }
      el('warning').textContent=output.warnings.join(' ');
      el('outputSave').disabled=false;el('inputSave').disabled=false;
    }catch(error){
      output=null;el('status').textContent='Could not calculate a forecast. '+error.message;
      el('winner').textContent='Unavailable';el('observed').textContent='Unavailable';
      for(const id of ['mass','confidence','warning'])el(id).textContent='';
      el('outputSave').disabled=true;el('inputSave').disabled=true;
    }
  }
  example.addEventListener('change',()=>{tick.value=originalTick();update();});
  cond.addEventListener('change',()=>update());tick.addEventListener('input',()=>update());
  el('upload').addEventListener('change',async event=>{
    try{
      const file=event.target.files[0];if(!file)return;
      if(file.size>2000000)throw Error('Choose one input window smaller than 2 MB.');
      const value=JSON.parse(await file.text());
      if(!outcomeOK(value.earliest))throw Error('Invalid recorded event slots.');
      Area2Blend.forecast(value,{condition:cond.value});
      imported=value;
      if(!example.querySelector('option[value="imported"]'))example.add(new Option('Imported window','imported'));
      example.value='imported';tick.value=value.tick;update('Loaded '+file.name+'.');
    }catch(error){el('status').textContent='Could not load this file. '+error.message;}
    finally{event.target.value='';}
  });
  el('outputSave').addEventListener('click',()=>{if(output)save(output,'area2-blend-forecast.json');});
  el('inputSave').addEventListener('click',()=>{
    const {key,label,...input}=windowAtTick();
    if(input.tick!==originalTick())delete input.earliest;
    save(input,'area2-blend-input.json');
  });
  tick.value=originalTick();update();
})();
