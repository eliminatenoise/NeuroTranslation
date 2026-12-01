export function cameraRig(canvas) {
  const ctx=canvas.getContext('2d');
  let rig=null,active=0,yaw=-.52,pitch=-.37,drag=null;
  function draw(){
    if(!rig||!canvas.clientWidth||!ctx)return;
    const w=canvas.clientWidth,h=canvas.clientHeight,ratio=Math.min(2,devicePixelRatio||1);
    if(canvas.width!==Math.round(w*ratio)||canvas.height!==Math.round(h*ratio)){canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);}
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.fillStyle='#122730';ctx.fillRect(0,0,w,h);
    const points=[...rig.pad,...rig.cameras.flatMap(c=>[c.origin,...c.cone])];
    const lo=[0,1,2].map(k=>Math.min(...points.map(p=>p[k]))),hi=[0,1,2].map(k=>Math.max(...points.map(p=>p[k])));
    const centre=lo.map((v,i)=>(v+hi[i])/2),span=Math.max(.01,Math.hypot(...hi.map((v,i)=>v-lo[i])));
    const scale=Math.min(w-60,h-45)/span;
    function xy(p){
      const [x,y,z]=p.map((v,i)=>v-centre[i]);const u=Math.cos(yaw)*x+Math.sin(yaw)*z,v=-Math.sin(yaw)*x+Math.cos(yaw)*z;
      return [w/2+u*scale,h/2-(Math.cos(pitch)*y-Math.sin(pitch)*v)*scale];
    }
    function line(p,q,col,width=1){ctx.beginPath();ctx.moveTo(...xy(p));ctx.lineTo(...xy(q));ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke();}
    const camera=rig.cameras.find(c=>c.id===active);
    ctx.setLineDash([3,5]);for(const p of rig.pad)line(camera.origin,p,'#69868b');ctx.setLineDash([]);
    ctx.beginPath();rig.pad.forEach((p,i)=>ctx[i?'lineTo':'moveTo'](...xy(p)));ctx.closePath();ctx.fillStyle='#77b9ab';ctx.fill();ctx.strokeStyle='#b5e5d8';ctx.stroke();
    for(const c of rig.cameras){
      const color=c.id===active?'#ffd283':c.id===3?'#f29c57':'#81b7dc';
      for(let i=0;i<4;i++){line(c.origin,c.cone[i],color);line(c.cone[i],c.cone[(i+1)%4],color,1.2);}
      const [x,y]=xy(c.origin);ctx.beginPath();ctx.arc(x,y,c.id===active?4.5:3,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
      ctx.font='600 13px system-ui,sans-serif';ctx.fillText('Camera '+c.id,Math.max(2,Math.min(w-65,x+6)),Math.max(15,Math.min(h-4,y-5)));
    }
    canvas.dataset.camera=String(active);
  }
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.011;pitch=Math.max(-1.45,Math.min(1.45,pitch+(e.clientY-drag[1])*.011));drag=[e.clientX,e.clientY];draw();};
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>{drag=null;};
  canvas.onkeydown=e=>{const d={ArrowLeft:[-.10,0],ArrowRight:[.10,0],ArrowUp:[0,-.10],ArrowDown:[0,.10]}[e.key];if(d){e.preventDefault();yaw+=d[0];pitch=Math.max(-1.45,Math.min(1.45,pitch+d[1]));draw();}};
  const observer=new ResizeObserver(draw);observer.observe(canvas);
  return {set(data,view){rig=data;active=view;draw();},dispose(){observer.disconnect();}};
}
