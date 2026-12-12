"use strict";
function startViewer(wristModel) {
const byId = id => document.getElementById(id);
const examples = {
  reach: Array.from({length:11}, (_,i) => [i*4,i*1.5]),
  turn: Array.from({length:11}, (_,i) => [i <= 6 ? i*4 : 24+(i-6)*2,i <= 6 ? i : 6+(i-6)*4]),
  slow: Array.from({length:11}, (_,i) => [i*(20-i)*0.45,i*(20-i)*0.12])
};
let path = examples.reach;
let customPath;
let estimate;
function draw() {
  const canvas = byId("plot"), ctx = canvas.getContext("2d");
  if (!ctx) return;
  const {width:w,height:h} = canvas.getBoundingClientRect();
  const dpr=window.devicePixelRatio || 1;
  canvas.width=Math.round(w*dpr); canvas.height=Math.round(h*dpr);
  // Resizing clears the previous plot. Wait for space inside the chart margins.
  if (w<=48 || h<=50) return;
  ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
  // Keep both axes at the same physical scale. Use every circle method for the
  // bounds so a method switch never appears to move the plotted wrist.
  const origin=path[10];
  const relative=path.map(p=>[p[0]-origin[0],p[1]-origin[1]]);
  const [ex,ey]=estimate.displacement;
  const maxRadius=Math.max(...wristModel.methods.map(name=>wristModel.forecast(path,name).radius));
  const xs=relative.map(p=>p[0]), ys=relative.map(p=>p[1]);
  const xmin=Math.min(...xs,ex-maxRadius), xmax=Math.max(...xs,ex+maxRadius);
  const ymin=Math.min(...ys,ey-maxRadius), ymax=Math.max(...ys,ey+maxRadius);
  const k=Math.min((w-48)/Math.max(1,xmax-xmin),(h-50)/Math.max(1,ymax-ymin));
  const xPos=x=>24+(w-48-(xmax-xmin)*k)/2+(x-xmin)*k;
  const yPos=y=>h-25-(h-50-(ymax-ymin)*k)/2-(y-ymin)*k;
  const x=xPos(ex),y=yPos(ey);
  ctx.lineWidth=1.5;ctx.strokeStyle="#aa511f";ctx.fillStyle="rgba(181,91,42,.085)";ctx.setLineDash([5,4]);ctx.beginPath();
  ctx.arc(x,y,estimate.radius*k,0,2*Math.PI);ctx.fill();ctx.stroke();ctx.setLineDash([]);
  ctx.strokeStyle="#215b4e";ctx.fillStyle="#215b4e";ctx.lineWidth=2.5;ctx.beginPath();
  relative.forEach(([a,b],i)=>i?ctx.lineTo(xPos(a),yPos(b)):ctx.moveTo(xPos(a),yPos(b)));ctx.stroke();
  relative.forEach(([a,b],i)=>{ctx.beginPath();ctx.arc(xPos(a),yPos(b),i===10?4.8:2.6,0,2*Math.PI);ctx.fill();});
  ctx.strokeStyle="#8b3414";ctx.beginPath();ctx.moveTo(x-7,y);ctx.lineTo(x+7,y);ctx.moveTo(x,y-7);ctx.lineTo(x,y+7);ctx.stroke();
  const scaleUnits=10**Math.floor(Math.log10((w/4)/k));
  ctx.strokeStyle="#48584b";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(10,h-10);ctx.lineTo(10+scaleUnits*k,h-10);ctx.stroke();
  ctx.font="12px system-ui,sans-serif";ctx.fillStyle="#48584b";ctx.fillText(scaleUnits+" mm",10,h-15);
}
function update() {
  estimate=wristModel.forecast(path,byId("estimate").value);
  byId("position").textContent=estimate.endpoint.map(x=>x.toFixed(2).replace(/^-0\.00$/,"0.00")).join(", ")+" mm";
  byId("radius").textContent=estimate.radius.toFixed(2)+" mm";
  const select=byId("path");
  byId("plot-title").textContent=select.selectedOptions[0].textContent;
  for (const row of document.querySelectorAll("#observed [data-method]")) {
    const hide = row.dataset.method !== byId("estimate").value;
    if (row.hidden !== hide) row.hidden = hide;
  }
  draw();
}
const coordinates=byId("coordinates"), message=byId("message"), sample=byId("sample");
coordinates.setAttribute("aria-describedby","message");
byId("plot").setAttribute("aria-describedby","plot-title sample legend numbers");
let plottedText;
function feedback(error="") {
  const entered=byId("path").value==="custom", edited=coordinates.value!==plottedText;
  const source=entered?"Entered path":"Invented path";
  const label=source+(error?" · Invalid edits not plotted":edited?" · Edits not plotted":"");
  const note=error?error+" The plot still uses the previous positions.":
    edited?"Choose “Plot these positions” to apply your edits.":
    entered?"Showing the entered positions.":"";
  if (sample.textContent!==label) sample.textContent=label;
  if (message.textContent!==note) message.textContent=note;
  if (error) coordinates.setAttribute("aria-invalid","true");
  else coordinates.removeAttribute("aria-invalid");
}
function populate(keepText=false){
  plottedText=path.map(p=>p.join(", ")).join("\n");
  if (!keepText) coordinates.value=plottedText;
  else if (coordinates.value!==plottedText) byId("editor").open=true;
  feedback();
}
coordinates.addEventListener("input",()=>feedback());
byId("path").addEventListener("change",e=>{path=e.target.value==="custom"?customPath:examples[e.target.value];populate();update();});
byId("estimate").addEventListener("change",update);
byId("apply").addEventListener("click",()=>{
  const candidate=coordinates.value.trim().split(/\r?\n/).map(line=>line.trim().split(/\s*,\s*|\s+/).map(cell=>cell.length?Number(cell):NaN));
  try {
    for(const method of wristModel.methods)wristModel.forecast(candidate,method);
  } catch(error) {
    feedback(error.message);
    // Reveal a clipped response once, leaving room for the Plot button's focus ring.
    const view=window.visualViewport, height=view?.height ?? window.innerHeight;
    if (height>0) {
      const top=view?.offsetTop ?? 0;
      const hidden=message.getBoundingClientRect().bottom-top-height;
      const room=Math.floor(byId("apply").getBoundingClientRect().top-top-8);
      if (hidden>0 && room>0) window.scrollBy({top:Math.min(Math.ceil(hidden)+8,room),behavior:"instant"});
    }
    return;
  }
  customPath=candidate;path=customPath;byId("path").querySelector('[value="custom"]').hidden=false;byId("path").value="custom";
  plottedText=coordinates.value;
  update();feedback();
});
// A new document can recover form values without recovering the accepted path.
// A restored draft still needs Plot. Leave a cached, live document alone.
function restoreControls(first=false){
  const choice=byId("path");
  if (!examples[choice.value]) choice.value="reach";
  path=examples[choice.value];
  populate(!first || coordinates.value!=="");
  update();
}
restoreControls(true);
const initialMethod=byId("estimate").value;
window.addEventListener("pageshow",event=>{
  if (event.persisted) return;
  // Native form restoration can finish later in the history traversal.
  requestAnimationFrame(()=>{
    if (customPath || coordinates.hasAttribute("aria-invalid")) return;
    if (path!==examples[byId("path").value] || initialMethod!==byId("estimate").value ||
        coordinates.value!==plottedText) restoreControls();
  });
},{once:true});
if(typeof ResizeObserver==="function")new ResizeObserver(draw).observe(byId("plot"));else window.addEventListener("resize",draw);

}
try {
  startViewer(createWristForecast(wristForecastWeights));
  for (const id of ["path","estimate","coordinates","apply"]) document.getElementById(id).disabled = false;
  document.getElementById("startup").textContent = "";
} catch (error) {
  for (const id of ["path","estimate","coordinates","apply"]) document.getElementById(id).disabled = true;
  document.getElementById("position").textContent = document.getElementById("radius").textContent = "Unavailable";
  document.getElementById("startup").textContent = "The forecast could not load. Open the complete extracted folder or reload the page. The study guides are still available.";
}
