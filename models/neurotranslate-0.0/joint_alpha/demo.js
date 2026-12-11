"use strict";
const el = id => document.getElementById(id);
let catalog, task, record, serial = 0;
// Keep the input's origin in the page, outside the predictor's JSON format.
let inputName = null, edited = false;
const copy = value => JSON.parse(JSON.stringify(value));
const isRank = () => Array.isArray(record.X[0][0][0]);
const series = () => isRank() ? record.X[0][Number(el("candidate").value)] : record.X[0];
const row = () => catalog.tasks[task];
const label = text => String(text).replaceAll("_", " ");
const candidateLabel = i => "Candidate "+(i+1)+(record.valid?.[0]?.[i]===false?" (excluded)":"");

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw Error(body.error || "Could not read the forecast.");
  return body;
}
function tell(message, failed=false) {
  el("status").textContent = message;
  el("status").classList.toggle("error", failed);
}
function options(node, labels) {
  node.replaceChildren(...labels.map((label, index) => new Option(label, String(index))));
}
function syncSave() {
  const blocked = !record || el("run").disabled || el("value").validity.badInput;
  el("save").disabled = blocked;
  return !blocked;
}
function showSeries(editing=false) {
  const values = series().map(frame => frame[Number(el("channel").value)]);
  const unit = row().schema.input_units[Number(el("channel").value)];
  el("unit").textContent = unit ? "(" + unit + ")" : "";
  if (!editing) el("value").value = values[Number(el("step").value)] ?? "";
  syncSave();
  const canvas = el("plot"), ctx = canvas.getContext("2d");
  const w = canvas.width, h = canvas.height, pad = 13;
  ctx.clearRect(0, 0, w, h);
  const finite = values.filter(value => typeof value === "number" && Number.isFinite(value));
  const step = Number(el("step").value), chosen = values[step];
  const suffix = !unit || unit==="0 or 1" || unit==="-1 or +1" ? "" : " "+unit;
  const channel = label(row().schema.channels[Number(el("channel").value)]);
  const who = isRank()?candidateLabel(Number(el("candidate").value))+" · ":"";
  const name = who+channel+" · Step "+(step+1)+" of "+values.length+" · ";
  const distinct = [...new Set(finite)];
  const short = n => n.toLocaleString(undefined,{maximumSignificantDigits:5});
  const number = new Set(distinct.map(short)).size===distinct.length ? short : String;
  const lo = Math.min(...finite), hi = Math.max(...finite);
  const reading = chosen===null ? (finite.length?"Missing reading":"All readings are missing") : number(chosen)+suffix;
  const current = name+reading+".";
  let detail = "";
  if(values.length>1 && finite.length===1) detail=" Only one reading is available.";
  else if(distinct.length>1) detail=" Range "+number(lo)+" to "+number(hi)+suffix+".";
  else if(finite.length>1) detail=chosen===null ? " Available readings equal "+number(lo)+suffix+"." : " Available readings are equal.";
  if(chosen===null && task==="human_touch_afferent") detail+=" Touch needs every reading.";
  el("range").textContent=current+detail;
  el("step").setAttribute("aria-describedby","range");
  const list = distinct.length>1 || (finite.length>0 && finite.length<values.length);
  const sequence = list ? " In time order"+(suffix?" ("+unit+")":"")+", "+
    values.map(v=>v===null?"missing":number(v)).join(", ")+"." : "";
  canvas.setAttribute("aria-label",current+detail+sequence);
  const stepX = i => pad+(w-2*pad)*(values.length===1 ? 0.5 : i/(values.length-1));
  const x = stepX(step);
  // The guide marks the time step even when no value exists at that step.
  ctx.save();
  ctx.strokeStyle="#173d40";ctx.lineWidth=3;ctx.setLineDash([6,5]);
  ctx.beginPath();ctx.moveTo(x,3);ctx.lineTo(x,h-3);ctx.stroke();
  ctx.restore();
  if(!finite.length)return;
  const point = (v,i) => [stepX(i), hi===lo?h/2:h-pad-(h-2*pad)*(v-lo)/(hi-lo)];
  ctx.strokeStyle="#096e63";ctx.fillStyle="#096e63";ctx.lineWidth=3;
  let drawing=false;
  ctx.beginPath();
  values.forEach((v,i) => {
    if (v === null) {drawing=false;return;}
    const [x,y]=point(v,i);
    if(drawing) ctx.lineTo(x,y); else ctx.moveTo(x,y);
    drawing=true;
  });
  ctx.stroke();
  values.forEach((v,i) => {
    if (v === null) return;
    const [x,y]=point(v,i);ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.fill();
  });
  if(chosen!==null){
    const y=point(chosen,step)[1];
    ctx.save();ctx.strokeStyle="#173d40";ctx.lineWidth=4;
    ctx.strokeRect(x-9,y-9,18,18);ctx.restore();
  }
}
function initializeControls() {
  el("candidate-wrap").hidden = !isRank();
  if (isRank()) options(el("candidate"), record.X[0].map((_,i)=>candidateLabel(i)));
  options(el("channel"), row().schema.channels.map(label));
  options(el("step"), series().map((_,i)=>String(i+1)+(i===series().length-1?" (latest)":"")));
  el("step").value=String(series().length-1);
  showSeries();
}
function sameValues(a,b) {
  if (a===b) return true;
  return Array.isArray(a) && Array.isArray(b) && a.length===b.length &&
    a.every((v,i)=>sameValues(v,b[i]));
}
function matchesExample() {
  const example=row().example;
  if (task!==example.task || record.task!==task || !sameValues(record.X,example.X)) return false;
  // The predictor includes every candidate when the mask is omitted.
  const mask=input=>input.valid ?? [input.X[0].map(()=>true)];
  return !isRank() || sameValues(mask(record),mask(example));
}
function describeInput() {
  let source;
  if (inputName===null) source=edited ? "Invented example · edited" : "Invented example";
  else if (edited) source="Edited input from "+inputName;
  else source="Input file · "+inputName+". "+(matchesExample()
    ? "These readings match the invented example."
    : "The file does not tell us how the readings were obtained.");
  el("source").textContent=source;
  if (task==="landmark_motion") {
    el("horizon").textContent=!edited && matchesExample()
      ? "The invented example asks for movement 120 milliseconds ahead."
      : "Five camera frames · The requested lead is in seconds in each frame.";
  }
}
function showStudy() {
  const recordings={
    human_leg_emg:"Look for leg muscle voltage in six adults.",
    human_sacrum_path:"Look for movement at the sacrum in six adults. In the Touch study file this is the pelvis path.",
    macaque_cortex_to_motion:"Both movement tests used one macaque on the same day, a week after the training recording. Read blocks 1 and 2.",
    macaque_motion_to_cortex:"Both spike count tests used one macaque on the same day, a week after the training recording. Read blocks 1 and 2.",
    rat_next_unit:"Read the results for later trips by rat JS14 and for a different rat, ER1.",
    optical_fluorescence:"The test used fluorescence recordings from seven fish.",
    landmark_motion:"Cameras tracked points on animals. One test used 13 recordings to predict movement 120 milliseconds ahead. A separate test used one locust recording to predict movement 200 milliseconds ahead. Neither test measured accuracy for a human wrist.",
    human_touch_afferent:"The fingertip test used recordings from three people outside training."
  };
  el("recordings").textContent=recordings[task];
  // A Demo file can be opened with the Touch study weights. Follow the loaded model.
  const touch=Boolean(catalog.tasks.human_touch_afferent);
  let note="In the extracted folder, open joint_alpha/README.md. Find this task under “What held recordings showed” and read the Joint column.";
  if (touch) note=task==="human_touch_afferent"
    ? "In the extracted folder, open joint_alpha/touch/README.md for the fingertip test."
    : "In the extracted folder, open joint_alpha/touch/study.json. Under old_tasks, find "+task+". Read candidate for the Touch study result.";
  el("evidence").textContent=note;
  el("study").hidden=false;
}
function clearForecast() {
  el("output").replaceChildren();
  el("study").hidden=true;
}
function checkForecast(result) {
  if (result.task!==task || result.checkpoint_sha256!==catalog.checkpoint_sha256)
    throw Error("The reported model identity changed. Reopen the demo.");
}
function displayForecast(result) {
  const values=result.prediction[0];
  const table = document.createElement("table");
  const head=table.createTHead().insertRow();
  for (const text of ["Target","Forecast","Unit"]) {
    const th=document.createElement("th");th.textContent=text;th.scope="col";head.append(th);
  }
  const body=table.createTBody();
  const indices=values.map((_,i)=>i);
  if(isRank()) indices.sort((a,b)=>values[b]-values[a] || a-b);
  for (const i of indices) {
    const tr=body.insertRow(), target=document.createElement("th");
    target.scope="row";target.textContent=isRank()?"Candidate "+(i+1)+(record.valid && !record.valid[0][i]?" (excluded)":""):label(row().schema.outputs[i]);tr.append(target);
    tr.insertCell().textContent=Number(values[i]).toLocaleString(undefined,{maximumSignificantDigits:6});
    tr.insertCell().textContent=isRank()?"probability":row().schema.output_units[i];
  }
  const source=document.createElement("p"), note=document.createElement("p");
  source.id="forecast-source";
  source.textContent=el("source").textContent;
  note.textContent="These are model estimates. The demo has no later measurement to check them against.";
  const wrap=document.createElement("div");
  wrap.className="forecast-table";
  wrap.setAttribute("role","region");
  wrap.setAttribute("aria-label","Forecast table");
  wrap.tabIndex=0;
  // Keep row and column associations when enlarged text makes each row stack.
  table.setAttribute("role","table");
  for (const group of [table.tHead,body]) {
    group.setAttribute("role","rowgroup");
    for (const tr of group.rows) {
      tr.setAttribute("role","row");
      for (const cell of tr.cells) {
        cell.setAttribute("role",group===table.tHead ? "columnheader" : cell.cellIndex===0 ? "rowheader" : "cell");
      }
    }
  }
  wrap.append(table);
  el("output").replaceChildren(source,note,wrap);
  showStudy();
}
async function forecast() {
  const version=++serial;
  const payload=JSON.stringify(record);
  clearForecast();tell("Computing forecast…");
  try {
    const result = await api("/api/forecast",{method:"POST",headers:{"Content-Type":"application/json"},body:payload});
    if(version!==serial) return;
    checkForecast(result);
    displayForecast(result);tell("Forecast ready.");
  } catch(error){if(version===serial)tell(error.message,true);}
}
function resetCase() {
  clearInputIntent();
  el("run").disabled=false;
  task=el("task").value;
  record=copy(row().example);
  inputName=null;edited=false;el("upload").value="";
  el("task-note").textContent=row().description.input;
  el("horizon").textContent=row().description.horizon;
  el("forecast-note").textContent=row().description.forecast;
  el("missing-hint").textContent=task==="human_touch_afferent" ? "Provide all five readings in every 20 ms bin." : "A null channel value represents a missing reading.";
  describeInput();initializeControls();forecast();
}
const incompleteReading = "Enter a complete number.";
const inputChanged = "Input changed. Run the forecast again.";
const readingCorrection = "Correct the reading first.";
function dirty() {
  clearInputIntent();
  ++serial;edited=true;describeInput();clearForecast();tell(el("value").validity.badInput ? incompleteReading : inputChanged);
}
el("task").addEventListener("change",resetCase);
el("reset").addEventListener("click",resetCase);
el("run").addEventListener("click",forecast);
for(const id of ["candidate","channel","step"]) el(id).addEventListener("change",() => {
  el("run").disabled=false;showSeries();
  if (!el("value").validity.badInput) {
    if (el("status").textContent===incompleteReading) tell(inputChanged);
    if (inputIntent && el("intent-result").textContent===readingCorrection) clearInputIntent();
  }
});
el("value").addEventListener("input",() => {
  const field=el("value");
  if (field.validity.badInput) {dirty();el("run").disabled=true;syncSave();return;}
  el("run").disabled=false;
  const value=field.value===""?null:Number(field.value);
  series()[Number(el("step").value)][Number(el("channel").value)]=value;
  dirty();showSeries(true);
});
el("upload").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  e.target.value="";
  const version=++serial;
  clearForecast();tell("Checking the input file…");
  try {
    if(file.size>2_000_000)throw Error("Choose one input under 2 MB.");
    const text=await file.text();
    if(version!==serial)return;
    const input=JSON.parse(text,(_,v)=>{
      if(typeof v==="number" && !Number.isFinite(v))throw Error("Use finite numbers for readings.");
      return v;
    });
    if(input?.task!==task || !Array.isArray(input.X) || input.X.length!==1)throw Error("Choose one input for the selected task.");
    const result=await api("/api/forecast",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(input)});
    if(version!==serial)return;
    checkForecast(result);
    clearInputIntent();
    record=input;inputName=file.name;edited=false;el("run").disabled=false;
    describeInput();initializeControls();displayForecast(result);tell("Forecast ready.");
  }catch(error){if(version===serial)tell(error.message+" The input was kept.",true);}
});
el("save").addEventListener("click",()=>{
  if (!syncSave()) return;
  const a=document.createElement("a"), url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+"\n"],{type:"application/json"}));
  a.href=url;a.download=task+"-input.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
let inputIntent=false;
function replaceIntent(...nodes) {
  const box=el("intent-result"), hadFocus=box.contains(document.activeElement);
  box.replaceChildren(...nodes);
  if(hadFocus)el("task").focus();
}
function clearInputIntent() {
  if(inputIntent){inputIntent=false;replaceIntent();}
}
function sayIntent(message, forInput=false) {
  inputIntent=forInput;
  const p=document.createElement("p");p.textContent=message;replaceIntent(p);
}
function proposeTask(id) {
  if (!catalog.tasks[id]) {sayIntent("This checkpoint does not include that task.");return;}
  const title=catalog.tasks[id].description.title;
  if (task===id) {
    if(el("run").disabled){sayIntent(readingCorrection,true);return;}
    sayIntent(title+" · Forecasting from the current input history.",true);forecast();return;
  }
  sayIntent(title+" changes the forecast target. Loading its invented example will replace the current input.",true);
  const accept=document.createElement("button"),cancel=document.createElement("button");
  accept.textContent="Load invented example and forecast";cancel.textContent="Keep current input";
  accept.onclick=()=>{el("task").value=id;resetCase();sayIntent(title+" · Invented input loaded.",true);};
  cancel.onclick=()=>sayIntent("Current task and input kept.",true);
  el("intent-result").append(accept,cancel);
}
function handleIntent(intent) {
  if(intent.kind==="forecast"){proposeTask(intent.task);return;}
  if(intent.kind==="game_goal"){
    if(!catalog.game_mounted){sayIntent(intent.label+" is a simulation goal. Open the demo with a compatible local game to try it.");return;}
    sayIntent(intent.label+" is a simulation goal. Open it in the local game and confirm it there.");
    const link=document.createElement("a");
    link.href="/game/?"+new URLSearchParams({effector:intent.effector,goal:intent.goal});
    link.textContent="Open proposed goal in game";el("intent-result").append(link);return;
  }
  sayIntent(intent.message);
  for(const id of intent.choices||[]){
    if (!catalog.tasks[id]) continue;
    const button=document.createElement("button");button.textContent=catalog.tasks[id].description.title;
    button.onclick=()=>proposeTask(id);el("intent-result").append(button);
  }
 }
el("outcome-form").addEventListener("submit",event=>{
  event.preventDefault();handleIntent(globalThis.NeuroOutcome.parseOutcome(el("outcome-text").value));
});
el("proposal-form").addEventListener("submit",event=>{
  event.preventDefault();
  try {handleIntent(globalThis.NeuroOutcome.validateProposal(JSON.parse(el("proposal").value)));}
  catch {sayIntent("Paste one JSON proposal with the supported task or game goal.");}
});
(async()=>{
  // The downloaded page has no API until the platform launcher starts Python.
  if (location.protocol === "file:") {
    el("file-links").hidden=false;
    return;
  }
  try{
    tell("Loading the checkpoint…");
    catalog=await api("/api/tasks");el("digest").textContent=catalog.checkpoint_sha256;
    el("replay-note").textContent=catalog.tasks.human_touch_afferent
      ? "In Touch study, choose the same task before loading your file. Or open a terminal in the extracted folder and enter python predict.py --touch followed by the file path, even for a Demo input. If you use --checkpoint instead of --touch, match the fingerprint under “Which weights ran this forecast?”"
      : "In Demo, choose the same task before loading your file. Or open a terminal in the extracted folder and enter python predict.py followed by the file path. If you use --checkpoint, match the fingerprint under “Which weights ran this forecast?”";
    for (const [key,spec] of Object.entries(catalog.tasks)) el("task").add(new Option(spec.description.title,key));
    if (catalog.initial_task && catalog.tasks[catalog.initial_task]) {
      el("task").value=catalog.initial_task;
      document.title=catalog.model;
      document.querySelector("h1 span").textContent="Touch study";
      el("outcome-text").placeholder="How many spikes will the touch nerve send?";
    }
    el("work").hidden=false;resetCase();
    el("setup").hidden=true;
  }catch(error){tell(error.message,true);}
})();
