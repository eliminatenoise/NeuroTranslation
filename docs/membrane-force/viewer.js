"use strict";
const $=id=>document.getElementById(id);
const grouped=new Map(), scripts=new Map(), query=new URLSearchParams(location.hash.slice(1));
const setScene=mountAssembly($("scene"));
let design, height=20, pressure=3000, rows=[], line, selected=0, xRange=null, graphBitmap=null;
const count=n=>n.toLocaleString("en-US");
const fixed=n=>n.toFixed(2)+" N";
const pressureText=p=>(p/1000).toFixed(3)+" kPa";
function registerMembraneRows(id,encoded){grouped.set(id,decodeMeasurements(encoded));}
function load(id) {
  if(grouped.has(id))return Promise.resolve();
  if(!scripts.has(id))scripts.set(id,new Promise((resolve,reject)=>{
    const script=document.createElement("script");
    script.src="data/"+membraneModels[id-1].file;
    script.onload=()=>grouped.has(id)?resolve():reject(new Error("Missing design data"));
    script.onerror=()=>reject(new Error("Could not open the design file"));document.head.appendChild(script);
  }));
  return scripts.get(id);
}
function nearest(sorted,target) {
  let l=0,r=sorted.length-1;
  while(l<r){const m=Math.floor((l+r)/2);if(sorted[m].p<target)l=m+1;else r=m;}
  return (l>0&&Math.abs(sorted[l-1].p-target)<Math.abs(sorted[l].p-target)) ? l-1 : l;
}
function linkState() {
  const hash=new URLSearchParams({design:String(design.id),height:String(height),row:String(rows[selected].id)}).toString();
  for(const el of document.querySelectorAll("nav a"))el.hash=hash;
}
function chooseRow(index) {
  selected=Math.min(rows.length-1,Math.max(0,index));const row=rows[selected];
  pressure=row.p;
  $("pressure").value=selected;$("pressure-value").value=pressureText(pressure);
  $("pressure").setAttribute("aria-valuetext",pressureText(pressure)+", observation "+row.id);
  $("observation").textContent="Source row "+count(row.id)+" · "+count(rows.length)+" observations at "+height+" mm";
  const {curve,blend}=predictForce(line,design.alpha,row);
  $("measured").textContent=fixed(row.force);$("curve").textContent=fixed(curve);
  $("simulation").textContent=Number.isFinite(row.sim)?fixed(row.sim):"Unavailable";$("blend").textContent=fixed(blend);
  let reason="Outside the supported pressure and height range. The blend uses the curve.";
  if(Number.isFinite(row.sim))reason="Simulation contributes "+(100*design.alpha).toFixed(1)+"% to this blend.";
  else if(design.coverage==="ambiguous simulation geometry label")reason="Two simulator entries carry this design label. The blend uses the curve.";
  else if(design.simulated===0)reason="No matching simulation for this design. The blend uses the curve.";
  $("coverage").textContent=reason+" Simulation covers "+count(design.simulated)+" of "+count(design.rows)+" measured states for this design.";
  const graphNote="Each point is a source observation at "+height+" mm. The vertical line marks "+pressureText(pressure)+".";
  $("plot-caption").textContent=graphNote;
  linkState();setScene({design,height,row});drawPlot(false);
}
function selectHeight(request, requestedRow) {
  const groups=grouped.get(design.id),values=Array.from(groups.keys()).sort((a,b)=>a-b);
  height=values.reduce((best,n)=>Math.abs(n-request)<Math.abs(best-request)?n:best,values[0]);
  $("height").replaceChildren(...values.map(n=>new Option(n+" mm",n)));$("height").value=height;
  rows=groups.get(height);line=pressureLine(design,height);graphBitmap=null;
  const min=rows[0].p,max=rows[rows.length-1].p;
  $("pressure").max=rows.length-1;$("pmin").textContent=pressureText(min);$("pmax").textContent=pressureText(max);
  const forced=requestedRow==null?-1:rows.findIndex(r=>r.id===requestedRow);
  chooseRow(forced>=0?forced:nearest(rows,pressure));
}
let ticket=0;
async function selectDesign(id,requestedHeight,requestedRow) {
  const own=++ticket;document.body.dataset.ready="0";
  $("load-error").hidden=true;$("height").disabled=$("pressure").disabled=true;
  $("results").setAttribute("aria-busy","true");$("design").value=id;
  try{
    await load(id);if(own!==ticket)return;
    design=membraneModels[id-1];const [t,r,r1,w1,r2,w2]=design.dimensions_mm;
    $("design-title").textContent="Design "+String(id).padStart(2,"0");
    const ringInfo=[r1&&r1+" ± "+w1,r2&&r2+" ± "+w2].filter(Boolean).join(" and ");
    $("dimensions").textContent=t+" mm thick · "+r+" mm contact radius. "+(ringInfo?"Ring radii "+ringInfo+" mm (centre ± half-width).":"Plain membrane with a reinforced centre.");
    selectHeight(requestedHeight,requestedRow);
    $("height").disabled=$("pressure").disabled=false;document.body.dataset.ready="1";
  }catch(error){
    if(own!==ticket)return;
    // Prevent stale measurements from looking like results for the new selection.
    if(design)$("design").value=design.id;
    $("height").disabled=$("pressure").disabled=!design;
    $("load-error").textContent="Could not load this membrane. Keep the data folder beside index.html and reload.";
    $("load-error").hidden=false;
  }finally{if(own===ticket)$("results").removeAttribute("aria-busy");}
}
function drawPlot(rebuild) {
  if(!rows.length)return;
  const canvas=$("graph"), surface=sizeCanvas(canvas);
  if (!surface) return;
  const {ctx,width:w,height:h}=surface;
  const left=48,right=w-15,top=18,bottom=h-32;
  if(!graphBitmap||rebuild) {
    const p0=rows[0].p,p1=rows[rows.length-1].p;
    let f0=0,f1=0;
    const curve=rows.map(r=>predictForce(line,design.alpha,r).blend);
    rows.forEach((r,i)=>{f0=Math.min(f0,r.force,curve[i]);f1=Math.max(f1,r.force,curve[i]);});
    const step=Math.max(.5,Math.ceil((f1-f0)/4));
    const low=Math.floor(f0/step)*step,high=Math.ceil(f1/step)*step || 1;
    const px=p=>left+(p-p0)/(p1-p0||1)*(right-left);
    const py=f=>bottom-(f-low)/(high-low||1)*(bottom-top);
    xRange={p0,p1,left,right,px,py};
    ctx.fillStyle="#fff";ctx.fillRect(0,0,w,h);
    ctx.font="11px system-ui,sans-serif";ctx.fillStyle="#405761";ctx.fillText("N",10,12);
    for(let f=low;f<=high+.00001;f+=step){
      const y=py(f);ctx.strokeStyle="#dce4e2";ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();
      ctx.fillStyle="#36505a";ctx.textAlign="right";ctx.fillText(String(f),left-7,y+4);
    }
    for(let i=0;i<=4;i++){
      const p=p0+(p1-p0)*i/4;ctx.textAlign=i===0?"left":i===4?"right":"center";
      ctx.fillText((p/1000).toFixed(2),px(p),bottom+15);
    }
    ctx.textAlign="right";ctx.fillText("kPa",right,h-3);ctx.textAlign="left";
    ctx.fillStyle="#087e7460";rows.forEach(r=>ctx.fillRect(px(r.p)-1,py(r.force)-1,2,2));
    ctx.fillStyle="#aa580b99";rows.forEach((r,i)=>ctx.fillRect(px(r.p)-.8,py(curve[i])-.8,1.6,1.6));
    graphBitmap=document.createElement("canvas");graphBitmap.width=canvas.width;graphBitmap.height=canvas.height;
    graphBitmap.getContext("2d").drawImage(canvas,0,0);
  }else ctx.drawImage(graphBitmap,0,0,w,h);
  const row=rows[selected],{px,py}=xRange,x=px(row.p),blend=predictForce(line,design.alpha,row).blend;
  ctx.strokeStyle="#1d3d4d";ctx.lineWidth=1;ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bottom);ctx.stroke();ctx.setLineDash([]);
  ctx.beginPath();ctx.arc(x,py(row.force),4,0,2*Math.PI);ctx.fillStyle="#067b6f";ctx.fill();ctx.strokeStyle="white";ctx.stroke();
  ctx.save();ctx.translate(x,py(blend));ctx.rotate(Math.PI/4);ctx.fillStyle="#ab5007";ctx.fillRect(-3,-3,6,6);ctx.strokeStyle="white";ctx.strokeRect(-3,-3,6,6);ctx.restore();
}
$("graph").addEventListener("click",e=>{
  if(!xRange)return;const {p0,p1,left,right}=xRange;
  chooseRow(nearest(rows,p0+(p1-p0)*(e.clientX-$("graph").getBoundingClientRect().left-left)/(right-left)));
});
new ResizeObserver(()=>drawPlot(true)).observe($("graph"));
$("design").replaceChildren(...membraneModels.map(d=>new Option("Design "+String(d.id).padStart(2,"0")+" · "+d.dimensions_mm[0]+" mm · "+d.rings+" rings",d.id)));
$("design").onchange=()=>selectDesign(Number($("design").value),height);
$("height").onchange=()=>selectHeight(Number($("height").value));
$("pressure").oninput=()=>chooseRow(Number($("pressure").value));
if(location.protocol==="file:"){$("download").hidden=true;$("offline").hidden=false;}
const requested=Number(query.get("design"));const start=Number.isInteger(requested)&&requested>=1&&requested<=22?requested:2;
selectDesign(start,query.has("height")?Number(query.get("height")):20,query.has("row")?Number(query.get("row")):null);
