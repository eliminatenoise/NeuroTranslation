import {anatomyView} from './anatomy.mjs';
import {forecast,weightsFromFile} from './forecast.mjs';
import {closure,eventName,fetchJson} from './recording.mjs';

const $=id=>document.getElementById(id);
const pct=x=>Math.round(x*100)+'%';
const sec=x=>(x/1000).toFixed(2)+' s';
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
  const [data,geometry,geometryBytes,poseBytes,modelBytes,inputBytes]=await Promise.all([
    fetchJson('examples.json'),fetchJson('anatomy.json'),bytes('anatomy.bin'),bytes('grip-poses.bin'),bytes('grip.safetensors'),bytes('inputs.bin')]);
  const w=weightsFromFile(modelBytes),features=new Float32Array(inputBytes),matrices=new Float32Array(poseBytes);
  const [cases,rows,width]=data.shape;
  if(cases!==data.trials.length||features.length!==cases*rows*width)throw Error('Incomplete source recording.');
  const views=['head','hand'].map(id=>anatomyView($(id),id,geometry,geometryBytes,matrices,data.xyz));
  if(views.some(v=>!v.available))$('graphics').hidden=false;
  let frame=7,trial=0,playing=false,epoch=0,last=0,active=false;
  const modelCache=new Map(), timeline=$('time');
  function options(select,labels){labels.forEach((label,i)=>select.add(new Option(label,String(i))));}
  options($('trial'),data.trials.map(r=>r.name+' · '+r.hand+' hand'));
  options($('scalp'),data.scalp_names);
  options($('muscle'),data.muscle_names.map((n,i)=>n+' · '+fullNames[i]));
  $('muscle').value=String(data.muscle_names.indexOf('FDI'));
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
    if(enabled){
      const key=[trial,issue,mode].join('/');
      if(!modelCache.has(key))modelCache.set(key,forecast(w,features.subarray(trial*rows*width,(trial+1)*rows*width),issue,mode,data.widths));
      const out=modelCache.get(key),issued=100*issue,group=+$('cue').value;
      $('horizon').textContent=sec(issued)+' → '+sec(issued+200);
      $('chance-touch').textContent=issued>=row.contact?'Already touched':pct(out.events[group][0]);
      $('chance-lift').textContent=issued>=row.lift?'Already at top':pct(out.events[group][1]);
      for(const [i,n] of ['pg','ug','wh'].entries())$(n).textContent=pct(out.task[i]);
      $('muscle-pred').textContent=out.muscle[channel].toFixed(2);
      $('muscle-actual').textContent=$('reveal').checked?row.futureEmg[issue][channel].toFixed(2):'Hidden';
    }
    $('play').textContent=playing?'Pause':'Play';
  }
  function stop(){playing=false;epoch++;}
  function change(){
    stop();trial=+$('trial').value;frame=7;
    $('scalp').value=data.scalp_names.indexOf(data.trials[trial].hand==='left'?'C4':'C3');
    $('reveal').checked=false;update();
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
  for(const name of ['scalp','muscle','signals','cue','reveal','side'])$(name).onchange=update;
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
    if(active)window.parent.postMessage({type:'ns-grip-replay',kind:'recorded-grip',code:data.trials[trial].code,side:$('side').value},parentOrigin);
  };
  for(const c of document.querySelectorAll('[data-ready]'))c.disabled=false;
  $('status').textContent='';
  change();document.documentElement.dataset.ready='true';
  new ResizeObserver(()=>update()).observe($('charts'));
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing){stop();update();}});
}
start().catch(e=>{$('status').textContent='The recording could not be opened. '+e.message;});
