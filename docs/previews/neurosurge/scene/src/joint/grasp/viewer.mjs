const el = id => document.getElementById(id);
const labels = {
  selected:'Chosen on tuning recordings', compact:'Compact attention model', adapted:'Adapted Research Edition',
  frozen:'Research Edition with fixed base', small:'Small earlier-trial model', linear:'Linear model',
  hold:'Keep the last reading', velocity:'Continue wrist velocity', clock:'Time since trial start', last_count:'Repeat the last event count'
};
const outcomeName = {wrist:'Wrist displacement',grip:'Grip force',muscle:'Muscle activity',counts:'Electrode event count'};
const unit = {wrist:'mm',grip:'N',muscle:'source units',counts:'events'};
const color = {grid:'#365049', text:'#b8ccc4', past:'#81e5be', pred:'#ffbc74', gold:'#80c3ff'};
let clips = [], clip, frame=0, channel=0, revealed=false;
const selectValue = (select, options, desired) => {
  select.replaceChildren(...options.map(([value,label]) => new Option(label,value)));
  select.value=options.some(o=>o[0]===desired)?desired:options[0][0];
};
const allFinite = x => Array.isArray(x) && x.every(Number.isFinite);
const fmt = x => Number.isFinite(x)?Number(x.toPrecision(4)).toString():'Unavailable';
function valueText(x,kind) {
  if (kind==='wrist') return allFinite(x)?x.map(fmt).join(', ')+' mm':'Unavailable';
  return Number.isFinite(x)?fmt(x)+' '+unit[kind]:'Unavailable';
}
function canvas(id) {
  const element=el(id), rect=element.getBoundingClientRect(), r=Math.min(window.devicePixelRatio||1,2);
  const w=Math.max(1,Math.round(rect.width)),h=Math.max(1,Math.round(rect.height));
  if(element.width!==Math.round(w*r)||element.height!==Math.round(h*r)){
    element.width=Math.round(w*r);element.height=Math.round(h*r);
  }
  const c=element.getContext('2d');c.setTransform(r,0,0,r,0,0);c.clearRect(0,0,w,h);
  c.font='11px system-ui, sans-serif';c.lineCap='round';c.lineJoin='round';
  return {c,w,h};
}
function line(c,points,ink,width=2) {
  c.beginPath(); let start=true;
  for(const p of points){if(!p){start=true;continue;} if(start)c.moveTo(...p);else c.lineTo(...p);start=false;}
  c.strokeStyle=ink;c.lineWidth=width;c.stroke();
}
function dot(c,p,ink,outline=false) {
  if(!p) return;
  c.beginPath();c.arc(p[0],p[1],outline?7:4,0,2*Math.PI);c.strokeStyle=ink;c.fillStyle=ink;c.lineWidth=2.5;
  if(outline)c.stroke();else c.fill();
}
function scalarPlot(id,history,prediction,later,lead) {
  const {c,w,h}=canvas(id),l=32,r=w-16,t=14,b=h-19;
  const values=[...history,prediction].filter(Number.isFinite);
  if(!values.length){c.fillStyle=color.text;c.fillText('No earlier reading',l,h/2);return;}
  let low=Math.min(...values),high=Math.max(...values),spread=high-low;
  if(spread<1e-8)spread=Math.max(.1,Math.abs(high)*.08);
  low-=spread*.15;high+=spread*.15;
  const xp=ms=>l+(r-l)*(ms+280)/(280+lead);
  const yp=v=>b-(b-t)*(Math.max(low,Math.min(high,v))-low)/(high-low);
  for(const k of [0,.5,1])line(c,[[l,t+(b-t)*k],[r,t+(b-t)*k]],color.grid,1);
  const point=(v,ms)=>Number.isFinite(v)?[xp(ms),yp(v)]:null;
  line(c,history.map((v,i)=>point(v,-280+40*i)),color.past,2.5);
  c.fillStyle=color.text;c.fillText(fmt(high),2,t+3);c.fillText('−280 ms',l,h-5);
  c.fillText('0',Math.min(r-12,xp(0)-3),h-5);
  if(lead){
    const origin=point(history.at(-1),0),p=point(prediction,lead),m=point(later,lead);
    line(c,[[xp(0),t],[xp(0),b]],color.grid,1);
    if(origin&&p)line(c,[origin,p],color.pred,2);dot(c,p,color.pred);dot(c,m,color.gold,true);
    c.fillStyle=color.text;c.fillText('+'+lead+' ms',r-35,h-5);
    if(Number.isFinite(later)&&(later<low||later>high))c.fillText('Later reading beyond scale',l+6,t+10);
  }
}
function wristPlot(history,prediction,later) {
  const {c,w,h}=canvas('forecast-plot'),angle=Number(el('angle').value)*Math.PI/180;
  const span=Number(el('span').value),s=(h*.40)/span;
  const project=([x,y,z])=>[w*.51+s*(x*Math.cos(angle)-y*Math.sin(angle)),
    h*.55-s*(z*.86+(x*Math.sin(angle)+y*Math.cos(angle))*.4)];
  const origin=project([0,0,0]);
  for(const [j,tip] of [[0,'X'],[1,'Y'],[2,'Z']]){
    const pos=[0,0,0],neg=[0,0,0];pos[j]=span;neg[j]=-span;
    line(c,[project(neg),project(pos)],color.grid,1);const p=project(pos);
    c.fillStyle=color.text;c.fillText(tip,p[0]+4,p[1]+2);
  }
  let old=[0,0,0];const trace=[origin];
  for(let i=history.length-1;i>=0;i--){if(!allFinite(history[i]))break;old=old.map((v,k)=>v-history[i][k]);trace.unshift(project(old));}
  line(c,trace,color.past,3);dot(c,origin,color.past);
  if(allFinite(prediction)){const p=project(prediction);line(c,[origin,p],color.pred,3);dot(c,p,color.pred);}
  if(allFinite(later)){const p=project(later);line(c,[origin,p],color.gold,1.5);dot(c,p,color.gold,true);}
  c.fillStyle=color.text;c.fillText('Origin = wrist at issue time',12,h-12);
}
function changeOptions() {
  const mode=el('mode').value,human=clip.source==='WAY';
  const kinds=human?['wrist','grip','muscle']:['muscle','counts'];
  selectValue(el('outcome'),kinds.map(k=>[k,outcomeName[k]]),el('outcome').value);
  const kind=el('outcome').value;
  const available=['selected','compact',...(mode==='body'?[]:['adapted','frozen','small']),'linear','clock'];
  if(mode!=='neural'&&(kind!=='counts'||mode==='combined'))available.push('hold');
  if(mode==='neural'&&kind==='counts')available.push('last_count');
  if(mode!=='neural'&&kind==='wrist')available.push('velocity');
  selectValue(el('method'),available.map(k=>[k,labels[k]]),el('method').value);
  const choices=kind==='muscle'?clip.muscles:kind==='counts'?clip.neural_names:[];
  el('var-wrap').hidden=!choices.length;
  if(choices.length){
    el('var-label').textContent=kind==='muscle'?'Muscle':'Electrode channel';
    selectValue(el('variable'),choices.map((v,i)=>[String(i),v]),el('variable').value);
  }
}
function setRecording() {
  clip=clips[Number(el('record').value)];frame=0;channel=0;revealed=false;
  el('frame').max=clip.frames.length-1;el('frame').value=0;
  el('neural-title').textContent=clip.source==='WAY'?'Recorded scalp signals':'Recorded cortical activity';
  el('neural-help').textContent=clip.source==='WAY'?'Select a scalp electrode. Colour shows its latest voltage relative to its preceding readings.':
    'Select an electrode. Colour shows its recent firing rate relative to its preceding readings. Cells follow channel order.';
  el('channels').replaceChildren(...clip.neural_names.map((name,i)=>{
    const b=document.createElement('button');b.type='button';b.textContent=clip.source==='WAY'?name:String(i+1);
    b.setAttribute('aria-label',name);b.addEventListener('click',()=>{channel=i;draw();});return b;
  }));
  el('study-limit').textContent=clip.source==='WAY'?'Each human recording includes scalp and muscle electrical signals, wrist motion and force on an instrumented object. Two signals changing together can have several causes.':
    'These macaque recordings contain cortical electrode events and processed muscle activity. Wrist position and object force were unavailable. Each electrode can pick up several neurons.';
  changeOptions();draw();
}
function draw() {
  if(!clip)return;
  const f=clip.frames[frame],mode=el('mode').value,kind=el('outcome').value,method=el('method').value;
  const slot=Number(el('variable').value||0),lead=kind==='counts'?40:100;
  el('horizon').textContent=lead+' ms ahead';el('view-title').textContent=outcomeName[kind];
  el('status').textContent=clip.title+' · '+clip.source+' · second recorded trial · frame '+(frame+1)+' of '+clip.frames.length;
  el('clock').textContent=f.seconds.toFixed(1)+' s';el('prev').disabled=frame===0;el('next').disabled=frame===clip.frames.length-1;
  el('reveal').setAttribute('aria-pressed',String(revealed));
  el('reveal').textContent=revealed?'Hide measurement':'Reveal measurement';el('reveal-key').hidden=!revealed;
  const data=f.forecasts[mode][method],get=v=>kind==='counts'||kind==='muscle'?v[kind][slot]:v[kind];
  const p=get(data),gold=get(f.measured),m=revealed?gold:null;
  el('orbit').hidden=kind!=='wrist';
  if(kind==='wrist')wristPlot(f.earlier_wrist,p,m);
  else {
    const history=kind==='grip'?f.earlier_grip:kind==='muscle'?f.earlier_muscle.map(v=>v[slot]):
      f.earlier_neural.map(v=>v[slot]===null?null:v[slot]*.04);
    scalarPlot('forecast-plot',history,p,m,lead);
  }
  const diff=kind==='wrist'?(allFinite(p)&&allFinite(m)?Math.hypot(...p.map((v,i)=>v-m[i])):null):
    (Number.isFinite(p)&&Number.isFinite(m)?Math.abs(p-m):null);
  el('pred').textContent=valueText(p,kind);el('gold').textContent=revealed?valueText(m,kind):'Hidden';
  el('error').textContent=revealed?(Number.isFinite(diff)?fmt(diff)+' '+unit[kind]:'Unavailable'):'—';
  const code=kind==='counts'?'electrodes':kind;
  const actualRule=clip.choices[mode][code],sep=actualRule.indexOf('_'),parts=actualRule.split('_');
  const readable={mean:'fitting-data mean',last_count:'last observed count',last_body:'last body reading',
    compact:'compact model',linear:'linear model',small:'small earlier-trial model',adapted:'adapted Research Edition',frozen:'Research Edition with fixed base'};
  const sources={body:'body signals',neural:'brain signals',combined:'brain and body signals'};
  const named=readable[actualRule]||((readable[parts[0]]||actualRule)+' using '+(sources[actualRule.slice(sep+1)]||'recorded history'));
  el('used').textContent=method==='selected'?'The tuning recordings selected the '+named+' for this measurement.':
    method==='hold'&&kind==='wrist'?'This reference forecasts zero wrist displacement.':
    method==='clock'?'This reference uses elapsed trial time from the recorded start or cue.':
    kind==='counts'?'A fractional forecast is an expected count. A measurement is a whole number of events.':'';
  const signal=f.earlier_neural.map(v=>v[channel]);
  el('trace-label').textContent=clip.neural_names[channel]+' · '+(clip.source==='WAY'?'scalp voltage in source units':'events per second')+' · latest '+fmt(signal.at(-1));
  scalarPlot('neural-plot',signal,null,null,0);
  [...el('channels').children].forEach((b,i)=>{
    const v=f.earlier_neural.map(r=>r[i]).filter(Number.isFinite),last=f.earlier_neural.at(-1)[i];
    const fraction=Number.isFinite(last)&&v.length?(last-Math.min(...v))/(Math.max(...v)-Math.min(...v)||1):0;
    b.style.background=Number.isFinite(last)?'hsl(160 36% '+(15+28*fraction)+'%)':'#2e3432';
    b.setAttribute('aria-pressed',String(channel===i));
  });
}
function step(index){frame=Math.min(clip.frames.length-1,Math.max(0,index));el('frame').value=frame;revealed=false;draw();}
el('record').addEventListener('change',setRecording);
for(const n of ['mode','outcome'])el(n).addEventListener('change',()=>{changeOptions();revealed=false;draw();});
for(const n of ['method','variable'])el(n).addEventListener('change',()=>{revealed=false;draw();});
el('frame').addEventListener('input',()=>step(Number(el('frame').value)));el('prev').onclick=()=>step(frame-1);el('next').onclick=()=>step(frame+1);
el('reveal').onclick=()=>{revealed=!revealed;draw();};el('angle').oninput=draw;el('span').onchange=draw;
new ResizeObserver(()=>draw()).observe(el('forecast-plot'));
window.addEventListener('keydown',event=>{
  if(event.key==='Escape' && window.parent!==window)window.parent.postMessage('ns-close-grasp-study',window.location.origin);
});
try {
  const response=await fetch('recordings.json');if(!response.ok)throw new Error('Recording file could not be read');
  clips=(await response.json()).clips;
  selectValue(el('record'),clips.map((c,i)=>[String(i),c.title+' · '+c.source]),'0');
  el('record').disabled=false;setRecording();
} catch(error) {
  el('status').textContent='The recording file could not be loaded. Open this folder using the included launcher or a local web server.';
  document.querySelectorAll('button,input,select').forEach(e=>e.disabled=true);
}
