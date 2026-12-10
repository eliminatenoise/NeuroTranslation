(() => {
  'use strict';
  const data=globalThis.Area2Data, engine=globalThis.Area2Forecast;
  const el=id=>document.getElementById(id);
  const texts={
    ordinary:'The inputs retain their recorded unit identities.',
    scrambled:'The same permutation moves all eight count bins and the spike-age category together. The model still receives the old identity labels.',
    correctly_labelled:'The same permutation moves each unit’s data and its correct identity label together.',
    calibrated_rate:'A separate experiment matched units by firing rate in the first 16 development trials. The fixed assignment recovered 14 of 49 identities.',
    calibrated_rate_body:'A separate experiment matched units by firing rate and its association with measured hand position and force in the first 16 development trials. This fixed assignment recovered 32 of 49 identities.'};
  const percent=p=>(100*p).toLocaleString(undefined,{maximumFractionDigits:p<.001?4:2})+'%';
  const name=i=>i===49?'Silence':'Unit '+data.units[i];
  for(const sample of data.examples) el('example').add(new Option(sample.label[0].toUpperCase()+sample.label.slice(1),sample.key));
  let imported=null,last=null;
  const chosen=()=>el('example').value==='imported'?imported:data.examples.find(x=>x.key===el('example').value);
  function save(value,name) {
    const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)+'\n'],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
  }
  function putRow(tbody,values) {
    const tr=tbody.insertRow();for(const value of values)tr.insertCell().textContent=value;
  }
  function render(){
    const s=chosen(),arm=el('arm').value,condition=el('condition').value,hideBody=el('hideBody').checked;
    let p;
    try { p=engine.forecast(s,{arm,condition,hideBody}); }
    catch(error) {
      last=null;el('winner').textContent='Unavailable';el('confidence').textContent='';
      el('observed').textContent='Unavailable';el('observedProbability').textContent='';
      el('ranking').tBodies[0].replaceChildren();el('saveForecast').disabled=true;
      el('status').textContent='Could not calculate this forecast. '+error.message;return;
    }
    el('saveForecast').disabled=false;
    const order=p.probability.map((v,i)=>i).sort((a,b)=>p.probability[b]-p.probability[a]);
    el('explanation').textContent=texts[condition]+(condition.startsWith('calibrated_')?' This demonstration reuses that assignment for the same simulated channel swap.':'')+
      (arm==='shared_body'&&condition!=='ordinary'?' The shared model ignores unit labels.':'');
    el('winner').textContent=name(order[0]);el('confidence').textContent=percent(p.probability[order[0]])+' forecast probability';
    const observed=s.earliest;
    el('observed').textContent=observed?.length?observed.map(name).join(' + '):'Unavailable';
    el('observedProbability').textContent=observed?.length?percent(observed.reduce((sum,i)=>sum+p.probability[i],0))+
      (observed.length>1?' assigned to the tied units together':' assigned to the recorded outcome'):'No outcome was supplied with this input.';
    const rank=el('ranking').tBodies[0];rank.replaceChildren();order.slice(0,5).forEach(i=>putRow(rank,[name(i),percent(p.probability[i])]));
    const t=el('body').tBodies[0];t.replaceChildren();s.body.forEach((row,i)=>putRow(t,[(i-7)*50-1,...row.map((v,j)=>!s.present[i][j]||hideBody?'Missing':v.toFixed(2))]));
    const features=engine.inputFeatures(s,data,hideBody),canvas=el('raster'),ctx=canvas.getContext('2d');
    ctx.fillStyle='#15353b';ctx.fillRect(0,0,canvas.width,canvas.height);
    for(let i=0;i<49;i++) for(let j=0;j<8;j++){
      const count=Math.round(Math.expm1(features.neural[i][j]));
      if(count>0){const v=Math.min(1,Math.log1p(count)/Math.log(7));ctx.fillStyle='rgb('+[54+172*v,130+116*v,145+82*v].map(Math.round).join(',')+')';ctx.fillRect(j*85+1,i*6,83,5);}
    }
    last={model:arm,condition,bodySignalsMasked:hideBody,physicalUnitOrder:data.units,
      silenceIndex:49,probability:p.probability,seedProbabilities:p.bySeed,observedEarliestSlots:observed||null};
  }
  for(const id of ['example','arm','condition','hideBody'])el(id).addEventListener('change',()=>{
    el('status').textContent='';render();
  });
  el('upload').addEventListener('change',async event=>{
    try{
      const f=event.target.files[0];if(!f)return;
      if(f.size>2000000)throw Error('Choose a single input window smaller than 2 MB.');
      const item=JSON.parse(await f.text());engine.forecast(item,{arm:el('arm').value,condition:el('condition').value,hideBody:el('hideBody').checked});
      if(item.earliest!==undefined && (!Array.isArray(item.earliest)||!item.earliest.length||item.earliest.some(v=>!Number.isInteger(v)||v<0||v>49)||new Set(item.earliest).size!==item.earliest.length||item.earliest.includes(49)&&item.earliest.length!==1))throw Error('Invalid recorded outcome slots.');
      imported=item;if(!el('example').querySelector('option[value="imported"]'))el('example').add(new Option('Imported window','imported'));
      el('example').value='imported';el('status').textContent='Loaded '+f.name+'.';render();
    }catch(error){el('status').textContent='Could not read this window. '+error.message;}
    finally{event.target.value='';}
  });
  el('saveInput').addEventListener('click',()=>{const {key,label,...input}=chosen();save(input,'area2-input.json');});
  el('saveForecast').addEventListener('click',()=>save(last,'area2-forecast.json'));
  render();
})();
