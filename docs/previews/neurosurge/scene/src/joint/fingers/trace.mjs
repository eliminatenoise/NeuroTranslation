export function drawAngleTrace(canvas, rows, index, joint, method) {
  const ctx=canvas.getContext('2d'),width=Math.max(240,Math.floor(canvas.clientWidth)),height=155;
  const dpr=Math.min(window.devicePixelRatio||1,2);
  canvas.width=width*dpr;
  canvas.height=height*dpr;
  ctx.scale(dpr,dpr);
  const left=42,right=width-15,bottom=height-26,top=12;
  const observed=rows.map(r=>r.later[joint]),forecast=rows.map(r=>r.p[method][joint]);
  const low=10*Math.floor(Math.min(...observed,...forecast)/10);
  const high=Math.max(low+10,10*Math.ceil(Math.max(...observed,...forecast)/10));
  const x=i=>left+(right-left)*i/(rows.length-1),y=v=>bottom-(bottom-top)*(v-low)/(high-low);
  ctx.font='12px system-ui,sans-serif';
  ctx.fillStyle='#c7d7cf';ctx.textAlign='right';ctx.textBaseline='middle';
  for(const tick of [low,(low+high)/2,high]){
    ctx.fillText(tick+'°',left-6,y(tick));ctx.strokeStyle='#3e514e';
    ctx.beginPath();ctx.moveTo(left,y(tick));ctx.lineTo(right,y(tick));ctx.stroke();
  }
  ctx.strokeStyle='#758681';ctx.beginPath();ctx.moveTo(x(index),top);ctx.lineTo(x(index),bottom);ctx.stroke();
  for(const [series,colour,dash] of [[observed,'#a2ddbd',[]],[forecast,'#f2bd71',[6,4]]]){
    ctx.strokeStyle=colour;ctx.lineWidth=2;ctx.setLineDash(dash);ctx.beginPath();
    series.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)));
    ctx.stroke();
    ctx.beginPath();ctx.fillStyle=colour;ctx.arc(x(index),y(series[index]),3,0,Math.PI*2);ctx.fill();
  }
  ctx.setLineDash([]);ctx.textBaseline='bottom';ctx.fillStyle='#c7d7cf';
  ctx.textAlign='left';ctx.fillText(((rows[0].clock+300)/1000).toFixed(2)+' s',left,height);
  ctx.textAlign='right';ctx.fillText(((rows.at(-1).clock+300)/1000).toFixed(2)+' s',right,height);
  canvas.dataset.points=String(rows.length);
}
