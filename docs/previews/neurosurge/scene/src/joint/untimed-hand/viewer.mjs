import {JOINTS,LEADS,PIP,loadEngine} from './engine.mjs';
import {anatomyView,bones,poseMatrices,rigFile} from './shared.mjs';
import {difference,historyRun,mappedHand,openRecording,resource,validSelection} from './recording.mjs';
const by=id=>document.getElementById(id);
const formatted=v=>Number.isFinite(v)?(v>0?'+':'')+v.toFixed(1)+'°':'Unavailable';
const levels=v=>Number.isFinite(v)?v.toFixed(2):'Unavailable';
const runs=new Map();
let engine,hand,issue,record,drawId=0,revealed=false,forceShown=false,inGame=false;
function selection(){return {id:by('recording').value,bin:Number(by('issue').value),mode:by('mode').value,method:by('method').value,horizon:Number(by('lead').value)};}
function selectedRun(r,m){
  const key=r.row.id+'_'+m;
  if(!runs.has(key))runs.set(key,historyRun(engine,r,m));
  return runs.get(key);
}
function putRows(id,rows){
  by(id).replaceChildren(...rows.map((values)=>{
    const row=document.createElement('tr');
    values.forEach((v,i)=>{
      const cell=document.createElement(i?'td':'th');
      if(!i)cell.scope='row';cell.textContent=v;row.append(cell);
    });
    return row;
  }));
}
function draw(){
  if(!issue||!record)return;
  const sel=selection(),h=sel.horizon;
  const predicted=difference(issue,sel.method,h),start=issue.current.slice(0,12);
  const later=revealed?record.level(sel.bin+LEADS[h]):null;
  by('time').textContent=((sel.bin+1)*.05).toFixed(2)+' s';
  by('time').value=by('time').textContent;
  const earlier=issue.count[h],w=issue.weights[h];
  by('feedback').textContent=earlier+' earlier '+(earlier===1?'outcome was':'outcomes were')+' available at this time. '+
    (sel.method==='adaptive'?'This blend uses '+w.map((v,i)=>[v,['hold','recent motion','linear model','attention model'][i]]).filter(([v])=>v>0).map(([v,s])=>Math.round(100*v)+'% '+s).join(', ')+'.':'The selected method keeps its rule fixed.');
  by('measured-label').textContent=later?'Later glove measurement':'Glove at the selected time';
  if(hand){
    const poses=[start.map((v,j)=>v+predicted[j]),later||start];
    hand.views.forEach(({view,matrices},k)=>{
      poseMatrices(hand.rig,hand.parts,mappedHand(poses[k]).rightHand,matrices);
      view.draw({code:'WH'},{amount:0,side:'right'});
    });
  }
  putRows('bends',PIP.map((j,i)=>{
    const delta=later?later[j]-start[j]:NaN;
    return [JOINTS[i],formatted(predicted[j]),later?formatted(delta):'Hidden',later?(Number.isFinite(delta)?Math.abs(delta-predicted[j]).toFixed(1)+'°':'Unavailable'):'Hidden'];
  }));
  by('reveal').hidden=revealed;by('hide').hidden=!revealed;by('play-measured').disabled=!revealed;by('game').hidden=!inGame;
}
async function update(send=false){
  const now=++drawId,sel=selection();revealed=false;issue=null;
  by('reveal').disabled=true;by('play-forecast').disabled=true;by('play-measured').disabled=true;
  by('status').textContent='Opening the glove recording…';
  try{
    const [e,r]=await Promise.all([loadEngine(),openRecording(sel.id)]);
    if(now!==drawId)return;
    engine=e;record=r;issue=selectedRun(record,sel.mode)(sel.bin);
    by('reveal').disabled=false;by('play-forecast').disabled=false;by('status').textContent='';
    draw();
    if(send&&inGame)parent.postMessage({type:'ns-continuous-selection',selection:sel},location.origin);
  }catch(error){if(now===drawId)by('status').textContent=error.message;}
}
const initial=new URLSearchParams(location.search);
const requested={id:initial.get('id'),bin:Number(initial.get('bin')),mode:initial.get('mode'),method:initial.get('method'),horizon:Number(initial.get('horizon'))};
if(validSelection(requested)){
  for(const [id,k] of [['recording','id'],['method','method'],['mode','mode'],['issue','bin'],['lead','horizon']])by(id).value=requested[k];
}
for(const name of ['recording','mode','method','lead'])by(name).onchange=()=>update(true);
by('issue').oninput=()=>update(true);
by('reveal').onclick=()=>{revealed=true;draw();};
by('hide').onclick=()=>{revealed=false;draw();};
for(const [id,play] of [['play-forecast','forecast'],['play-measured','measurement']]){
  by(id).onclick=()=>{if(inGame&&issue&&(play==='forecast'||revealed))parent.postMessage({type:'ns-continuous-play',selection:selection(),play},location.origin);};
}
addEventListener('message',ev=>{
  if(ev.source!==parent||ev.origin!==location.origin)return;
  if(ev.data==='ns-continuous-game'){inGame=true;draw();}
  if(ev.data?.type==='ns-continuous-error')by('status').textContent=ev.data.message;
});
if(parent!==window)parent.postMessage('ns-continuous-ready',location.origin);
let groups;
async function forceDisplay(reload=false){
  try{
    if(!groups){
      groups=(await resource('group-force.json')).groups;
      for(const g of groups)by('force-pattern').add(new Option('Task '+g.pattern,g.pattern));
      groups[0].offsets_ms.forEach((t,i)=>by('force-time').add(new Option((t/1000).toFixed(2)+' s',i)));
      by('force-time').value='4';
    }
    if(reload)forceShown=false;
    const g=groups.find(g=>String(g.pattern)===by('force-pattern').value),i=Number(by('force-time').value),m=by('force-method').value;
    by('force-detail').textContent=g.people+' participants and '+g.repetitions+' recorded repetitions. Each forecast used that person’s own earlier measurements. Each example uses the first scheduled forecast at or after the requested time, 0 to 200 ms later. The platform reading comes 300 ms after that actual forecast.';
    by('force-reveal').textContent=forceShown?'Hide measured force':'Reveal measured force';
    putRows('force-rows',Array.from({length:6},(_,j)=>['Sensor '+(j+1),levels(g.current[i][j]),levels(g[m][i][j]),forceShown?levels(g.measured_later[i][j]):'Hidden']));
  }catch(error){by('status').textContent=error.message;}
}
for(const id of ['force-pattern','force-time','force-method'])by(id).onchange=()=>forceDisplay(true);
by('force-reveal').onclick=()=>{forceShown=!forceShown;forceDisplay();};
by('task').onchange=()=>{
  const force=by('task').value==='force';by('motion').hidden=force;by('force').hidden=!force;
  if(force)forceDisplay(true);else draw();
};
await update();
try{
  const partsResponse=await fetch(new URL('anatomy.json',bones)),meshResponse=await fetch(new URL('anatomy.bin',bones)),rigResponse=await fetch(rigFile);
  if(!partsResponse.ok||!meshResponse.ok||!rigResponse.ok)throw Error('The reference hand could not be opened.');
  const [meta,mesh,rig]=await Promise.all([partsResponse.json(),meshResponse.arrayBuffer(),rigResponse.json()]);
  const parts=meta.parts.filter(p=>p.view==='hand'),scene={...meta,parts,codes:['WH'],steps:0};
  const views=['forecast-hand','measured-hand'].map(id=>{
    const matrices=new Float32Array(parts.length*16);
    return {view:anatomyView(by(id),'hand',scene,mesh,matrices,[]),matrices};
  });
  hand={parts,views,rig};draw();addEventListener('resize',draw);
}catch(e){by('status').textContent='The angle table is available. '+e.message;}
