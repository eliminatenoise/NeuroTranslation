import {anatomyView} from './anatomy.mjs';
import {forecast,weightsFromFile} from './forecast.mjs';
import {closure,eventName,fetchJson} from './recording.mjs';

const $=id=>document.getElementById(id);
const pct=x=>Math.round(x*100)+'%';
const sec=x=>(x/1000).toFixed(2)+' s';
const fixedMethods=['readout','recurrent','blend','linear','carry'];
const fullNames=['Front shoulder','Biceps','Triceps','Wrist extensor, thumb side','Wrist extensor, little-finger side','Finger extensor','Wrist flexor, thumb side','Superficial finger flexor','Wrist flexor, little-finger side','Short thumb abductor','First dorsal interosseous','Little-finger abductor','Long thumb flexor'];
async function bytes(name){
  const r=await fetch(new URL(name,import.meta.url));if(!r.ok)throw Error('Unable to read '+name);return r.arrayBuffer();
}
function graph(canvas,values,actual,marks,index,colour,unit) {
  const width=Math.max(120,Math.round(canvas.clientWidth)),height=94;
  const dpr=Math.min(2,window.devicePixelRatio||1);
  canvas.width=width*dpr;canvas.height=height*dpr;
  const c=canvas.getContext('2d');c.scale(dpr,dpr);
  const pad=28,top=9,bottom=height-20;
  const extent=Math.max(1,...values.map(Math.abs)),low=unit==='SD'?-extent:0,high=extent;
  const x=ms=>pad+(width-pad-6)*(ms-actual[0])/(actual.at(-1)-actual[0]);
  const y=v=>bottom-(bottom-top)*(v-low)/(high-low);
  c.font='10px system-ui';c.fillStyle='#526562';c.textAlign='right';
  c.fillText(high.toFixed(high<3?1:0),pad-5,top+5);c.fillText(low.toFixed(low<0&&high<3?1:0),pad-5,bottom+1);
  c.strokeStyle='#b4c4bf';c.beginPath();c.moveTo(pad,y(0));c.lineTo(width-6,y(0));c.stroke();
  for(const [ms,label] of marks){
    c.strokeStyle='#c2cfca';c.setLineDash([2,3]);c.beginPath();c.moveTo(x(ms),top);c.lineTo(x(ms),bottom);c.stroke();
    c.textAlign='center';c.fillText(label,x(ms),height-3);
  }
  c.setLineDash([]);c.strokeStyle=colour;c.lineWidth=1.6;c.beginPath();
  values.forEach((v,i)=>{if(i)c.lineTo(x(actual[i]),y(v));else c.moveTo(x(actual[i]),y(v));});c.stroke();
  c.fillStyle=colour;c.beginPath();c.arc(x(actual[index]),y(values[index]),3.4,0,2*Math.PI);c.fill();
  c.strokeStyle='#283b38';c.lineWidth=1;c.beginPath();c.moveTo(x(actual[index]),top);c.lineTo(x(actual[index]),bottom);c.stroke();
}

async function start(){
  const [data,geometry,geometryBytes,poseBytes,modelBytes,inputBytes,atlas,atlasBytes,fixed]=await Promise.all([
    fetchJson('examples.json'),fetchJson('anatomy.json'),bytes('anatomy.bin'),bytes('grip-poses.bin'),bytes('grip.safetensors'),bytes('inputs.bin'),
    fetchJson('muscle-atlas.json'),bytes('muscle-atlas.bin'),fetchJson('muscle-forecasts.json')]);
  const w=weightsFromFile(modelBytes),features=new Float32Array(inputBytes),matrices=new Float32Array(poseBytes);
  const [cases,rows,width]=data.shape;
  if(cases!==data.trials.length||features.length!==cases*rows*width)throw Error('Incomplete source recording.');
  const views=['head','hand'].map(id=>anatomyView($(id),id,geometry,geometryBytes,matrices,data.xyz));
  const arm=anatomyView($('arm-map'),'muscle',{
    scale_per_mm:10,parts:atlas.parts.map(o=>({...o,view:'muscle',byteOffset:o.offset}))
  },atlasBytes,null,[]);
  if(!arm.available||views.some(v=>!v.available))$('graphics').hidden=false;
  if(atlas.channels.some((c,i)=>c.source_index!==i||c.id!==data.muscle_names[i]))throw Error('Anatomy and electrode names differ.');
  if(fixed.issue_ms!==1200||fixed.window_end_ms!==1400||fixed.source_channels.join()!==data.muscle_names.join()||
     fixed.cases.length!==cases||fixed.cases.some((r,i)=>r.code!==data.trials[i].code||r.trial!==data.trials[i].trial||r.source_file!==data.trials[i].source_file))throw Error('The research forecasts do not match these recordings.');
  let frame=7,trial=0,playing=false,epoch=0,last=0,active=false;
  const modelCache=new Map(), timeline=$('time');
  function options(select,labels){labels.forEach((label,i)=>select.add(new Option(label,String(i))));}
  options($('trial'),data.trials.map(r=>r.name+' · '+r.hand+' hand'));
  options($('scalp'),data.scalp_names);
  options($('muscle'),data.muscle_names.map((n,i)=>n+' · '+fullNames[i]));
  $('muscle').value=String(data.muscle_names.indexOf('FCR'));
  timeline.max=data.times.length-1;
  function update(){
    const row=data.trials[trial],ms=data.times[frame],site=+$('scalp').value,channel=+$('muscle').value;
    const side=$('side').value==='recorded'?row.hand:$('side').value;
    const phase=eventName(ms,row);
    const state={amount:closure(ms,row.contact),side,frame,site};
    for(const view of views)view.draw(row,state);
    timeline.value=String(frame);timeline.setAttribute('aria-valuetext',sec(ms)+' after cue');
    $('clock').textContent=sec(ms);$('phase').textContent=phase;
    $('record').textContent='Source '+row.source_file+', trial '+row.trial+'. Contact '+row.contact+' ms · Top '+row.lift+' ms.';
    $('hand-title').textContent=side[0].toUpperCase()+side.slice(1)+' hand illustration';
    $('scalp-val').textContent=row.scalp[frame][site].toFixed(2)+' SD';$('emg-val').textContent=row.emg[frame][channel].toFixed(2)+' × baseline';
    const marks=[[0,'Cue'],[row.contact,'Touch'],[row.lift,'Top']];
    graph($('scalp-trace'),row.scalp.map(r=>r[site]),data.times,marks,frame,'#176d8c','SD');
    graph($('emg-trace'),row.emg.map(r=>r[channel]),data.times,marks,frame,'#91611c','RMS');
    const mode=$('signals').value,issue=Math.min(24,Math.floor(ms/100));
    const enabled=ms>=0&&ms<=2400;
    $('prediction').hidden=!enabled;$('unavailable').hidden=enabled;
    let prediction=null;
    if(enabled){
      const key=[trial,issue,mode].join('/');
      if(!modelCache.has(key))modelCache.set(key,forecast(w,features.subarray(trial*rows*width,(trial+1)*rows*width),issue,mode,data.widths));
      const out=modelCache.get(key),issued=100*issue,group=+$('cue').value;
      prediction=out.muscle[channel];
      $('horizon').textContent=sec(issued)+' → '+sec(issued+200);
      $('chance-touch').textContent=issued>=row.contact?'Already touched':pct(out.events[group][0]);
      $('chance-lift').textContent=issued>=row.lift?'Already at top':pct(out.events[group][1]);
      for(const [i,n] of ['pg','ug','wh'].entries())$(n).textContent=pct(out.task[i]);
      $('muscle-pred').textContent=out.muscle[channel].toFixed(2);
      $('muscle-actual').textContent=$('reveal').checked?row.futureEmg[issue][channel].toFixed(2):'Hidden';
    }
    const anatomy=atlas.channels[channel], source=$('atlas-source').value;
    const issued=100*issue, future=source!=='now',fixedMethod=fixedMethods.includes(source);
    const fromLog=v=>Math.expm1(Math.max(0,v));
    const frozen=fixed.cases[trial].log_relative_rms;
    const amplitude=fixedMethod?(ms===fixed.issue_ms?fromLog(frozen[source][channel]):null):!future?row.emg[frame][channel]:!enabled?null:
      fromLog(source==='forecast'?prediction:row.futureEmg[issue][channel]);
    const clock=fixedMethod?(ms===fixed.issue_ms?'Forecast issued at 1.20 s for 1.40 s':'Set the clock to 1.20 s to see this forecast'):
      !future?'Recorded at '+sec(ms):!enabled?'Forecasts are available from the go cue through 2.40 s':
      (source==='forecast'?'Compact model forecast issued at '+sec(issued)+' for ':'Recorded signal for the forecast ending at ')+sec(issued+200);
    arm.draw(row,{side,channel:anatomy.id,amplitude});
    $('arm-map').dataset.source=source;
    $('emg-name').textContent=anatomy.name+' · '+anatomy.id;
    $('atlas-side').textContent=side==='right'?'Right · reflected atlas':'Left atlas';
    $('atlas-value').textContent=amplitude===null?'Outside forecast times':amplitude.toFixed(2)+' × resting signal';
    $('atlas-detail').textContent=anatomy.ids.length?anatomy.name+'. '+anatomy.caution:
      'First dorsal interosseous. The atlas groups this hand muscle with its neighbours, so the reading is shown as a number.';
    $('atlas-clock').textContent=clock+'. Source recording from the '+row.hand+' hand.';
    for(const method of ['compact',...fixedMethods])$('fixed-'+method).textContent=fromLog(frozen[method][channel]).toFixed(2)+' ×';
    $('fixed-actual').textContent=$('reveal').checked?fromLog(row.futureEmg[12][channel]).toFixed(2)+' × resting signal':'';
    $('fixed-reveal').textContent=$('reveal').checked?'Hide recording at 1.40 s':'Show recording at 1.40 s';
    $('play').textContent=playing?'Pause':'Play';
  }
  function stop(){playing=false;epoch++;}
  function change(){
    stop();trial=+$('trial').value;frame=7;
    if(fixedMethods.includes($('atlas-source').value))frame=data.times.indexOf(fixed.issue_ms);
    $('scalp').value=data.scalp_names.indexOf(data.trials[trial].hand==='left'?'C4':'C3');
    $('reveal').checked=false;if($('atlas-source').value==='later')$('atlas-source').value='now';update();
  }
  function step(now,token){
    if(!playing||token!==epoch)return;
    const f=Math.min(data.times.length-1,Math.floor((now-last)/50));
    if(f!==frame){frame=f;update();}
    if(f===data.times.length-1){stop();update();return;}
    requestAnimationFrame(t=>step(t,token));
  }
  $('play').onclick=()=>{
    if(playing){stop();update();return;}
    if(frame===data.times.length-1)frame=0;
    playing=true;const token=++epoch;last=performance.now()-frame*50;update();requestAnimationFrame(t=>step(t,token));
  };
  timeline.oninput=()=>{stop();frame=+timeline.value;update();};
  $('trial').onchange=change;
  for(const name of ['scalp','muscle','signals','cue','side'])$(name).onchange=update;
  $('atlas-source').onchange=()=>{
    const selected=$('atlas-source').value;
    if(selected==='later')$('reveal').checked=true;
    if(fixedMethods.includes(selected)){stop();frame=data.times.indexOf(fixed.issue_ms);}
    update();
  };
  $('reveal').onchange=()=>{if(!$('reveal').checked&&$('atlas-source').value==='later')$('atlas-source').value='forecast';update();};
  $('fixed-reveal').onclick=()=>{stop();frame=data.times.indexOf(fixed.issue_ms);$('reveal').checked=!$('reveal').checked;
    $('atlas-source').value=$('reveal').checked?'later':'forecast';update();};
  for(const [id,get] of [['to-cue',()=>0],['to-touch',r=>r.contact],['to-top',r=>r.lift]]){
    $(id).onclick=()=>{stop();frame=data.times.findIndex(v=>v>=get(data.trials[trial]));update();};
  }
  let parentOrigin=location.origin;
  if(window.parent!==window){
    window.addEventListener('message',e=>{
      if(e.origin!==parentOrigin||e.source!==window.parent)return;
      if(e.data==='ns-grip-game'){active=true;$('use-game').hidden=false;}
      if(e.data?.type==='ns-grip-error')$('status').textContent=String(e.data.message);
    });
    window.parent.postMessage('ns-grip-player-ready',parentOrigin);
  }
  $('use-game').onclick=()=>{
    if(active)window.parent.postMessage({type:'ns-grip-replay',kind:'recorded-grip',code:data.trials[trial].code,
      side:$('side').value,channel:data.muscle_names[+$('muscle').value]},parentOrigin);
  };
  for(const c of document.querySelectorAll('[data-ready]'))c.disabled=false;
  $('status').textContent='';
  change();document.documentElement.dataset.ready='true';
  new ResizeObserver(()=>update()).observe($('charts'));
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing){stop();update();}});
}
start().catch(e=>{$('status').textContent='The recording could not be opened. '+e.message;});
