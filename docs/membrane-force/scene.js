/* Orthographic drawing in the source's millimetres. The membrane stays flat. */
function sizeCanvas(canvas) {
  const width=canvas.clientWidth, height=canvas.clientHeight, density=window.devicePixelRatio || 1;
  if (!width || !height) return null;
  if (canvas.width !== Math.round(width*density) || canvas.height !== Math.round(height*density)) {
    canvas.width=Math.round(width*density);
    canvas.height=Math.round(height*density);
  }
  const ctx=canvas.getContext("2d");
  ctx.setTransform(canvas.width/width,0,0,canvas.height/height,0,0);
  ctx.clearRect(0,0,width,height);
  return {ctx,width,height};
}

function mountAssembly(canvas) {
  let yaw=0.62, pitch=0.58, zoom=1, panX=0, panY=0, mode="rotate";
  let scene=null, frame=0, inView=true, light=0.42;
  const points=new Map(), tau=2*Math.PI;
  const clamp=(x,lo,hi)=>Math.min(hi,Math.max(lo,x));
  function request() {
    if (!frame) frame=requestAnimationFrame(()=>{frame=0; draw();});
  }
  function reset() {
    yaw=.62; pitch=.58; zoom=1; panX=0; panY=0;
    request();
  }
  function draw() {
    if (!scene) return;
    const {design,height:h,row}=scene;
    const surface=sizeCanvas(canvas);
    if (!surface) return;
    const {ctx,width:w,height:v}=surface;
    const scale=Math.min(w/204,v/134)*zoom;
    const cy=Math.cos(yaw), sy=Math.sin(yaw), sp=Math.sin(pitch), cp=Math.cos(pitch);
    function project(x,y,z) {
      return [w*.48+panX+(cy*x-sy*y)*scale, v*.62+panY+((sy*x+cy*y)*sp-z*cp)*scale];
    }
    function point(r,a,z) { return project(r*Math.cos(a),r*Math.sin(a),z); }
    function path(coords, closed=false) {
      ctx.beginPath();coords.forEach(([x,y],i)=>i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));if (closed)ctx.closePath();
    }
    function line(coords,colour,size=1,dash=[]) {
      path(coords); ctx.strokeStyle=colour;ctx.lineWidth=size;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);
    }
    function circle(r,z,count=96) {return Array.from({length:count+1},(_,i)=>point(r,i*tau/count,z));}
    function face(outline,fill,stroke) {
      path(outline,true);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke();}
    }
    function band(inner,outer,z,fill) {
      ctx.beginPath();
      for(const [radius,direction] of [[outer,1],[inner,-1]]) {
        if(!radius)continue;
        const coords=circle(radius,z);if(direction<0)coords.reverse();
        coords.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();
      }
      ctx.fillStyle=fill;ctx.fill("evenodd");
    }
    const [t,contact,r1,w1,r2,w2]=design.dimensions_mm;
    for(let g=-80;g<=80;g+=20) {
      line([project(-85,g,-6),project(85,g,-6)],"#adc1c028",.7);
      line([project(g,-85,-6),project(g,85,-6)],"#adc1c028",.7);
    }
    const baseTop=circle(70,0), baseBottom=circle(70,-t);
    face(baseBottom,"#315966","#69939c");
    for(let i=0;i<96;i++) {
      const a=(i+.5)*tau/96;
      if(Math.sin(a+yaw)>0) face([baseTop[i],baseTop[i+1],baseBottom[i+1],baseBottom[i]],"#55818a");
    }
    const fill=ctx.createLinearGradient(w*(.1+light*.1),v*.48,w*.86,v*.85);
    fill.addColorStop(0,"#77b2b9");fill.addColorStop(.36,"#b4d0ce");fill.addColorStop(1,"#527f8c");
    face(baseTop,fill,"#c4e3df");
    const cloth=ctx.createLinearGradient(w*.14,v*.36,w*.8,v*.9);
    cloth.addColorStop(0,"#c79e62");cloth.addColorStop(.48,"#f4cf8e");cloth.addColorStop(1,"#976f43");
    function reinforcement(inner,outer) {
      band(inner,outer,.08,cloth);
      line(circle(outer,.09),"#735938",.9);
      if(inner>0)line(circle(inner,.09),"#735938",.8);
      // Woven rings and contact patch are drawn on the undeformed dimensions.
      for(let r=inner+1.6;r<outer;r+=2.4) line(circle(r,.11),"#6a583d70",.6);
      for(let k=0;k<120;k++) {
        const a=k*tau/120;
        line([point(inner,a,.12),point(outer,a+.014,.12)],"#7155334d",.5);
      }
    }
    reinforcement(0,contact);
    if(r1)reinforcement(r1-w1,r1+w1);
    if(r2)reinforcement(r2-w2,r2+w2);
    // Show a radius in a fixed material direction, which also makes yaw visible.
    const origin=project(0,0,.2), rim=project(70,0,.2);
    line([origin,rim],"#21434e",1.25,[3,3]);
    ctx.beginPath();ctx.arc(rim[0],rim[1],2.2,0,tau);ctx.fillStyle="#153b48";ctx.fill();
    // Plate upper thickness is illustrative; its lower face gives the commanded height.
    const plate=circle(contact,h), top=circle(contact,h+1.6);
    for(let i=0;i<96;i++) {
      if(Math.sin((i+.5)*tau/96+yaw)>0) face([plate[i],plate[i+1],top[i+1],top[i]],"#b9eafa70");
    }
    face(top,"#bcdee738","#c2e9f1");line(plate,"#e6f9f6",1.25);
    const bar=72/Math.max(.8,zoom);
    const offX=cy*bar,offY=-sy*bar;
    if(h>0){
      line([project(offX,offY,0),project(offX,offY,h)],"#c4dadd",1,[3,3]);
      for(const z of [0,h]) {
        const [x,y]=project(offX,offY,z);line([[x-3,y],[x+3,y]],"#cee8eb",1);
      }
      const [x,y]=project(offX,offY,h/2);
      ctx.fillStyle="#e0f0f0";ctx.font="11px system-ui,sans-serif";
      ctx.fillText(h+" mm",x+5,y+3);
    }
    const [px,py]=project(0,0,h+2);
    // The force symbol reports direction and value. Its length is fixed.
    if(Math.abs(row.force)>.01){
      const s=Math.sign(row.force), dy=-s*16;
      line([[px,py],[px,py+dy]],"#ffdb8b",2);
      line([[px-3,py+dy+s*4],[px,py+dy],[px+3,py+dy+s*4]],"#ffdb8b",2);
    }
    const indicator=document.querySelector(".scale");
    indicator.querySelector("i").style.width=(20*scale)+"px";
    indicator.querySelector("span").textContent="20 mm";
    canvas.dataset.view=[yaw,pitch,zoom,panX,panY].map(v=>v.toFixed(3)).join(",");
  }
  function transform(dx,dy,pan) {
    if(pan){panX+=dx;panY+=dy;} else {yaw+=dx*.011;pitch=clamp(pitch-dy*.008,.09,1.47);}
    request();
  }
  function changeZoom(factor){zoom=clamp(zoom*factor,.48,2.8);request();}
  const buttons={rotate:document.querySelector("#rotate"),pan:document.querySelector("#pan")};
  for(const name of Object.keys(buttons))buttons[name].onclick=()=>{
    mode=name;for(const [key,b] of Object.entries(buttons))b.setAttribute("aria-pressed",String(key===name));
  };
  document.querySelector("#reset").onclick=reset;
  document.querySelector("#smaller").onclick=()=>changeZoom(1/1.2);
  document.querySelector("#larger").onclick=()=>changeZoom(1.2);
  canvas.addEventListener("pointerdown",e=>{
    if(e.button>1)return;
    canvas.setPointerCapture(e.pointerId);canvas.focus({preventScroll:true});points.set(e.pointerId,[e.clientX,e.clientY]);
  });
  canvas.addEventListener("pointermove",e=>{
    if(!points.has(e.pointerId))return;
    const prev=points.get(e.pointerId), next=[e.clientX,e.clientY];
    if(points.size===2){
      const other=Array.from(points).find(([id])=>id!==e.pointerId)[1];
      const oldDist=Math.hypot(prev[0]-other[0],prev[1]-other[1]),newDist=Math.hypot(next[0]-other[0],next[1]-other[1]);
      if(oldDist>4&&newDist>4)changeZoom(newDist/oldDist);
      transform((next[0]-prev[0])/2,(next[1]-prev[1])/2,true);
    } else if(points.size===1)transform(next[0]-prev[0],next[1]-prev[1],mode==="pan"||e.shiftKey||e.buttons===4);
    points.set(e.pointerId,next);
  });
  for(const name of ["pointerup","pointercancel","lostpointercapture"])canvas.addEventListener(name,e=>points.delete(e.pointerId));
  canvas.addEventListener("wheel",e=>{e.preventDefault();changeZoom(Math.exp(-clamp(e.deltaY,-160,160)*.002));},{passive:false});
  canvas.addEventListener("keydown",e=>{
    const steps={ArrowRight:[13,0],ArrowLeft:[-13,0],ArrowUp:[0,-13],ArrowDown:[0,13]};
    if(steps[e.key]) transform(...steps[e.key],e.shiftKey);
    else if(e.key==="+"||e.key==="=")changeZoom(1.2);else if(e.key==="-")changeZoom(1/1.2);
    else if(e.key==="Home")reset();else return;e.preventDefault();
  });
  new ResizeObserver(request).observe(canvas);
  new IntersectionObserver(entries=>{inView=entries[0].isIntersecting;}).observe(canvas);
  const motion=matchMedia("(prefers-reduced-motion: reduce)");
  // Only a soft examination light moves; the specimen and camera remain fixed.
  function illuminate(time) {
    if(inView&&!document.hidden&&!motion.matches){light=.5+.5*Math.sin(time/3500);request();}
  }
  setInterval(()=>illuminate(performance.now()),600);
  return data=>{scene=data;request();};
}
