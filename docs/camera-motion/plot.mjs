// The stored projections use 720 × 540 image pixels. All transformations in this
// module affect the display alone. No later point enters the detail scale until reveal.
const edges=[[0,1],[0,2],[2,4],[1,3],[3,5],[0,6],[1,7],[6,7],[6,8],[8,10],[7,9],[9,11]];
const tau=2*Math.PI;
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const text=(ctx,size,weight=500)=>{ctx.font=weight+' '+size+'px system-ui, sans-serif';ctx.textBaseline='middle';};
function prepare(canvas){
  const {width:w,height:h}=canvas.getBoundingClientRect();
  const dpr=window.devicePixelRatio||1;
  const width=Math.round(w*dpr),height=Math.round(h*dpr);
  if(!(width>0&&height>0&&Number.isFinite(width)&&Number.isFinite(height))){
    // A hidden canvas keeps its last bitmap unless the backing store is reset.
    canvas.width=canvas.width;
    return null;
  }
  if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height;}
  const ctx=canvas.getContext('2d');
  if(!ctx)return null;
  ctx.setTransform(width/w,0,0,height/h,0,0);
  ctx.clearRect(0,0,w,h);
  ctx.lineCap='round';ctx.lineJoin='round';
  return {ctx,w,h};
}
function line(c,points,style,width=1,dash=[]){
  c.beginPath();c.strokeStyle=style;c.lineWidth=width;c.setLineDash(dash);
  for(const [i,p] of points.entries())i?c.lineTo(...p):c.moveTo(...p);
  c.stroke();c.setLineDash([]);
}
function circle(c,[x,y],radius,fill,stroke,width=1){
  c.beginPath();c.arc(x,y,radius,0,tau);
  if(fill){c.fillStyle=fill;c.fill();}
  if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke();}
}
function bounds(points){
  const x=points.map(p=>p[0]),y=points.map(p=>p[1]);
  const l=Math.min(...x),r=Math.max(...x),t=Math.min(...y),b=Math.max(...y);
  return {x:(l+r)/2,y:(t+b)/2,w:r-l,h:b-t};
}
export function fitImage(canvas,controls,points){
  const b=bounds(points);
  const zoom=clamp(Math.min(640/b.w,468/b.h),.4,6);
  const unit=canvas.getBoundingClientRect().width/720;
  controls.frameImage(zoom,unit*zoom*(360-b.x),unit*zoom*(270-b.y));
}
function comparison(ctx,reading,view,detail=false){
  const {history,current,forecast,observed}=reading;
  const color=detail?'#075c56':'#c7fc96',past=detail?'#497d79':'#99d7d3';
  const actual=detail?'#ae4219':'#ffac77',contrast=detail?'#f4fcf6':'#0c2328';
  const from=view(current),target=view(forecast),trail=history.map(view);
  line(ctx,trail,past,detail?2.3:1.8);
  for(const [i,p] of trail.slice(0,-1).entries())circle(ctx,p,(detail?2.6:1.9)+i*.4,past,contrast);
  line(ctx,[from,target],color,2,[4,4]);
  circle(ctx,from,detail?5:4.6,color,contrast,1.5);
  circle(ctx,target,detail?9:8,null,contrast,4);
  circle(ctx,target,detail?9:8,null,color,2.25);
  if(observed){
    const [x,y]=view(observed),r=detail?6:5;
    if(detail)line(ctx,[target,[x,y]],actual,1.3,[1,3]);
    for(const dir of [-1,1]){
      const segment=[[x-r,y-r*dir],[x+r,y+r*dir]];
      line(ctx,segment,contrast,4.6);line(ctx,segment,actual,2.6);
    }
  }
}
function bodyLink(c,a,b,width,selected){
  const length=Math.hypot(a[0]-b[0],a[1]-b[1]);
  if(length<.1)return;
  const dx=width*(b[1]-a[1])/length,dy=width*(a[0]-b[0])/length;
  const g=c.createLinearGradient(a[0]-dx,a[1]-dy,a[0]+dx,a[1]+dy);
  const stops=selected?['#4e897a','#bee4aa','#e1ffc8','#608e7f']:['#335862','#95bdbc','#d4e8df','#517b83'];
  [.1,.4,.58,.86].forEach((s,i)=>g.addColorStop(s,stops[i]));
  line(c,[a,b],'#071d25bb',width+2);
  line(c,[a,b],g,width);
}
function marker(c,[x,y],r){
  const g=c.createRadialGradient(x-r*.35,y-r*.4,.1,x,y,r);
  g.addColorStop(0,'#fff');g.addColorStop(.52,'#d3e5df');g.addColorStop(1,'#548087');
  circle(c,[x,y],r,g,'#102e32',1.5);
}
function annotate(c,w,h,xy,name,points){
  const [x,y]=xy;
  text(c,w<440?12:14,680);
  const tw=c.measureText(name).width+16,th=24;
  // Place the leader on a clear side of the point, inside the picture.
  let best=null;
  for(const dir of [x<w/2?-1:1,x<w/2?1:-1])for(const sign of [-1,1]){
    const left=clamp(x+dir*32-(dir<0?tw:0),5,w-tw-5),cy=clamp(y+sign*32,19,h-19);
    const hits=points.filter(([a,b])=>a>left-9&&a<left+tw+9&&Math.abs(b-cy)<th/2+9);
    if(!best||hits.length<best.hits)best={left,cy,hits:hits.length};
  }
  const {left,cy}=best;
  const ex=clamp(x,left,left+tw),ey=cy;
  const dist=Math.hypot(ex-x,ey-y);
  if(dist>15)line(c,[[x+(ex-x)*13/dist,y+(ey-y)*13/dist],[ex,ey]],'#d7f6bc',1);
  c.fillStyle='#122e31ed';c.fillRect(left,cy-th/2,tw,th);
  c.fillStyle='#daffaf';c.fillText(name,left+8,cy);
}
export function drawBody(canvas,halo,reading,state){
  const surface=prepare(canvas);
  if(!surface)return [];
  const {ctx:c,w,h}=surface,unit=w/720;
  const view=([x,y])=>[w/2+state.panX+state.zoom*(x-360)*unit,h/2+state.panY+state.zoom*(y-270)*unit];
  const projected=reading.points.map(view),depth=reading.depth;
  // Show the original image boundary and its 120 px grid on the same transform as the markers.
  for(let x=0;x<=720;x+=120)line(c,[view([x,0]),view([x,540])],'#a7d6cd19');
  for(let y=0;y<=540;y+=120)line(c,[view([0,y]),view([720,y])],'#a7d6cd19');
  const [tl,br]=[view([0,0]),view([720,540])];
  c.strokeStyle='#abcac94d';c.lineWidth=1;c.strokeRect(...tl,br[0]-tl[0],br[1]-tl[1]);
  for(const [x,y] of [[0,0],[0,1],[1,0],[1,1]]){
    const pt=[x?w-13:13,y?h-13:13];
    line(c,[[pt[0]+(x?-11:11),pt[1]],pt,[pt[0],pt[1]+(y?-11:11)]],'#a3d4c780',1.3);
  }
  const {joint}=reading;
  const radius=clamp(6.8*unit*Math.sqrt(state.zoom),4.2,11);
  const order=edges.slice().sort(([a,b],[u,v])=>depth[a]+depth[b]-depth[u]-depth[v]);
  for(const [a,b] of order)bodyLink(c,projected[a],projected[b],radius*(a<2&&b>=6?1.45:1.16),a===joint||b===joint);
  for(const i of projected.map((_,i)=>i).sort((a,b)=>depth[a]-depth[b]))if(i!==joint)marker(c,projected[i],radius);
  comparison(c,reading,view);
  const [x,y]=projected[joint];
  const visible=([a,b])=>a>0&&a<w&&b>0&&b<h;
  const count=projected.filter(visible).length;
  halo.hidden=!visible([x,y]);
  if(!halo.hidden){
    halo.style.left=x+'px';halo.style.top=y+'px';
    annotate(c,w,h,[x,y],reading.name,[...projected,view(reading.forecast),...(reading.observed?[view(reading.observed)]:[])]);
  }
  if(count<projected.length){
    const message=halo.hidden?reading.name+' outside view · Fit recording':count+' of 12 markers in view';
    text(c,12,600);
    c.fillStyle='#112931ed';c.fillRect(16,h-40,c.measureText(message).width+16,24);
    c.fillStyle='#ffdfae';c.fillText(message,24,h-28,w-48);
  }
  return projected;
}
export function drawDetail(canvas,scale,reading){
  const surface=prepare(canvas);
  // prepare clears the bitmap, including during a collapsed or hidden layout.
  if(!surface||surface.w<=50||surface.h<=46){scale.textContent='';return;}
  const {ctx:c,w,h}=surface;
  const points=reading.history.concat([reading.forecast]);
  if(reading.observed)points.push(reading.observed);
  const b=bounds(points),s=Math.min((w-50)/Math.max(.5,b.w),(h-46)/Math.max(.5,b.h));
  if(!(s>0&&[s,b.x,b.y].every(Number.isFinite))){scale.textContent='';return;}
  const view=([x,y])=>[w/2+(x-b.x)*s,h/2+(y-b.y)*s];
  const decade=10**Math.floor(Math.log10(36/s));
  const ticks=[1,2,5,10].map(k=>k*decade).find(k=>k*s>=35.99);
  const step=ticks*s,origin=view(reading.current);
  if(!(step>0&&[step,ticks,...origin].every(Number.isFinite))){scale.textContent='';return;}
  for(let x=origin[0]%step;x<w;x+=step)line(c,[[x,0],[x,h]],'#bcd1c9');
  for(let y=origin[1]%step;y<h;y+=step)line(c,[[0,y],[w,y]],'#bcd1c9');
  comparison(c,reading,view,true);
  scale.textContent=Number(ticks.toPrecision(3))+' image px per square';
}
