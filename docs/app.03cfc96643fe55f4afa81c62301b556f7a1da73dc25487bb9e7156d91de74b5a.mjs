import {LIMITS,SESSION_FILE_LIMIT,parseRecordingFile,makeSession,parseCsv,validatePacket,combinePackets,summarizePackets,alignPackets,examplePacket,stringifyRecording,isMovementTake,movementTakeClock,elapsedFrame} from './core.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {normalizeFinite,buildPlotSegments} from './plot.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {toPolicyEnvelope} from './packet-policy-bridge.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {evaluate as evaluateMetadata} from './compat-policy.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {renderMetadataReport} from './policy-report-view.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {createPalmReplay} from './replay-view.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {showCalibrationStudy} from './calibration-view.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {discardTemporaryReport,prepareAlignedReport} from './report-export.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';
import {bindTakePose} from './take-pose.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs';

const $=id=>document.getElementById(id);
const colors={neural:'#7757d8',muscle:'#cd6446',displacement:'#287dba',mechanics:'#278476'};
const sampleLabels={
  original:'Original sample',
  nearest:'Nearest sample',
  linear:'Linear interpolation',
  missing_input:'Missing in source',
  long_gap:'Gap exceeds limit',
  outside_range:'Outside recording range'
};
const state={packets:[],aligned:null,takeClock:null,cursor:0,animationFrame:null,traces:[],metadata:null,metadataPackets:null};
const temporaryReportKey='neurotranslator-prepared-report';
let importRevision=0;
let viewRevision=0;
let builtInExamplePacket;
let activeExport=null;
let preparedReport=null;
let exportFeedback='';
const originalSelections = new WeakMap();
const isExample=()=>state.packets.length>0&&state.packets.every(p=>p.dataset.origin==='constructed_example');
const isBuiltInExample=()=>state.packets.length===1&&state.packets[0]===builtInExamplePacket;
const streams=()=>state.packets.flatMap(p=>p.streams.map(s=>({...s,dataset:p.dataset,originalStream:s})));
function element(tag,className,text){const e=document.createElement(tag);if(className)e.className=className;if(text!==undefined)e.textContent=text;return e;}
function message(text,error=false){$('message').textContent=text;$('message').classList.toggle('error',error);}
function downloadFile(name,blob){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
function download(name,value,space=2){downloadFile(name,new Blob([stringifyRecording(value,space)],{type:'application/json'}));}
const setReplayPackets = createPalmReplay({openImport, download});
const setTakePose = bindTakePose($('take-leg-view'));
const exactNumber = value => Object.is(value, -0) ? '-0' : String(value);
const timeline = () => state.aligned?.t ?? state.takeClock;
const playbackLabel = playing => `${playing ? 'Pause' : 'Play'} ${state.takeClock ? 'movement take' : 'aligned signals'}`;
function stop(){
  if(state.animationFrame!==null)cancelAnimationFrame(state.animationFrame);
  state.animationFrame=null;
  $('play').textContent='▶';
  $('play').setAttribute('aria-label',playbackLabel(false));
}
function clearAlignment(){viewRevision++;stop();state.aligned=null;state.cursor=0;}
function getAlignedStreams(){return state.aligned?.streams||[];}
function rememberTemporaryReport(name){
  if(name)sessionStorage.setItem(temporaryReportKey,name);
  else sessionStorage.removeItem(temporaryReportKey);
}

function recoverTemporaryReport(){
  try{
    const name=sessionStorage.getItem(temporaryReportKey);
    if(!name)return;
    preparedReport={async discard(){
      await discardTemporaryReport(navigator.storage,name);
      rememberTemporaryReport(null);
    }};
  }catch{/* This browser disallows tab storage. Ordinary exports still work. */}
}

function renderReportControls(){
  if(activeExport&&activeExport.alignment!==state.aligned) activeExport.controller.abort();
  const readyForCurrent=preparedReport&&preparedReport.alignment===state.aligned;
  $('export').disabled=!state.aligned||Boolean(activeExport||preparedReport);
  $('report-cancel').hidden=!activeExport||activeExport.controller.signal.aborted;
  $('report-clear').hidden=!preparedReport;
  $('report-download').hidden=!readyForCurrent;
  $('report-status').textContent=preparedReport&&!readyForCurrent
    ?'Clear the prepared report before exporting the current alignment.'
    :exportFeedback;
  $('report-export').hidden=!activeExport&&!preparedReport&&!exportFeedback;
}

async function exportAlignedData(){
  if(!state.aligned||activeExport||preparedReport)return;
  const request={alignment:state.aligned,controller:new AbortController()};
  activeExport=request;
  exportFeedback='Preparing the report on this device…';
  renderReportControls();
  const report={application:'NeuroTranslator',operation:'declared-clock alignment, not learned translation',
    example:isExample(),sourcePackets:state.packets,alignment:request.alignment,metadataCheck:state.metadata};
  const {signal}=request.controller;
  const help='This browser could not save the full report. Use Save session to keep the recordings and alignment settings.';
  try{
    const result=await prepareAlignedReport(report,{signal,storage:navigator.storage,rememberTemporary:rememberTemporaryReport});
    if(signal.aborted){
      await result?.discard?.();
      exportFeedback='Export cancelled.';
    }else if(!result){
      exportFeedback=help;
    }else if(result.name.endsWith('.gz')){
      try{
        const link=$('report-download');
        link.href=URL.createObjectURL(result.blob);
        link.download=result.name;
        preparedReport={...result,alignment:request.alignment,url:link.href};
        exportFeedback=result.discard
          ?'After the download finishes, clear the temporary copy from this browser. Unzip the report to read the JSON.'
          :'Download the compressed report and unzip it to read the JSON.';
      }catch(error){
        await result.discard?.();
        throw error;
      }
    }else{
      downloadFile(result.name,result.blob);
      exportFeedback='';
    }
  }catch{
    recoverTemporaryReport();
    exportFeedback=signal.aborted?'Export cancelled.':help;
  }finally{
    activeExport=null;
    renderReportControls();
  }
}
function renderMetadata(){
  if(state.metadataPackets!==state.packets){
    state.metadataPackets=state.packets;state.metadata=null;
    if(state.packets.length){
      try{const mapping=toPolicyEnvelope(state.packets);state.metadata={mapping,report:mapping.policyInput?evaluateMetadata(mapping.policyInput):null};}
      catch{state.metadata={mapping:{status:'blocked',diagnostics:[{message:'The metadata check could not finish. Your original samples are unchanged.'}]},report:null};}
    }
  }
  renderMetadataReport($('metadata-report'),state.metadata||{});
  const pending=state.metadata?.report?.descriptors?.filter(d=>d.status==='invalid'||d.reasons?.some(r=>r.severity!=='info')).length||0;
  const blocked=state.metadata&&(state.metadata.mapping.status!=='mapped'||state.metadata.report?.status!=='evaluated');
  $('metadata-summary').textContent=!state.packets.length?'Metadata checks · no recordings':blocked?'Metadata checks · needs attention':pending?`Metadata checks · ${pending} ${pending===1?'stream needs':'streams need'} more detail`:'Metadata checks · inspect the declarations';
  $('export-metadata').disabled=!state.metadata;
}
function render(){
  const all=streams();$('packet-count').textContent=`${state.packets.length} loaded`;
  const takeOnly=state.packets.length===1&&isMovementTake(state.packets[0]);
  state.takeClock=state.aligned?null:movementTakeClock(state.packets);
  if(!state.takeClock)setTakePose(null);
  $('example-notice').hidden=!isExample();
  for(const kind of Object.keys(colors)){
    const ss=all.filter(s=>s.modality===kind);$(`count-${kind}`).textContent=`${ss.length} stream${ss.length===1?'':'s'}`;
    $(`origin-${kind}`).textContent=ss.length?[...new Set(ss.map(s=>s.dataset.origin==='constructed_example'?'Example':s.origin))].join(' / '):'No data';
  }
  $('recording-list').replaceChildren();
  for(const p of state.packets){
    const card=element('article','recording-card'),top=element('div','recording-top');top.append(element('h3','',p.dataset.name));
    const remove=element('button','remove-recording','×');remove.setAttribute('aria-label',`Remove ${p.dataset.name}`);remove.addEventListener('click',()=>{state.packets=state.packets.filter(x=>x!==p);clearAlignment();render();message('Recording removed.');});top.append(remove);card.append(top);
    if(isMovementTake(p)){
      card.append(element('p','','NeuroSurge movement take · game pose estimates'));
      card.append(element('p','','Clock starts when the take begins'));
    }else{
      card.append(element('p','',p.dataset.origin==='constructed_example'?'Constructed software example':`${p.dataset.organism||'Unknown organism'} · subject: ${p.dataset.subjectId||'unknown'}`));
      card.append(element('p','',`Clock: ${p.dataset.timebase||'unknown'}`));
    }
    const dots=element('div','type-dots');for(const modality of [...new Set(p.streams.map(s=>s.modality))]){const dot=element('span');dot.style.background=colors[modality];dot.title=modality;dots.append(dot);}card.append(dots);
    card.append(element('p','',`${p.streams.length} ${p.streams.length===1?'stream':'streams'} · ${p.streams.reduce((n,s)=>n+s.t.length,0).toLocaleString()} samples`));
    card.append(element('p','',`Partition: ${p.dataset.split||'unspecified'} · ${p.dataset.license||'permission unspecified'}`));
    $('recording-list').append(card);
  }
  $('neural-coverage').replaceChildren();
  for(const [region,label] of [['brain','Brain'],['spinal','Spinal'],['peripheral','Peripheral'],['autonomic','Autonomic'],['visceral','Visceral']]){
    const ss=all.filter(s=>s.modality==='neural'&&s.region===region);const measured=ss.filter(s=>s.origin==='measured'&&s.dataset.origin!=='constructed_example');
    const origins=[...new Set(ss.map(s=>s.dataset.origin==='constructed_example'?'Example':s.origin))];
    const row=element('div','regionrow');row.append(element('span','',label),element('span','',measured.length?`${measured.length} measured`:ss.length?origins.join(' / '):'No recording'));$('neural-coverage').append(row);
  }
  const unspecified=all.filter(s=>s.modality==='neural'&&!s.region).length;
  if(unspecified){const row=element('div','regionrow');row.append(element('span','','Region undeclared'),element('span','',`${unspecified} streams`));$('neural-coverage').append(row);}
  $('alignment-warnings').replaceChildren();
  const warnings=state.packets.length?summarizePackets(state.packets).warnings:[];
  $('alignment-warnings').hidden=takeOnly||!warnings.length;
  if(!takeOnly&&warnings.length){$('alignment-warnings').append(element('strong','','Check the recording metadata'));const list=element('ul');for(const warning of warnings)list.append(element('li','',warning));$('alignment-warnings').append(list);}
  const aligned=Boolean(state.aligned);$('mode-badge').textContent=aligned?'Aligned samples':'Original samples';
  let caption='Each trace uses its own declared clock. Cross-dataset synchronization has not been established.';
  if(aligned)caption=`${isExample()?'Example clock':'Declared common clock'} · ${state.aligned.t.length.toLocaleString()} points · ${$('method').selectedOptions[0].textContent}`;
  else if(state.takeClock)caption='Move Take time to read all graphs at the same saved instant. Breaks mark missing estimates.';
  else if(takeOnly)caption='Times are seconds from the start of the take. Breaks mark missing estimates.';
  $('alignment-caption').textContent=caption;
  const sampleCount=timeline()?.length??0;
  $('playback').hidden=sampleCount===0;
  $('playback').dataset.clock=state.takeClock?'take':'aligned';
  $('playback').closest('.workspace').classList.toggle('take-workspace',Boolean(state.takeClock));
  $('cursor-label').textContent=state.takeClock?'Take time':'Aligned time';
  $('play').setAttribute('aria-label',playbackLabel(state.animationFrame!==null));
  $('export').hidden=Boolean(state.takeClock);
  $('show-originals').hidden=!aligned;
  $('play').disabled=sampleCount<2;
  $('cursor').disabled=sampleCount<2;
  $('cursor').max=Math.max(0,sampleCount-1);
  renderReportControls();
  $('save-session').disabled=!all.length;
  for(const id of ['method','step','max-gap'])$(id).parentElement.hidden=takeOnly;
  $('align').hidden=takeOnly;
  $('align').disabled=takeOnly||!all.length;
  renderMetadata();renderTraces();setReplayPackets(state.packets);
}
function appendOriginalInspector(trace, plot, stream, name) {
  const original = stream.originalStream;
  const selection = originalSelections.get(original) ?? { index: 0, open: false };
  originalSelections.set(original, selection);
  const shared = Boolean(state.takeClock);
  const count = stream.t.length;
  const details = element('details', 'original-inspector');
  const summary = element('summary', '', 'Inspect original samples');
  summary.setAttribute('aria-label', `Inspect original samples for ${name}`);
  details.append(summary);

  const readout = element('p', 'original-reading');
  const position = element('span');
  const amplitude = element('strong');
  readout.append(position, amplitude);
  details.append(readout);
  const slider = element('input');
  slider.type = 'range';
  slider.min = '0';
  slider.max = String(count - 1);
  slider.step = '1';
  slider.value = String(selection.index);
  slider.disabled = count === 1;
  slider.setAttribute('aria-label', `Original sample for ${name}`);
  details.append(slider);
  const description = [];
  if (stream.measurement) description.push(stream.measurement);
  if (typeof stream.sourceUnit === 'string' && stream.sourceUnit.trim() && stream.sourceUnit !== stream.unit) {
    description.push(`The source file labels the unit “${stream.sourceUnit}”.`);
  }
  if (description.length) details.append(element('p', 'original-measurement', description.join(' · ')));

  const marker = shared ? null : element('span', 'sample-marker');
  if(marker){
    marker.setAttribute('aria-hidden', 'true');
    plot.append(marker);
  }
  function showSample() {
    const index = shared ? state.cursor : selection.index;
    const time = stream.t[index];
    const value = stream.values[index];
    slider.value = String(index);
    position.textContent = `Sample ${index + 1} of ${count} · ${exactNumber(time)} s`;
    amplitude.textContent = value === null ? 'Missing in source' : `${exactNumber(value)} ${stream.unit}`;
    slider.setAttribute('aria-valuetext', `${position.textContent}, ${amplitude.textContent}`);
    if(marker){
      marker.style.setProperty('--sample-position', `${100 * normalizeFinite(time, stream.t[0], stream.t.at(-1))}%`);
      marker.hidden = !details.open;
    }
  }
  details.open = selection.open;
  slider.addEventListener('input', () => {
    if(shared){stop();selectSample(slider.valueAsNumber);}
    else selection.index = slider.valueAsNumber;
    showSample();
  });
  details.addEventListener('toggle', () => {
    selection.open = details.open;
    if(marker)marker.hidden = !details.open;
    else if(details.open)showSample();
  });
  showSample();
  trace.append(details);
  if(shared)return () => {
    if(details.open)showSample();
    else slider.value = String(state.cursor);
  };
}
function renderTraces(){
  $('traces').replaceChildren();state.traces=[];
  const ss=state.aligned?getAlignedStreams():streams();
  if(!ss.length){$('traces').append(element('p','empty','Import a recording or load the constructed example.'));return;}
  for(const s of ss){
    const duplicateChannel = ss.some(other => other.dataset.id === s.dataset.id && other.id !== s.id && other.label === s.label);
    const channelName = duplicateChannel ? `${s.label} (${s.id})` : s.label;
    const duplicateRecording = state.packets.some(p => p.dataset.id !== s.dataset.id && p.dataset.name === s.dataset.name);
    const recordingName = duplicateRecording ? `${s.dataset.name} (${s.dataset.id})` : s.dataset.name;
    const name = `${channelName} in ${recordingName}`;
    const origin = s.dataset.origin === 'constructed_example' ? 'constructed example' : s.origin;
    const trace=element('article','trace'),head=element('div','trace-head'),label=element('div');
    label.append(element('strong','',channelName),element('span','unit',s.unit));label.style.color=colors[s.modality];
    head.append(label,element('span','trace-origin',`${s.modality} · ${origin}`));trace.append(head);
    const plot=element('div','trace-plot');
    const canvas=element('canvas');
    canvas.setAttribute('role','img');
    canvas.setAttribute('aria-label',`${name}, ${s.unit}, ${origin} ${s.modality} signal`);
    plot.append(canvas);
    let marker,value,source;
    if(timeline()){
      marker=element('span','sample-marker');
      marker.setAttribute('aria-hidden','true');
      plot.append(marker);
      const reading=element('p','sample-reading');
      value=element('strong','sample-value');
      source=element('span','sample-source');
      reading.append(value,source);
      head.append(reading);
    }
    trace.append(plot);
    const time=state.aligned?state.aligned.t:s.t;
    const clock=isMovementTake(s)?'Elapsed time in this take':s.dataset?.timebase||'declared packet clock';
    const sourceName = state.packets.length > 1 ? recordingName + ' · ' : '';
    trace.append(element('p','trace-clock',`${sourceName}${time[0].toFixed(3)}–${time.at(-1).toFixed(3)} s · ${clock}${s.frame?` · frame: ${s.frame}`:''}`));
    const updateInspector=state.aligned?undefined:appendOriginalInspector(trace,plot,s,name);
    $('traces').append(trace);state.traces.push({canvas,marker,value,source,stream:s,time,updateInspector});
  }
  drawTraces();
  if(timeline())renderCursor();
}
function drawTraces(){
  for(const {canvas,stream,time} of state.traces){
    const width=Math.max(100,canvas.clientWidth),height=68,dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=width*dpr;canvas.height=height*dpr;
    const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);ctx.clearRect(0,0,width,height);ctx.strokeStyle='#edf1f6';ctx.lineWidth=1;
    for(const fraction of [.25,.5,.75]){ctx.beginPath();ctx.moveTo(0,height*fraction);ctx.lineTo(width,height*fraction);ctx.stroke();}
    const values=stream.values;let low=Infinity,high=-Infinity;for(const v of values){if(v!==null&&Number.isFinite(v)){low=Math.min(low,v);high=Math.max(high,v);}}
    if(low===Infinity){ctx.fillStyle='#627181';ctx.font='10px Arial, sans-serif';ctx.fillText('No values to plot',10,36);continue;}
    const y=v=>height-8-normalizeFinite(v,low,high)*(height-16),x=i=>normalizeFinite(time[i],time[0],time.at(-1))*(width-1);
    ctx.strokeStyle=colors[stream.modality]||'#315ae6';ctx.lineWidth=1.35;
    // Bins retain extrema and break at missing samples; original/aligned values remain in export.
    for(const points of buildPlotSegments(values,Math.floor(width))){
      ctx.beginPath();ctx.moveTo(x(points[0]),y(values[points[0]]));
      for(const index of points.slice(1))ctx.lineTo(x(index),y(values[index]));ctx.stroke();
      if(points.length===1){ctx.fillStyle=colors[stream.modality]||'#315ae6';ctx.beginPath();ctx.arc(x(points[0]),y(values[points[0]]),1.4,0,Math.PI*2);ctx.fill();}
    }
    ctx.fillStyle='#9aa7b7';ctx.font='8px Arial, sans-serif';ctx.fillText(high.toPrecision(3),3,9);ctx.fillText(low.toPrecision(3),3,height-1);
  }
}
function renderCursor(){
  const grid=timeline();
  const index=state.cursor;
  const selectedTime=grid[index];
  const displayTime=state.takeClock?Number(selectedTime.toFixed(3)):Number(selectedTime.toPrecision(12));
  const position=normalizeFinite(selectedTime,grid[0],grid.at(-1))*100;
  $('cursor').value=index;
  $('cursor').setAttribute('aria-valuetext',`${displayTime} seconds, ${state.takeClock?'frame':'point'} ${index+1} of ${grid.length}`);
  $('cursor-time').textContent=`${displayTime} s`;
  $('cursor-time').title=`${selectedTime} s`;
  $('cursor-step').textContent=`${index+1} of ${grid.length}`;
  if(state.takeClock)setTakePose(state.packets[0],index);
  for(const {marker,value,source,stream,updateInspector} of state.traces){
    const sample=stream.values[index];
    marker.style.setProperty('--sample-position',`${position}%`);
    const exact=sample===null?null:exactNumber(sample);
    const shown=sample===null?'Missing':Object.is(sample,-0)?'-0':Number(sample.toPrecision(state.takeClock?5:8));
    value.textContent=sample===null?shown:`${shown} ${stream.unit}`;
    value.title=exact===null?'':`${exact} ${stream.unit}`;
    source.textContent=state.takeClock?(sample===null?'Missing in take':'Saved game estimate'):sampleLabels[stream.status[index]];
    updateInspector?.();
  }
}
function selectSample(index){
  if(!timeline()||!Number.isInteger(index)||index<0||index>=timeline().length||index===state.cursor)return;
  viewRevision++;
  state.cursor=index;
  renderCursor();
}
function align(){
  viewRevision++;
  try{
    stop();
    state.aligned=alignPackets(state.packets,{stepSeconds:Number($('step').value),maxGapSeconds:Number($('max-gap').value),method:$('method').value});
    state.cursor=0;render();
    const missing=getAlignedStreams().reduce((n,s)=>n+s.values.filter(v=>v===null).length,0);
    message(`${isExample()?'Constructed example aligned':'Aligned using your declared subject, recording and clock'}. ${missing.toLocaleString()} missing values retained. No samples extrapolated.`);
  }catch(error){clearAlignment();render();message(error.message||String(error),true);}
}
function loadExample(){builtInExamplePacket=validatePacket(examplePacket());state.packets=[builtInExamplePacket];clearAlignment();render();align();}
function openImport(){importRevision++;$('import-error').textContent='';$('import-dialog').showModal();}
function showExplorer(){
  const heading = $('signal-explorer');
  heading.focus({preventScroll: true});
  heading.scrollIntoView({behavior: 'instant', block: 'start'});
}
function setCsvMode(enabled){
  const fields=$('csv-fields');fields.hidden=!enabled;
  for(const control of fields.querySelectorAll('input,select'))control.disabled=!enabled;
}
function finishImport(){
  render();
  $('import-dialog').close();
  $('import-form').reset();
  setCsvMode(false);
}
function addPacket(packet, stillCurrent){
  const kept=isBuiltInExample()?[]:state.packets;
  if(kept.some(p=>p.dataset.id===packet.dataset.id))throw new Error('That dataset ID is already loaded. Remove it first or use a distinct ID.');
  const prospective=[...kept,packet];
  if(prospective.reduce((n,p)=>n+p.streams.length,0)>LIMITS.maxStreams)throw new Error('This browser preview supports 64 selected streams. Import a smaller channel selection.');
  combinePackets(prospective);
  if(stillCurrent&&!stillCurrent())return false;
  state.packets=prospective;
  clearAlignment();
  return true;
}

async function openNeuroSurgeTake(){
  const fragment=location.hash;
  if(!fragment.startsWith('#take-inspection='))return;
  let address=location.href;
  const original=state.packets;
  const importing=importRevision;
  const viewing=viewRevision;
  const waiting=()=>state.packets===original&&importRevision===importing&&viewRevision===viewing&&location.href===address;
  const help='Download the take in NeuroSurge, then choose Import recordings here.';
  const opening='Opening your NeuroSurge take…';
  try{
    const {inspectionToken,clearInspectionAddress,receiveTake}=await import('./take-handoff.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs');
    if(!waiting())return;
    const token=inspectionToken(fragment);
    clearInspectionAddress(window);
    address=location.href;
    if(!token){message(help,true);return;}
    message(opening);
    const opened=await receiveTake(window,token,async (text,current)=>{
      const {movementTakePacket}=await import('./neurosurge-recording.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs');
      if(!current()||!waiting())return false;
      if(!addPacket(movementTakePacket(text),()=>current()&&waiting()))return false;
      render();
      showExplorer();
      message(state.takeClock?'Take opened. Use Take time to read the saved estimates together.':'Take opened. Choose Inspect original samples to read the saved estimates.');
      return true;
    });
    if(!opened&&(waiting()||$('message').textContent===opening))message(help,true);
  }catch{if(waiting())message(help,true);}
}

function canReplaceRecordings(){
  return !state.packets.length || isBuiltInExample() || window.confirm('Replace the recordings currently open?');
}
function reopenSession(session){
  if(!canReplaceRecordings())return;
  stop();
  state.packets=session.packets;
  state.aligned=session.aligned;
  state.cursor=session.cursor;
  if(session.aligned){
    $('step').value=session.aligned.stepSeconds;
    $('max-gap').value=session.aligned.maxGapSeconds;
    $('method').value=session.aligned.method;
  }
  finishImport();
  showExplorer();
  message('Session reopened.');
}
setCsvMode(false);
$('load-example').addEventListener('click', () => {
  if(!canReplaceRecordings())return;
  loadExample();
  showExplorer();
});
$('import-open').addEventListener('click',openImport);$('add-source').addEventListener('click',openImport);$('import-close').addEventListener('click',()=>$('import-dialog').close());
$('clear-all').addEventListener('click',()=>{state.packets=[];clearAlignment();render();message('Recordings cleared.');});
$('file').addEventListener('change',()=>{
  importRevision++;
  setCsvMode(Boolean($('file').files[0]?.name.toLowerCase().endsWith('.csv')));
});
$('import-form').addEventListener('submit',async event=>{
  event.preventDefault();$('import-error').textContent='';const file=$('file').files[0];if(!file)return;
  const revision=++importRevision;
  try{
    const csv = file.name.toLowerCase().endsWith('.csv');
    if(file.size>(csv ? LIMITS.maxBytes : SESSION_FILE_LIMIT))throw new Error(csv ? 'Use a CSV no larger than 5 MiB.' : 'The JSON file exceeds the browser limit for a saved session.');
    const fields=csv ? Object.fromEntries(new FormData(event.target)) : null;
    const text=await file.text();let packet;
    if(revision!==importRevision||!$('import-dialog').open)return;
    if(csv){
      const f=fields;
      packet=parseCsv(text,{dataset:{id:f.datasetId,name:f.name,sourceUrl:f.sourceUrl,license:f.license,organism:f.organism,subjectId:f.subjectId,recordingId:f.recordingId,task:f.task,timebase:f.timebase,split:f.split},stream:{id:`${f.datasetId}-${f.modality}`,modality:f.modality,region:f.modality==='neural'?(f.region||undefined):undefined,label:f.label,unit:f.unit,frame:f.frame||undefined,origin:f.origin}});
    }else{
      const result=parseRecordingFile(text,{recognizeMovementTake:true});
      if(result.session){reopenSession(result.session);return;}
      if(result.movementTake){
        const {movementTakePacket}=await import('./neurosurge-recording.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs');
        if(revision!==importRevision||!$('import-dialog').open)return;
        packet=movementTakePacket(text);
      }else packet=result.packet;
    }
    addPacket(packet);
    finishImport();
    message(isMovementTake(packet)?(state.takeClock?'Movement take imported. Use Take time to read the saved estimates together.':'Movement take imported. Choose Inspect original samples to read the saved estimates.'):'Recording imported. Inspect its metadata, then align compatible recordings.');
  }catch(error){if(revision===importRevision&&$('import-dialog').open)$('import-error').textContent=error.message||String(error);}
});
$('align').addEventListener('click',align);
$('show-originals').addEventListener('click',()=>{
  clearAlignment(); render();
  document.querySelector('.original-inspector summary')?.focus();
  message('Showing original samples on each recording’s clock.');
});
for(const id of ['step','max-gap','method'])$(id).addEventListener('change',()=>{clearAlignment();render();message('Settings changed. Align again to apply them.');});
$('cursor').addEventListener('input',()=>{stop();selectSample($('cursor').valueAsNumber);});
$('play').addEventListener('click',()=>{
  viewRevision++;
  if(state.animationFrame!==null){stop();return;}
  const grid=timeline();
  if(!grid||grid.length<2)return;
  const take=Boolean(state.takeClock);
  if(take&&state.cursor===grid.length-1)selectSample(0);
  const startedAt=performance.now();
  const startIndex=state.cursor;
  const count=grid.length;
  $('play').textContent='Ⅱ';
  $('play').setAttribute('aria-label',playbackLabel(true));
  function tick(now){
    const elapsed=Math.max(0,now-startedAt);
    if(take){
      const time=grid[startIndex]+elapsed/1000;
      selectSample(elapsedFrame(grid,time));
      if(time>=grid.at(-1)){stop();return;}
    }else{
      const steps=Math.floor(elapsed*count/10000);
      selectSample((startIndex+steps)%count);
    }
    state.animationFrame=requestAnimationFrame(tick);
  }
  state.animationFrame=requestAnimationFrame(tick);
});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&state.takeClock&&state.animationFrame!==null)stop();});
$('export').addEventListener('click',exportAlignedData);
$('report-cancel').addEventListener('click',()=>{
  activeExport?.controller.abort();
  exportFeedback='Cancelling export…';
  renderReportControls();
});
$('report-clear').addEventListener('click',async()=>{
  const button=$('report-clear');
  button.disabled=true;
  try{
    await preparedReport.discard?.();
    if(preparedReport.url)URL.revokeObjectURL(preparedReport.url);
    $('report-download').removeAttribute('href');
    preparedReport=null;
    exportFeedback='';
    renderReportControls();
    if(!$('export').disabled)$('export').focus();
  }catch{
    exportFeedback='The browser could not clear the prepared report. Try again.';
    $('report-status').textContent=exportFeedback;
  }finally{
    button.disabled=false;
  }
});
$('save-session').addEventListener('click',()=>{if(state.packets.length)download('neurotranslator-session.json',makeSession(state.packets,state.aligned,state.cursor),0);});
$('export-metadata').addEventListener('click',()=>{if(state.metadata)download('neurotranslator-inspection.json',{application:'NeuroTranslator',operation:'Original source samples and metadata checks; no pairing or learned translation',example:isExample(),sourcePackets:state.packets,metadataCheck:state.metadata});});
$('download-template').addEventListener('click',()=>download('neurotranslator-example.json',examplePacket()));
window.addEventListener('resize',drawTraces);
async function catalogue(){
  try{const response=await fetch('datasets.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.json');if(!response.ok)return;const data=await response.json();for(const d of data.datasets||data){const card=element('article','dataset-card');card.append(element('h3','',d.name),element('p','',d.modalities?.join(' · ')||d.modality||''),element('p','',d.description||d.coverage||''),element('p','catalogue-limit',d.limit||d.pairingLimit||''));card.append(element('p','',`Reference metadata · ${(d.license||[]).join(', ')} · recordings not included`));if(d.url&&/^https:\/\//i.test(d.url)){const link=element('a','',`Source ↗`);link.href=d.url;link.target='_blank';link.rel='noopener noreferrer';card.append(link);}$('catalogue-list').append(card);}$('catalogue-section').hidden=!$('catalogue-list').children.length;}catch{/* Optional catalogue is independent of data import and alignment. */}
}
recoverTemporaryReport();loadExample();catalogue();showCalibrationStudy();
openNeuroSurgeTake();

// An inspection light for the launcher chrome. It never changes values inside a plot.
(() => {
  if (document.querySelector('[data-launch-light]')) return;
  const heading = document.querySelector('h1');
  if (!heading) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const light = document.createElement('span');
  light.dataset.launchLight = '';
  light.setAttribute('aria-hidden','true');
  Object.assign(light.style,{position:'fixed',inset:'0 0 auto',height:'3px',zIndex:'100',pointerEvents:'none',overflow:'hidden'});
  const glint = document.createElement('i');
  Object.assign(glint.style,{display:'block',width:'40%',height:'100%',
    background:'linear-gradient(90deg,transparent,var(--launch-glow,#9b8058),transparent)',opacity:'.78'});
  light.append(glint);document.body.append(light);
  const animation=glint.animate?.([{transform:'translateX(-110%)'},{transform:'translateX(280%)'}],
    {duration:10400,iterations:Infinity,easing:'ease-in-out',direction:'alternate'});
  // Let the launch illustration catch the light without moving an image or its caption.
  const portrait=document.querySelector('img[src*="game-view"]');
  const portraitLight=portrait?.animate?.([{filter:'brightness(.94)'},{filter:'brightness(1.055)'}],
    {duration:7300,iterations:Infinity,direction:'alternate',easing:'ease-in-out'});
  const button=document.createElement('button');
  button.type='button';button.dataset.launchMotion='';
  Object.assign(button.style,{font:'inherit',fontSize:'.83rem',padding:'.4rem .65rem',margin:'.45rem 0',
    color:'inherit',background:'transparent',border:'1px solid currentColor',borderRadius:'.35rem',cursor:'pointer',minHeight:'44px'});
  const location=document.querySelector('footer') || heading.parentElement;
  location.append(button);
  let paused=false;
  try{paused=sessionStorage.getItem('hub-motion-paused')==='yes';}catch{}
  function update(){
    button.hidden=reduced.matches;
    button.textContent=paused?'Resume ambient motion':'Pause ambient motion';
    button.setAttribute('aria-pressed',String(paused));
    if(reduced.matches||paused||document.hidden){animation?.pause();portraitLight?.pause();light.hidden=true;}
    else{light.hidden=false;animation?.play();portraitLight?.play();}
  }
  button.addEventListener('click',()=>{paused=!paused;try{sessionStorage.setItem('hub-motion-paused',paused?'yes':'no');}catch{}update();});
  reduced.addEventListener?.('change',update);document.addEventListener('visibilitychange',update);update();
  const ink=document.createElement('span');
  ink.setAttribute('aria-hidden','true');ink.dataset.launchInk='';ink.hidden=true;
  Object.assign(ink.style,{position:'fixed',zIndex:'100',pointerEvents:'none',boxSizing:'border-box',
    borderBottom:'2px solid var(--launch-glow,#b58b57)',borderRadius:'1px',background:'rgba(206,167,101,.14)'});
  document.body.append(ink);
  function clear(){ink.hidden=true;}
  let fade,frame=0,last=null;
  function draw(e) {
    if(!e||e.target?.closest?.('input,textarea,[contenteditable=true]')||!window.getSelection()?.isCollapsed){clear();return;}
    const x=e.clientX,y=e.clientY,h=document.caretPositionFromPoint?.(x,y);
    const legacy=h?null:document.caretRangeFromPoint?.(x,y),n=h?.offsetNode??legacy?.startContainer;
    if(n?.nodeType!==3||!e.target?.contains(n)){clear();return;}
    const offset=h?.offset??legacy.startOffset;
    for(const i of [offset,offset-1]){
      if(i<0||i>=n.length||!n.data[i].trim())continue;
      const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+1);
      const box=r.getBoundingClientRect();
      if(x<box.left||x>=box.right||y<box.top||y>=box.bottom)continue;
      Object.assign(ink.style,{left:box.x+'px',top:box.y+'px',width:box.width+'px',height:box.height+'px'});
      ink.hidden=false;return;
    }
    clear();
  }
  document.addEventListener('pointermove',e=>{
    if(e.buttons||e.pointerType==='touch')return;last=e;
    if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw(last);});
  },{passive:true});
  document.addEventListener('pointerdown',e=>{
    if(frame)cancelAnimationFrame(frame);frame=0;clearTimeout(fade);draw(e);
    ink.style.background='rgba(216,175,104,.37)';
  },{passive:true});
  document.addEventListener('pointerup',e=>{
    ink.style.background='rgba(206,167,101,.14)';if(e.pointerType==='touch')fade=setTimeout(clear,260);
  },{passive:true});
  document.addEventListener('pointercancel',clear,{passive:true});
  document.addEventListener('scroll',clear,{capture:true,passive:true});window.addEventListener('resize',clear,{passive:true});
  document.addEventListener('selectionchange',()=>{if(!window.getSelection()?.isCollapsed)clear();});window.addEventListener('blur',clear);
})();
