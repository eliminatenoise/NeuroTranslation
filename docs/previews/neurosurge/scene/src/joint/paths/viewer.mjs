import {loadPathModel,predictPath,accumulate} from './trajectory.mjs';
const id=k=>document.getElementById(k);
const el=Object.fromEntries(['record','joint','method','time','lead','reset','clock','distance','interval','endpoint','play','scene','scope','status'].map(k=>[k,id(k)]));
const distance=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const delta=(a,b)=>a.map((v,i)=>v-b[i]);
const edges=[[0,1],[0,2],[2,4],[1,3],[3,5],[0,6],[1,7],[6,7],[6,8],[8,10],[7,9],[9,11]];
let yaw=-.55,pitch=.20,drag=null,timer=null;
function resetView(){yaw=-.55;pitch=.20;}

function paths(w,x,limb,method) {
  if(method==='model')return predictPath(w,x,limb);
  if(method==='hold')return Array.from({length:3},()=>[0,0,0]);
  if(method==='velocity'){
    const v=[0,1,2].map(k=>x.slice(-3).reduce((sum,row)=>sum+row[k],0)*2.5/3);
    return [v,v,v];
  }
  const offset=Math.floor(limb/2)*24;
  return [0,1,2].map(h=>[0,1,2].map(k=>x.reduce((sum,row,i)=>sum+row[k]*w.ridge[offset+h*8+i],0)));
}

export function drawPath(canvas,body,past,forecast,observed,lead,span) {
  const dpr=Math.min(2,window.devicePixelRatio||1),width=Math.max(1,canvas.clientWidth),height=Math.max(1,canvas.clientHeight);
  if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)){
    canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
  }
  const ctx=canvas.getContext('2d');if(!ctx)return false;
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
  const scale=.80*Math.min(width,height)/Math.max(1,span);
  const project=([x,y,z])=>{
    const u=Math.cos(yaw)*x-Math.sin(yaw)*y,depth=Math.sin(yaw)*x+Math.cos(yaw)*y;
    return [width/2+scale*u,height/2-scale*(Math.cos(pitch)*z+Math.sin(pitch)*depth)];
  };
  function line(points,color,weight,dash=[]){
    if(points.length<2)return;
    ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=weight;ctx.setLineDash(dash);ctx.moveTo(...project(points[0]));
    for(const p of points.slice(1))ctx.lineTo(...project(p));ctx.stroke();ctx.setLineDash([]);
  }
  function dot(p,color,r){
    ctx.beginPath();ctx.arc(...project(p),r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
  }
  if(body.length){for(const [a,b] of edges)line([body[a],body[b]],'#81918d',2.1);for(const p of body)dot(p,'#5c6f6b',2.4);}
  const origin=past.at(-1);line(past,'#16649a',3);
  const real=observed.slice(0,lead+1),expected=forecast.slice(0,lead+1);
  line([origin,...real],'#086d48',3);line([origin,...expected],'#9c5415',2.8,[5,4]);
  for(const p of real)dot(p,'#086d48',3.7);
  for(const p of expected){const [px,py]=project(p);ctx.strokeStyle='#9c5415';ctx.lineWidth=2;ctx.strokeRect(px-3.5,py-3.5,7,7);}
  dot(origin,'#20323b',3);
  const unit=span>=600?100:span>=120?25:10;
  ctx.strokeStyle='#344b48';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(16,height-20);ctx.lineTo(16+unit*scale,height-20);ctx.stroke();
  ctx.fillStyle='#263a3a';ctx.font='13px system-ui,sans-serif';ctx.fillText(unit+' mm',16,height-29);
  return true;
}

async function start(){
  const [w,response]=await Promise.all([loadPathModel(),fetch(new URL('examples.json',import.meta.url))]);
  if(!response.ok)throw Error('The movement recordings could not open.');
  const data=await response.json();
  data.recordings.forEach((r,i)=>el.record.add(new Option(r.name,String(i))));
  el.record.value=String(data.recordings.findIndex(r=>r.type==='cmu'));
  let current,cache=new Map();
  function stop(){clearInterval(timer);timer=null;el.play.textContent='Play';}
  function draw(){
    const index=Number(el.time.value),selected=Number(el.joint.value),slot=current.joints.indexOf(selected);
    const sample=current.samples[index],past=sample.history[slot],observed=sample.later[slot],origin=past.at(-1);
    const key=index+'/'+slot+'/'+el.method.value;
    if(!cache.has(key))cache.set(key,paths(w,past.slice(1).map((p,i)=>delta(p,past[i])),selected,el.method.value));
    const increments=cache.get(key),forecast=accumulate(origin,increments),h=Number(el.lead.value);
    const realChange=delta(observed[h],h?observed[h-1]:origin);
    const fmt=v=>v.toFixed(1)+' mm';
    const revealed=id('reveal').checked;
    el.distance.textContent=revealed?fmt(Math.hypot(...realChange)):'Hidden';
    el.interval.textContent=revealed?fmt(distance(realChange,increments[h])):'Hidden';
    el.endpoint.textContent=revealed?fmt(distance(observed[h],forecast[h])):'Hidden';
    id('later-key').hidden=!revealed;
    el.clock.textContent=sample.t.toFixed(2)+' s · '+(index+1)+' of '+current.samples.length;
    const ok=drawPath(el.scene,sample.body,past,forecast,revealed?observed:[],h,current.span);
    el.status.textContent=ok?'':'The 3D view is unavailable. Select Show later measurements to read the numerical comparison.';
    document.body.dataset.frame=String(index);
  }
  function select(){
    stop();cache=new Map();current=data.recordings[Number(el.record.value)];el.joint.replaceChildren();
    current.joints.forEach(j=>el.joint.add(new Option(data.names[j],String(j))));
    el.joint.value=String(current.joints.includes(1)?1:current.joints[0]);
    el.time.max=String(current.samples.length-1);el.time.value='0';resetView();
    el.scope.textContent=current.type==='cmu'?'The grey figure shows twelve measured marker sites from a CMU motion-capture recording. The frame of reference stays fixed as time advances.':
      'This grasp recording contains one wrist sensor. Each path begins at the wrist position at the forecast time, in the laboratory coordinate frame.';
    draw();
  }
  el.record.onchange=select;for(const k of ['joint','lead','method'])el[k].onchange=draw;
  id('reveal').onchange=draw;
  el.time.oninput=()=>{stop();draw();};el.reset.onclick=()=>{resetView();draw();};
  el.play.onclick=()=>{if(timer){stop();return;}if(el.time.value===el.time.max)el.time.value='0';draw();el.play.textContent='Pause';
    timer=setInterval(()=>{if(el.time.value===el.time.max){stop();return;}el.time.value=String(+el.time.value+1);draw();},400);};
  el.scene.onpointerdown=e=>{drag=[e.clientX,e.clientY];el.scene.setPointerCapture(e.pointerId);};
  el.scene.onpointermove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.012;pitch=Math.max(-1.4,Math.min(1.4,pitch+(e.clientY-drag[1])*.01));drag=[e.clientX,e.clientY];draw();};
  el.scene.onpointerup=el.scene.onpointercancel=el.scene.onlostpointercapture=()=>{drag=null;};
  el.scene.onkeydown=e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();
    if(e.key==='ArrowLeft')yaw-=.14;if(e.key==='ArrowRight')yaw+=.14;
    if(e.key==='ArrowUp')pitch=Math.min(1.4,pitch+.12);if(e.key==='ArrowDown')pitch=Math.max(-1.4,pitch-.12);draw();};
  window.addEventListener('resize',draw);document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  select();document.body.dataset.ready='1';
}
start().catch(e=>{el.status.textContent=e.message;});
