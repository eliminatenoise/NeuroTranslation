import {edges,recordingFormat,sources} from './inference.mjs';
const el=id=>document.getElementById(id);
const worker=new Worker(new URL('worker.mjs',import.meta.url),{type:'module'});
const names=['Macaque A · grasp','Macaque B · grasp','Human · lifting an object','Zebra finch · song electrodes','Zebra finch · other bird'];
const muscles=['APL','BCPs','DLTa','DLTp','ECRB','ECU','EDC','FCR','FCU','FDI','FDPr','FDPu','Hypoth','PECmaj','TCPlat','Thenar','Brachioradialis','Flexor digitorum'];
const population=['Mean count','Count standard deviation','Fraction active','Fraction with at least two events','10th percentile','25th percentile','Median','75th percentile','90th percentile','95th percentile','Root mean square','Largest count'];
const human=[2,16,17,6,9];
const data=new Map();let source='HVC',frame=0,revealed=false,forecast=null,pending=0,local=null,uploadId=0,submission=null,requestEpoch=0;
const mode=()=>el('inputs').value, family=()=>el('method').value, item=()=>el('record').value==='user'?local:data.get(source);
const row=()=>item()?.windows[frame], domain=()=>sources.indexOf(source), group=()=>el('group').value, channel=()=>Number(el('channel').value);
const recording=()=>el('record').value!=='user';
const labels=['Macaque A, reach and grasp','Macaque B, reach and grasp','Human lifting an object','Song from FALCON B1','Song from a separate recording study'];
function options(element,values){element.replaceChildren(...values.map(([key,text])=>new Option(text,String(key))));}
const channelIds=(d,g)=>{
  if(g==='wrist')return [[19,'X'],[20,'Y'],[21,'Z']];
  if(g==='grip')return [[18,'Grip compression']];
  if(g==='muscle')return (d===2?human:Array.from({length:16},(_,i)=>i)).map(i=>[i,muscles[i]]);
  if(g==='song')return edges.slice(0,-1).map((n,i)=>[i,n+'–'+edges[i+1]+' Hz']);
  if(g==='population')return population.map((n,i)=>[i+8,n]);
  const first=d<2?22:8,n=d<2?64:85;return Array.from({length:n},(_,i)=>[first+i,'Recording channel '+(i+1)]);
};
function groups(d){return d<2?[['muscle','Muscle signal'],['events','Electrode events']]:d===2?[['wrist','Wrist displacement'],['grip','Grip force'],['muscle','Muscle signal']]:[['song','Sound energy'],d===3?['events','Electrode events']:['population','Local cluster activity']];}
function units(){const g=group();if(g==='wrist')return 'mm';if(g==='grip')return 'N';if(g==='song')return 'log-power units';if(g==='population'&&[10,11].includes(channel()))return 'fraction';if(g==='muscle')return 'source units';return 'events';}
function value(a,idx){const v=a?.[idx];return Number.isFinite(v)?(group()==='grip'?-v:v):null;}
const pretty=x=>x===null||!Number.isFinite(x)?'—':String(Number(x.toPrecision(4)));
function history(){
  const r=row(),id=channel(),g=group(),d=domain(),m=mode();
  if(!r)return [];
  if(g==='wrist')return [];
  if(g==='muscle'||g==='grip'){if(m==='neural')return [];return (r.body||[]).map(x=>value(x,id));}
  if(g==='song'){if(m==='neural')return [];return (r.band_energy||r.heardBands||[]).map(x=>value(x,id));}
  if(m==='body')return [];
  if(g==='population')return (r.population_summary||r.localPopulation||[]).map(x=>value(x,id-8));
  if(d<2)return (r.neural||[]).map(x=>Number.isFinite(x[id-22])?x[id-22]*.04:null);
  return (r.event_counts||[]).map(x=>value(x,id-8));
}
function line(ctx,pts,color,width=2){
  if(!pts.length)return;ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();let pen=false;
  for(const p of pts){if(!p||!p.every(Number.isFinite)){pen=false;continue;}if(pen)ctx.lineTo(...p);else ctx.moveTo(...p);pen=true;}ctx.stroke();
}
function point(c,x,y,color,r=4,outline=false){c.beginPath();c.arc(x,y,r,0,2*Math.PI);if(outline){c.strokeStyle=color;c.lineWidth=2;c.stroke();}else{c.fillStyle=color;c.fill();}}
function chart(){
  const canvas=el('trace'),rect=canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2),w=Math.max(1,rect.width),h=Math.max(1,rect.height);
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);const c=canvas.getContext('2d');c.scale(dpr,dpr);c.fillStyle='#18322d';c.fillRect(0,0,w,h);c.font='12px system-ui';c.fillStyle='#c8dfd4';
  const r=row();if(!r)return;
  const pred=forecast,truth=revealed?r.measured:null,left=48,right=w-18,top=24,bottom=h-37;
  if(group()==='wrist'){
    const found=mode()!=='neural'&&r.body?.every(v=>v.slice(19,22).length===3&&v.slice(19,22).every(Number.isFinite));
    const past=[[0,0,0]];
    if(found)for(let i=7;i>=0;i--)past.unshift(past[0].map((v,j)=>v-r.body[i][19+j]));
    const pv=pred?.slice(19,22),tv=truth?.slice(19,22),angle=Number(el('angle').value)*Math.PI/180;
    const select=a=>a?.length===3&&a.every(Number.isFinite);
    const scale=Math.max(3,...[...past,pv,tv].filter(select).map(p=>Math.hypot(...p)));
    const gain=Math.min(w*.38,h*.40)/scale,ox=w*.5,oy=h*.50;
    function project(p){const x=Math.cos(angle)*p[0]-Math.sin(angle)*p[2],z=Math.sin(angle)*p[0]+Math.cos(angle)*p[2];return [ox+gain*x,oy+gain*(.34*z-.94*p[1])];}
    for(const [i,letter] of ['X','Y','Z'].entries()){const axis=[0,0,0];axis[i]=.65*scale;const dst=project(axis);line(c,[[ox,oy],dst],'#59776d',1);c.fillStyle='#c8dfd4';c.fillText(letter,dst[0]+2,dst[1]-3);}
    if(found)line(c,past.map(project),'#75d2c0',3);
    if(select(pv)){const p=project(pv);line(c,[[ox,oy],p],'#ffc480',3);point(c,...p,'#ffc480',4);}
    if(select(tv)){const p=project(tv);line(c,[[ox,oy],p],'#b9b5fb',2);point(c,...p,'#b9b5fb',6,true);}
    point(c,ox,oy,'#fff',3);c.fillStyle='#c8dfd4';c.fillText('Axes in mm · origin at the forecast time',12,h-12);
    return;
  }
  const earlier=history(),j=channel(),a=value(pred,j),b=value(truth,j);
  const obs=[...earlier,a,b].filter(Number.isFinite);if(!obs.length){c.fillText('No visible measurement for this input.',left,h*.5);return;}
  let low=Math.min(...obs),high=Math.max(...obs);const margin=Math.max(1e-6,(high-low)*.14,Math.abs(high)*.035);low-=margin;high+=margin;
  const future=right,at=left+(right-left)*.76,y=v=>bottom-(bottom-top)*(v-low)/(high-low);
  for(const v of [low,(high+low)/2,high]){line(c,[[left,y(v)],[right,y(v)]],'#3b574e',1);c.fillStyle='#d4e4d9';c.fillText(pretty(v),4,y(v)+4);}
  line(c,[[at,top],[at,bottom+4]],'#7e988c',1);
  const points=earlier.map((v,i)=>Number.isFinite(v)?[left+(at-left)*i/7,y(v)]:null);line(c,points,'#75d2c0',3);
  for(const p of points)if(p)point(c,...p,'#75d2c0',2);
  if(a!==null){if(points.at(-1))line(c,[points.at(-1),[future,y(a)]],'#ffc480',2);point(c,future,y(a),'#ffc480',4);}
  if(b!==null)point(c,future,y(b),'#b9b5fb',6,true);
  c.fillStyle='#c8dfd4';c.fillText('−280 ms',left,bottom+22);c.fillText('Issue',at-11,bottom+22);c.textAlign='right';c.fillText(group()==='muscle'||group()==='grip'?'+100 ms':'+40 ms',right,bottom+22);
}
function display(){
  const r=row();if(!r)return;
  const j=channel(),p=value(forecast,j),truth=revealed?value(r.measured,j):null,u=units();
  el('forecast').textContent=p===null?'—':pretty(p)+' '+u;el('measured').textContent=revealed?(truth===null?'Unscored':pretty(truth)+' '+u):'Hidden';
  el('error').textContent=truth===null||p===null?'—':pretty(Math.abs(p-truth))+' '+u;
  el('previous').disabled=frame===0;el('next').disabled=frame===item().windows.length-1;
  el('reveal').disabled=!recording();el('reveal').setAttribute('aria-pressed',String(revealed));el('reveal').textContent=revealed?'Hide measurement':'Reveal measurement';
  el('later-key').hidden=!revealed;el('angle-wrap').hidden=group()!=='wrist';
  el('caption').textContent=group()==='wrist'?'The teal path joins earlier measured wrist displacements when body input is available. The forecast starts at the current wrist position and extends 100 ms.':
    group()==='song'?'Eight earlier sound bands can be supplied as input. The forecast covers sound energy from 20 to 40 ms after this time.':
    group()==='muscle'?'Each earlier point is a measured muscle signal. The model forecasts the muscle reading 100 ms later.':
    group()==='grip'?'Grip compression is in newtons. A positive value means the hand pressed the object. The forecast is 100 ms ahead.':
    group()==='population'?'Each point summarizes a 40 ms interval across this recording’s local clusters. Cluster identities can differ between birds.':
    'The selected channel counts electrical events in a 40 ms interval. Channel order follows the recording file.';
  el('time').textContent='Window '+(frame+1)+' of '+item().windows.length+' · time '+r.time_s.toFixed(3)+' s · trial '+r.trial;
  chart();
}
function request(){
  if(!row())return;
  const id=++requestEpoch;pending=id;forecast=null;el('status').setAttribute('aria-busy','true');el('status').textContent='Calculating the forecast…';display();
  if(!recording()&&source==='HVC'&&mode()!=='body'&&!local.rosterChecked){
    try{recordingFormat(local,mode());local.rosterChecked=true;}
    catch(err){el('status').setAttribute('aria-busy','false');el('status').textContent=err.message;return;}
  }
  const m=family();
  if(m==='native'||m==='selected'){
    const saved=row().saved?.[mode()]?.[m];if(!saved){el('status').textContent='This input has no saved Research Edition forecast.';el('status').setAttribute('aria-busy','false');return;}
    forecast=saved;el('status').setAttribute('aria-busy','false');el('status').textContent=m==='native'?'Saved five-pass Research Edition forecast for this recording.':'Saved forecast using the method chosen for each outcome on the tuning recordings.';display();return;
  }
  worker.postMessage({id,source,row:row(),mode:mode(),method:m});
}
function channels(){options(el('channel'),channelIds(domain(),group()));display();}
function select(){
  const user=el('record').value==='user';source=user?local.source:el('record').value;
  frame=0;revealed=false;forecast=null;el('frame').value=0;el('frame').max=item().windows.length-1;
  for(const o of el('method').options)if(['selected','native'].includes(o.value))o.disabled=user;
  if(user&&['native','selected'].includes(family()))el('method').value='shared';
  if(user)el('inputs').value=local.mode;
  const d=domain();
  const supplied=d<2?['Electrodes and muscles','Electrodes only','Muscles only']:d===2?['Scalp and body signals','Scalp electrodes only','Muscle, grip and wrist only']:['Electrodes and microphone','Electrodes only','Microphone only'];
  [...el('inputs').options].forEach((o,i)=>{o.textContent=supplied[i];});
  options(el('group'),groups(d));channels();el('example').href='examples/'+source+'.json';
  el('context').textContent=user?'Your file · '+labels[d]:labels[d]+' · '+item().record+(d===4?' · entire bird excluded from training and tuning.':d===3?' · later date from a previously measured bird.':' · evaluation recording used in the earlier grasp study.');
  request();
}
function step(i){if(!item())return;frame=Math.max(0,Math.min(i,item().windows.length-1));el('frame').value=frame;revealed=false;request();}
worker.onmessage=({data:r})=>{
  if(typeof r.id==='string'){
    if(r.id!==submission?.id)return;
    const candidate=submission;submission=null;
    if(r.error){el('file-status').textContent=r.error;return;}
    local={...candidate.record,windows:candidate.record.windows.map((w,i)=>({...w,...r.previews[i]})),mode:candidate.mode,rosterChecked:candidate.mode!=='body'};
    if(![...el('record').options].some(o=>o.value==='user'))el('record').append(new Option('Your recording','user'));
    el('record').value='user';el('file-status').textContent='Loaded '+candidate.name+' on this device.';select();return;
  }
  if(r.id!==pending)return;
  forecast=r.error?null:r.value;el('status').setAttribute('aria-busy','false');el('status').textContent=r.error||'Calculated on this device.';display();
};
worker.onerror=()=>{el('status').setAttribute('aria-busy','false');el('status').textContent='The local forecast worker could not start.';};
el('record').onchange=select;el('group').onchange=channels;el('channel').onchange=el('angle').oninput=display;
el('inputs').onchange=el('method').onchange=()=>{revealed=false;request();};
el('frame').oninput=()=>step(Number(el('frame').value));el('previous').onclick=()=>step(frame-1);el('next').onclick=()=>step(frame+1);
el('reveal').onclick=()=>{if(recording()){revealed=!revealed;display();}};
el('upload').onchange=async()=>{
  const file=el('upload').files?.[0];if(!file)return;
  const id='upload-'+(++uploadId);submission={id};el('file-status').textContent='Reading '+file.name+'…';
  try{const r=recordingFormat(JSON.parse(await file.text()));if(submission?.id!==id)return;
    submission={id,record:r,mode:mode(),name:file.name};
    worker.postMessage({id,validate:true,recording:r,mode:mode()});
  }catch(e){if(submission?.id===id){submission=null;el('file-status').textContent=e.message;}}
  finally{el('upload').value='';}
};
new ResizeObserver(chart).observe(el('trace'));window.addEventListener('pagehide',()=>worker.terminate());
try{
  const response=await fetch(new URL('recordings.json',import.meta.url));if(!response.ok)throw Error('The recorded examples could not load.');
  const file=await response.json();for(const r of file.recordings)data.set(r.source,r);
  options(el('record'),sources.map((s,i)=>[s,names[i]]));el('record').disabled=false;el('record').value='HVC';select();
}catch(e){el('status').textContent=e.message;el('status').setAttribute('aria-busy','false');}
