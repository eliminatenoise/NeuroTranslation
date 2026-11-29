import {anatomyView,bones} from '../fingers/shared.mjs';
import {poseMatrices} from '../fingers/hand.mjs';
import {readStudyFile, valuesFor, jointOffsets, mappedHand, wordForecast} from './recording.mjs';

const by = id => document.getElementById(id);
const fmt = number => (number > 0 ? '+' : '') + number.toFixed(1) + '°';
const get = async (url, type) => {
  const r = await fetch(url);
  if (!r.ok) throw Error('The reference hand could not be loaded.');
  return r[type]();
};
const study = await readStudyFile('samples.json');
let later, images, shown = false, inGame = false, revision = 0;
const inputs = ['sample', 'method', 'lead'];
for (const [i,row] of study.cases.entries()) by('sample').add(new Option(row.title+' · '+row.phase_label,i));
const query = new URLSearchParams(location.search);
const saved = study.cases.findIndex(row => row.id === query.get('case'));
if (saved >= 0) by('sample').value=String(saved);
const leadParam=query.get('lead'), methodParam=query.get('method');
if (['0','1','2'].includes(leadParam)) by('lead').value=leadParam;
if ([...by('method').options].some(o => o.value===methodParam)) by('method').value=methodParam;
function current() {return study.cases[Number(by('sample').value)];}
function state() {return {row:current(), horizon:Number(by('lead').value), method:by('method').value};}
function redraw() {
  const {row,horizon,method} = state(), previous=row.past.at(-1), delta=valuesFor(row,method)[horizon];
  const outcome = shown ? later?.[row.id] : null;
  const observed = outcome ? outcome.delta[horizon] : null;
  (images?.views || []).forEach(({view,matrices},i) => {
    const pos = i===0 ? delta : observed;
    const angles = previous.map((v,j) => v+(pos?.[j]??0));
    poseMatrices(images.rig,images.parts,mappedHand(angles).rightHand,matrices);
    view.draw({code:'WH'},{amount:0,side:'right'});
  });
  by('context').textContent='NinaPro participant 8 · original repetition '+row.original_repeat+' · '+row.phase_label+'.';
  by('observation-label').textContent=observed ? 'Later glove measurement' : 'Glove reading when the forecast was made';
  by('readings').replaceChildren(...jointOffsets.map((j,index) => {
    const tr=document.createElement('tr');
    [['Index','Middle','Ring','Little'][index],fmt(delta[j]),observed?fmt(observed[j]):'Hidden',
      observed?Math.abs(observed[j]-delta[j]).toFixed(1)+'°':'Hidden'].forEach((v,k) => {
      const cell=document.createElement(k?'td':'th'); if (!k) cell.scope='row'; cell.textContent=v; tr.append(cell);
    }); return tr;
  }));
  by('again').hidden=!shown;by('reveal').hidden=shown;by('play-recording').disabled=!shown;by('camera').disabled=!shown;
  by('calculate').hidden=method!=='words';by('game').hidden=!inGame;
}
function reset(){
  revision++;shown=false;by('neighbors').textContent='';by('status').textContent='';redraw();
}
for (const id of inputs) by(id).addEventListener('change',()=>{
  reset();
  const {row,horizon,method}=state();
  if(inGame)window.parent.postMessage({type:'ns-glove-selection',id:row.id,horizon,method},location.origin);
});
by('again').onclick=reset;
by('reveal').onclick=async () => {
  const attempt=++revision;
  try {
    later ??= await readStudyFile('measurements.json');
    if (attempt!==revision) return;
    shown=true;redraw();
    by('status').textContent='The later measurement is visible. Each error is the distance between the two angle changes.';
  } catch (e) {if (attempt===revision) by('status').textContent=e.message;}
};
by('calculate').onclick=async () => {
  const attempt=++revision, {row}=state();
  try {
    const rules=await readStudyFile('word-rules.json');
    if (attempt!==revision) return;
    const found=wordForecast(rules,row);
    const diff=Math.max(...found.flatMap((a,h)=>a.map((v,j)=>Math.abs(v-row.word.words[h][j]))));
    if (diff>.001) throw Error('The recalculated forecast differs from the stored result.');
    const matches=rules.weights[row.cue].map((weight,i)=>({weight,name:rules.training_names[i]}))
      .filter(x=>x.weight>0).sort((a,b)=>b.weight-a.weight).slice(0,3);
    by('neighbors').textContent='Closest training instructions: '+matches.map(x=>x.name+' ('+(100*x.weight).toFixed(0)+'%)').join(', ')+'.';
    by('status').textContent='Recalculated all 36 joint changes from the training movements and their saved word-match weights.';
  } catch(e) {if (attempt===revision) by('status').textContent=e.message;}
};
function send(method){
  const {row,horizon}=state();
  if(inGame) window.parent.postMessage({type:'ns-glove-trajectory',id:row.id,horizon,method,forecastMethod:state().method},location.origin);
}
by('play-forecast').onclick=()=>send(state().method);by('play-recording').onclick=()=>send('recording');by('camera').onclick=()=>send('camera');
window.addEventListener('message',event=>{
  if(event.source!==window.parent||event.origin!==location.origin)return;
  if(event.data==='ns-glove-game'){inGame=true;redraw();}
  if(event.data?.type==='ns-glove-error')by('status').textContent=event.data.message;
});
if(window.parent!==window)window.parent.postMessage('ns-glove-ready',location.origin);
redraw();
try {
  const [rig,meta,buffer]=await Promise.all([get(new URL('../fingers/hand-joints.json',import.meta.url),'json'),
    get(new URL('anatomy.json',bones),'json'),get(new URL('anatomy.bin',bones),'arrayBuffer')]);
  const parts=meta.parts.filter(p=>p.view==='hand'),scene={...meta,parts,codes:['WH'],steps:0};
  const views=['prediction','observation'].map(id=>{
    const matrices=new Float32Array(parts.length*16);
    return {view:anatomyView(by(id),'hand',scene,buffer,matrices,[]),matrices};
  });
  images={rig,parts,views};redraw();window.addEventListener('resize',redraw);
} catch(e) {by('status').textContent='The angle table is available. '+e.message;}
