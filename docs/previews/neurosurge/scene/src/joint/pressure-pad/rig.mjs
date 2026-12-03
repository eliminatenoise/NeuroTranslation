import {bindMovementView} from '../../activity/view-controls.mjs';

function screenBounds(points,padding=0){
  const x=points.map(point=>point[0]),y=points.map(point=>point[1]);
  return [Math.min(...x)-padding,Math.min(...y)-padding,Math.max(...x)+padding,Math.max(...y)+padding];
}

function placeLabel(ctx,label,[x,y],w,h,occupied){
  const {width,actualBoundingBoxAscent:ascent,actualBoundingBoxDescent:descent}=ctx.measureText(label);
  let best=null;
  for(const gap of [6,14,26]){
    const placements=[
      [x+gap,y-gap], [x-width-gap,y-gap], [x-width/2,y-gap],
      [x+gap,y+ascent+gap], [x-width-gap,y+ascent+gap], [x-width/2,y+ascent+gap]
    ];
    for(const [left,baseline] of placements){
      const lx=Math.max(3,Math.min(w-width-3,left));
      const ly=Math.max(ascent+3,Math.min(h-descent-3,baseline));
      const box=[lx,ly-ascent,lx+width,ly+descent];
      const overlap=occupied.reduce((total,[a,b,c,d])=>total+
        Math.max(0,Math.min(box[2],c)-Math.max(box[0],a))*Math.max(0,Math.min(box[3],d)-Math.max(box[1],b)),0);
      if(!best||overlap<best.overlap)best={lx,ly,box,overlap};
      if(overlap===0)break;
    }
    if(best.overlap===0)break;
  }
  ctx.fillText(label,best.lx,best.ly);
  const [left,top,right,bottom]=best.box;
  occupied.push([left-2,top-2,right+2,bottom+2]);
}

export function cameraRig(canvas) {
  const ctx=canvas.getContext('2d');
  const startYaw=-.52,startPitch=-.37;
  const listeners=new AbortController();
  let rig=null,active=0,yaw=startYaw,pitch=startPitch;
  function draw(){
    if(!rig||!canvas.clientWidth||!ctx)return;
    const w=canvas.clientWidth,h=canvas.clientHeight,ratio=Math.min(2,devicePixelRatio||1);
    if(canvas.width!==Math.round(w*ratio)||canvas.height!==Math.round(h*ratio)){canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);}
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.fillStyle='#122730';ctx.fillRect(0,0,w,h);
    const points=[...rig.pad,...rig.cameras.flatMap(c=>[c.origin,...c.cone])];
    const lo=[0,1,2].map(k=>Math.min(...points.map(p=>p[k]))),hi=[0,1,2].map(k=>Math.max(...points.map(p=>p[k])));
    const centre=lo.map((v,i)=>(v+hi[i])/2),span=Math.max(.01,Math.hypot(...hi.map((v,i)=>v-lo[i])));
    const {zoom,panX,panY}=controls.state;
    const scale=Math.min(w-60,h-45)/span*zoom;
    function xy(p){
      const [x,y,z]=p.map((v,i)=>v-centre[i]);const u=Math.cos(yaw)*x+Math.sin(yaw)*z,v=-Math.sin(yaw)*x+Math.cos(yaw)*z;
      return [w/2+panX+u*scale,h/2+panY-(Math.cos(pitch)*y-Math.sin(pitch)*v)*scale];
    }
    function line(p,q,col,width=1){ctx.beginPath();ctx.moveTo(...xy(p));ctx.lineTo(...xy(q));ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke();}
    const camera=rig.cameras.find(c=>c.id===active);
    ctx.setLineDash([3,5]);for(const p of rig.pad)line(camera.origin,p,'#69868b');ctx.setLineDash([]);
    ctx.beginPath();rig.pad.forEach((p,i)=>ctx[i?'lineTo':'moveTo'](...xy(p)));ctx.closePath();ctx.fillStyle='#77b9ab';ctx.fill();ctx.strokeStyle='#b5e5d8';ctx.stroke();
    const occupied=[screenBounds(rig.pad.map(xy),2)];
    const labels=[];
    for(const c of rig.cameras){
      const color=c.id===active?'#ffd283':c.id===3?'#f29c57':'#81b7dc';
      for(let i=0;i<4;i++){line(c.origin,c.cone[i],color);line(c.cone[i],c.cone[(i+1)%4],color,1.2);}
      const [x,y]=xy(c.origin);ctx.beginPath();ctx.arc(x,y,c.id===active?4.5:3,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
      occupied.push(screenBounds([[x,y],...c.cone.map(xy)],c.id===active?5:4));
      if(x>=0&&x<w&&y>=0&&y<h)labels.push({id:c.id,color,origin:[x,y]});
    }
    ctx.font='600 13px system-ui,sans-serif';
    labels.sort((a,b)=>Number(b.id===active)-Number(a.id===active));
    for(const {id,color,origin} of labels){
      ctx.fillStyle=color;
      placeLabel(ctx,'Camera '+id,origin,w,h,occupied);
    }
    canvas.dataset.camera=String(active);
  }
  const controls=bindMovementView(canvas,{
    draw,
    enabled:()=>rig!==null,
    home(){yaw=startYaw;pitch=startPitch;draw();},
    orbit(dx,dy){
      yaw+=dx*.022;
      pitch=Math.max(-1.45,Math.min(1.45,pitch+dy*.0314));
      draw();
    },
    signal:listeners.signal
  });
  // A camera gesture should leave the next button tap available to the browser.
  canvas.addEventListener('touchmove',event=>{
    if(rig&&event.cancelable)event.preventDefault();
  },{passive:false,signal:listeners.signal});
  const observer=new ResizeObserver(draw);observer.observe(canvas);
  return {set(data,view){rig=data;active=view;draw();},dispose(){listeners.abort();observer.disconnect();}};
}
