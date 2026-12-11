import {DIGITS, INPUTS, LEADS, METHODS, bottleHeight, openEngine} from './engine.mjs';
import {catalogue, forecastAt, openCase, pose, validate} from './recording.mjs';
import {anatomyView, bones, poseMatrices, rigFile} from './shared.mjs';
import {markerView} from './markers.mjs';

const el = id => document.getElementById(id);
const markers = markerView(el('markers'));
const text = (v,places) => Number.isFinite(v) ? v.toFixed(places) : 'Missing';
const evidence = new URLSearchParams(location.search);
let requestedBin = evidence.get('bin');
let engine, recording, forecast, later = false, inGame = false, drawing, version = 0, configured = false;

function selected(){
  return {id:el('recording').value,mode:el('mode').value,method:el('method').value,
    bin:Number(el('issue').value),lead:Number(el('lead').value),context:el('context').checked};
}
function send(message){if(window.parent!==window) parent.postMessage(message,location.origin);}
function cell(tag,value){
  const node=document.createElement(tag);node.textContent=value;return node;
}
function render(){
  if(!forecast||!recording)return;
  const s=selected(),ahead=LEADS[s.lead],now=forecast.current,ref=later?recording.row(s.bin+ahead):null;
  const levels=forecast.levels;
  el('time').textContent=((s.bin+1)*.05).toFixed(2)+' s';
  el('reveal').textContent=later?'Hide later measurements':'Reveal later measurements';
  el('reveal').setAttribute('aria-pressed',String(later));
  el('marker-caption').textContent=later?'Recorded hand '+(ahead*50)+' ms later':'Recorded hand at the start of the forecast';
  markers(recording.meta,ref??now);
  drawing?.(levels,recording.meta.side);
  el('digits').replaceChildren(...DIGITS.map((digit,j)=>{
    const tr=document.createElement('tr'),th=cell('th',digit);th.scope='row';tr.append(th);
    for(const [k,precision] of [[j,1],[j+5,2]]){
      tr.append(cell('td',text(now.values[k],precision)),cell('td',text(levels[k],precision)),
        cell('td',ref?text(ref.values[k],precision):'Hidden'));
    }
    return tr;
  }));
  el('world').hidden=!recording.meta.bottle;
  const time=((s.bin+1)*.05).toFixed(2), leadMs=ahead*50;
  const claim='The selected input represents '+recording.meta.side+'-hand measurements through '+time+' s during the '+recording.meta.object+' grasp. ';
  const check=ref&&Number.isFinite(ref.values[6])?'The index-finger forecast was '+text(levels[6],2)+' N. Its sensor measured '+text(ref.values[6],2)+' N '+leadMs+' ms later.':
    ref?'The later index-finger load is missing at this time.':'Reveal the independent later sensor reading to check the index-finger force forecast.';
  el('flow-ground').textContent=claim+check;
  if(recording.meta.bottle){
    const height=bottleHeight(engine,forecast.past,forecast.heights,el('world-mode').value);
    const unit=v=>Number.isFinite(v)?v.toFixed(1)+' mm':'Missing';
    const pairs=[['Height at start',unit(now.height)],['Forecast height',unit(height.height[s.lead])],
      ['Forecast chance of a rise of 20 mm or more',(100*height.raisedProbability[s.lead]).toFixed(1)+'%'],
      ['Measured height later',ref?unit(ref.height):'Hidden']];
    el('world-readings').replaceChildren(...pairs.flatMap(([a,b])=>[cell('dt',a),cell('dd',b)]));
  }
  el('game').hidden=!inGame;
  el('game-label').textContent='Play on the virtual '+recording.meta.side+' hand';
  el('play-measured').disabled=!later;
  el('practice').disabled=!later||![1,2,3,4].every(i=>Number.isFinite(now.values[i])&&Number.isFinite(ref?.values[i]));
}
const opening=el('status').textContent, revealLabel=el('reveal').textContent;
const views=document.querySelector('.views');
function clearMeasurement(){
  recording=forecast=null;later=false;
  el('time').textContent=el('flow-ground').textContent=el('marker-caption').textContent='';
  el('digits').replaceChildren();el('world-readings').replaceChildren();
  views.hidden=el('world').hidden=el('game').hidden=true;
  el('reveal').textContent=revealLabel;el('reveal').setAttribute('aria-pressed','false');
  for(const key of ['issue','reveal','play-forecast','play-measured','practice'])el(key).disabled=true;
}
// Replay lead changes once the recording length is known, just as the range
// control would clamp an already visible start time after each change.
const pendingLeads=[];
function rememberLead(){
  const lead=LEADS[Number(el('lead').value)];
  if(pendingLeads.at(-1)!==lead)pendingLeads.push(lead);
}
function lastBin(bins,lead){return 9+5*Math.floor((bins-1-lead-9)/5);}
function startingBin(bins,id){
  const requested=Number(requestedBin);
  const sameCase=!evidence.has('id')||evidence.get('id')===id;
  let bin=null;
  for(const [i,lead] of pendingLeads.entries()){
    const max=lastBin(bins,lead);
    if(max<9){bin=null;continue;}
    if(bin!==null){bin=Math.min(bin,max);continue;}
    const valid=i===0&&!configured&&sameCase&&requestedBin!==null&&requested>=9&&requested<=max&&(requested-9)%5===0;
    bin=valid?requested:9+5*Math.floor((max-9)/15);
  }
  return bin;
}
const requests=new Map();
function requestCase(id){
  if(!requests.has(id))requests.set(id,openCase(id).finally(()=>requests.delete(id)));
  return requests.get(id);
}
async function update(newCase=false){
  const token=++version, id=el('recording').value;
  if(newCase||!recording)rememberLead();
  if(!engine)return;
  try{
    newCase ||= recording?.meta.id!==id;
    if(newCase){
      clearMeasurement();
      el('status').textContent=opening;
    }
    const rec=newCase?await requestCase(id):recording;
    if(token!==version)return;
    const max=lastBin(rec.meta.bins,LEADS[Number(el('lead').value)]);
    if(max<9)throw Error('This recording is too short for the selected forecast.');
    el('issue').max=String(max);
    if(newCase)el('issue').value=String(startingBin(rec.meta.bins,id));
    const s=selected();
    if(!validate(s,rec.meta))throw Error('Choose a time within the recorded movement.');
    later=false;
    forecast=forecastAt(engine,rec,s);recording=rec;
    views.hidden=el('issue').disabled=el('reveal').disabled=el('play-forecast').disabled=false;
    el('status').textContent='Volunteer '+rec.meta.person+' · '+rec.meta.side+' hand · repetition '+rec.meta.repetition+
        '. The forecast uses readings through '+((s.bin+1)*.05).toFixed(2)+' s.';
    render();send({type:'ns-grasp-load-selection',selection:s});
    pendingLeads.length=0;
    if(!configured){configured=true;send('ns-grasp-load-ready');}
  }catch(error){
    if(token!==version)return;
    clearMeasurement();
    el('status').textContent=error.message;
  }
}
async function anatomy(){
  const urls=[new URL('anatomy.json',bones),new URL('anatomy.bin',bones),rigFile];
  const res=await Promise.all(urls.map(u=>fetch(u)));if(res.some(r=>!r.ok))throw Error('Reference hand unavailable.');
  const [meta,mesh,rig]=await Promise.all([res[0].json(),res[1].arrayBuffer(),res[2].json()]);
  const parts=meta.parts.filter(p=>p.view==='hand'),matrices=new Float32Array(parts.length*16);
  const view=anatomyView(el('anatomy'),'hand',{...meta,parts,codes:['WH'],steps:0},mesh,matrices,[]);
  if(!view.available)throw Error('3D graphics are unavailable in this browser.');
  drawing=(levels,side)=>{
    const hand=pose(levels.slice(0,5),side);
    poseMatrices(rig,parts,hand[side+'Hand'],matrices);view.draw({code:'WH'},{amount:0,side});
  };
  render();
}
for(const [id,options] of [['mode',INPUTS],['method',METHODS]]){
  for(const [key,label] of Object.entries(options))el(id).add(new Option(label,key));
}
el('mode').value='paired';
for(const id of ['mode','method','lead','context','world-mode'])el(id).addEventListener('change',()=>update());
el('recording').addEventListener('change',()=>{requestedBin=null;pendingLeads.length=0;return update(true);});
el('issue').addEventListener('input',()=>update());
el('reveal').addEventListener('click',()=>{if(forecast){later=!later;render();}});
for(const [key,play] of [['play-forecast','forecast'],['play-measured','measured'],['practice','practice']]){
  el(key).addEventListener('click',()=>{
    if(inGame&&forecast&&(play==='forecast'||later))send({type:'ns-grasp-load-play',selection:selected(),play});
  });
}
addEventListener('message',event=>{
  if(event.source!==parent||event.origin!==location.origin)return;
  if(event.data==='ns-grasp-load-game'){inGame=true;render();}
  if(forecast&&event.data?.type==='ns-grasp-load-error')el('status').textContent=event.data.message;
});
try{
  for(const [id,key] of [['mode','mode'],['method','method'],['lead','lead']]){
    const value=evidence.get(key);
    if([...el(id).options].some(o=>o.value===value))el(id).value=value;
  }
  el('context').checked=evidence.get('context')==='true';
  rememberLead();
  const list=await catalogue();
  for(const r of list.examples)el('recording').add(new Option(r.object+' · '+r.side+' hand',r.id));
  if(list.examples.some(r=>r.id===evidence.get('id')))el('recording').value=evidence.get('id');
  engine=await openEngine();await update(true);
  await anatomy().catch(error=>{el('anatomy').parentElement.querySelector('figcaption').append(' '+error.message);});
}catch(error){el('status').textContent=error.message;}
