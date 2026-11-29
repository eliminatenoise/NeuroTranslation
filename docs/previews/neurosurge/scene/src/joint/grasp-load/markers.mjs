const fingerStarts = [5, 8, 11, 14, 17];
const palmEdges = [[0,1],[1,2],[2,0],[3,4],[3,0],[4,2]];
const fingerColors = ['#e8b767','#f1d08b','#a6cfbb','#8cc9ce','#b5c0eb'];

export function markerView(canvas) {
  const ctx = canvas.getContext('2d');
  let yaw = -0.65, pitch = 0.50, last = null, record, observation;
  function draw() {
    if (!observation || !ctx) return;
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const pixelRatio = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    ctx.setTransform(pixelRatio,0,0,pixelRatio,0,0);
    ctx.fillStyle = '#0c1c21'; ctx.fillRect(0,0,width,height);
    const center = record.scene_center_mm, scale = Math.min(width,height) / record.span_mm;
    const project = (list, index) => {
      const xyz = list.slice(3*index,3*index+3);
      if (xyz.length !== 3 || !xyz.every(Number.isFinite)) return null;
      const [x,y,z] = xyz.map((v,i)=>v-center[i]);
      const across = Math.cos(yaw)*x - Math.sin(yaw)*y;
      const depth = Math.sin(yaw)*x + Math.cos(yaw)*y;
      return [width/2+scale*across,height/2-scale*(Math.cos(pitch)*z-Math.sin(pitch)*depth)];
    };
    const marker = i => project(observation.markers,i);
    function line(a,b,color) {
      if (!a || !b) return;
      ctx.strokeStyle=color;ctx.lineWidth=1.7;ctx.beginPath();
      ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();
    }
    function dot(p,r,color,outline=false) {
      if (!p) return;
      ctx.beginPath();ctx.arc(p[0],p[1],r,0,Math.PI*2);
      if (outline) { ctx.strokeStyle=color;ctx.lineWidth=1.6;ctx.stroke(); }
      else { ctx.fillStyle=color;ctx.fill(); }
    }
    palmEdges.forEach(([a,b])=>line(marker(a),marker(b),'#829da2'));
    for (let j=0;j<5;j++) dot(marker(j),2.8,'#b7cacf');
    fingerStarts.forEach((start,digit)=>{
      const tint=fingerColors[digit],tip=marker(start+2);
      line(marker(start),marker(start+1),tint);line(marker(start+1),tip,tint);
      for (let k=start;k<=start+2;k++) dot(marker(k),3,tint);
      const load=observation.values[5+digit];
      if (Number.isFinite(load) && load>0) dot(tip,3+2*Math.sqrt(load),tint,true);
    });
    for(let i=0;i<4;i++){
      const p=project(observation.object,i);
      if(p){ctx.fillStyle='#77c8f8';ctx.fillRect(p[0]-2.5,p[1]-2.5,5,5);}
    }
    canvas.dataset.drawn='1';
  }
  function rotate(dx,dy){yaw+=dx;pitch=Math.max(-1.45,Math.min(1.45,pitch+dy));draw();}
  canvas.addEventListener('pointerdown',e=>{last=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{
    if(!last)return;
    rotate((e.clientX-last[0])*.011,(last[1]-e.clientY)*.011);last=[e.clientX,e.clientY];
  });
  for (const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,()=>{last=null;});
  canvas.addEventListener('keydown',e=>{
    const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
    if(d){e.preventDefault();rotate(...d);}
  });
  new ResizeObserver(draw).observe(canvas);
  return (meta,row)=>{record=meta;observation=row;draw();};
}
