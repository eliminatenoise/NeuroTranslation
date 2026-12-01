const links = [[0,1],[0,2],[1,3],[2,4],[3,5],[0,6],[1,7],[6,7],[6,8],[7,9],[8,10],[9,11]];
const finite = p => Array.isArray(p) && p.every(Number.isFinite);
const sub = (a,b) => a.map((v,i) => v - b[i]);
const dot = (a,b) => a.reduce((v,x,i) => v + x*b[i],0);
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const unit = a => {const n = Math.hypot(...a); return n > 1e-6 ? a.map(v => v/n) : null;};

export async function referenceLegs() {
  const [js, bin] = await Promise.all([fetch('./reference-legs.json'), fetch('./reference-legs.bin')]);
  if (!js.ok || !bin.ok) throw new Error('The reference bone files could not be opened.');
  const meta = await js.json(), bytes = await bin.arrayBuffer();
  let offset = 0;
  const result = meta.parts.map(part => {
    const verts = new Int16Array(bytes, offset, 3 * part.vertices);
    offset += verts.byteLength;
    const faces = new Uint16Array(bytes, offset, 3 * part.triangles);
    offset += faces.byteLength;
    return {...part, verts, faces, steps:meta.steps_per_mm};
  });
  if (offset !== bytes.byteLength) throw new Error('Incomplete reference bone geometry.');
  return result;
}

function stroke(ctx, a, b, color, width) {
  ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]);
  ctx.strokeStyle=color; ctx.lineWidth=width; ctx.stroke();
}
function circle(ctx, p, radius, fill, edge) {
  ctx.beginPath(); ctx.arc(p[0],p[1],radius,0,Math.PI*2);
  if(fill){ctx.fillStyle=fill;ctx.fill();}
  if(edge){ctx.strokeStyle=edge;ctx.lineWidth=2;ctx.stroke();}
}
function background(canvas) {
  const ctx=canvas.getContext('2d'), w=canvas.width, h=canvas.height;
  ctx.fillStyle='#142b34'; ctx.fillRect(0,0,w,h);
  return ctx;
}
function project(center, angle, w, h) {
  const q=angle*Math.PI/180, c=Math.cos(q), s=Math.sin(q);
  const scale=Math.min(w/1400,h/1760);
  return p => {
    const x=p[0]-center[0], y=p[1]-center[1], z=p[2]-center[2];
    const depth=-s*x+c*z;
    return [w*.5+(c*x+s*z)*scale,h*.48+(-y*.99+.12*depth)*scale,depth];
  };
}
function surface(ctx, mesh, points, k, draw) {
  const part = mesh.filter(p => p.side===(k===0?'left':'right'));
  const triangles = [];
  if (![points[6],points[7]].every(finite)) return;
  const lateral = sub(points[6],points[7]);
  for(const bone of part){
    const thigh=bone.name==='femur';
    const a=points[(thigh?6:8)+k], b=points[(thigh?8:10)+k];
    if(!finite(a)||!finite(b))continue;
    const delta=sub(b,a), along=unit(delta);
    if(!along)continue;
    const across=unit(lateral.map((x,i)=>x-along[i]*dot(lateral,along)));
    if(!across)continue;
    const front=cross(along,across), scale=Math.hypot(...delta)/bone.restLength/bone.steps;
    const xyz=[],pixels=[];
    for(let i=0;i<bone.verts.length;i+=3){
      const v=bone.verts;
      const p=a.map((n,j)=>n+scale*(across[j]*v[i]+along[j]*v[i+1]+front[j]*v[i+2]));
      xyz.push(p); pixels.push(draw(p));
    }
    for(let i=0;i<bone.faces.length;i+=3){
      const [ia,ib,ic]=bone.faces.subarray(i,i+3);
      const v=pixels[ia], w=pixels[ib], z=pixels[ic];
      const normal=unit(cross(sub(xyz[ib],xyz[ia]),sub(xyz[ic],xyz[ia])));
      if(!normal)continue;
      const light=.28+.72*Math.abs(dot(normal,[.32,.71,.62]));
      const fill='rgb('+[93+140*light,104+116*light,100+101*light].map(Math.round).join(',')+')';
      triangles.push([v,w,z,fill,v[2]+w[2]+z[2]]);
    }
  }
  triangles.sort((a,b)=>a[4]-b[4]);
  for(const [a,b,c,fill] of triangles){
    ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(c[0],c[1]);
    ctx.closePath();ctx.fillStyle=fill;ctx.fill();
  }
}

export function optical(canvas, row, center, angle, knee, forecast, revealed, bones) {
  const ctx=background(canvas),w=canvas.width,h=canvas.height,points=row.marker;
  const draw=project(center,angle,w,h);
  for(let v=-800;v<=800;v+=200){
    for(const pair of [[[v,-800],[v,800]],[[-800,v],[800,v]]]){
      const [a,b]=pair.map(([x,z])=>draw([center[0]+x,0,center[2]+z]));
      stroke(ctx,a,b,'#29434b',1);
    }
  }
  for(const [i,j] of links)if(finite(points[i])&&finite(points[j]))stroke(ctx,draw(points[i]),draw(points[j]),'#71999c',2);
  const extra=row.otherMarkers||{};
  const skeleton={...extra,leftShoulder:points[0],rightShoulder:points[1],leftHip:points[6],rightHip:points[7],
    leftWrist:points[4],rightWrist:points[5],leftAnkle:points[10],rightAnkle:points[11]};
  const connections=[['LFHD','RFHD'],['RFHD','RBHD'],['RBHD','LBHD'],['LBHD','LFHD'],['LFHD','CLAV'],['RBHD','C7'],
    ['C7','T10'],['CLAV','STRN'],['C7','leftShoulder'],['C7','rightShoulder'],['STRN','leftHip'],['STRN','rightHip'],
    ['T10','LPSI'],['T10','RPSI'],['LPSI','RPSI'],['LPSI','leftHip'],['RPSI','rightHip'],
    ['leftAnkle','LHEE'],['leftAnkle','LTOE'],['LHEE','LTOE'],['rightAnkle','RHEE'],['rightAnkle','RTOE'],['RHEE','RTOE'],
    ['leftWrist','LFIN'],['rightWrist','RFIN']];
  for(const [a,b] of connections)if(finite(skeleton[a])&&finite(skeleton[b]))stroke(ctx,draw(skeleton[a]),draw(skeleton[b]),'#78969b',1.6);
  if(bones?.length){
    ctx.globalAlpha=.55;surface(ctx,bones,points,1-knee,draw);ctx.globalAlpha=1;
    surface(ctx,bones,points,knee,draw);
  }
  for(const p of Object.values(extra))if(finite(p))circle(ctx,draw(p),2.4,'#a9ccbe');
  for(const [idx,p] of points.entries())if(finite(p)){
    circle(ctx,draw(p),idx===8+knee?5:3.2,'#90dfcd','#23414a');
  }
  const p=points[8+knee];
  if(!finite(p))return;
  const origin=draw(p);circle(ctx,origin,8,null,'#b7f5e5');
  if(!Number.isFinite(forecast))return;
  const tip=draw([p[0],p[1]+forecast,p[2]]);
  stroke(ctx,origin,tip,'#ffb55b',3);circle(ctx,tip,6,null,'#ffb55b');
  const actual=row.knees[knee]?.reference;
  if(revealed && Number.isFinite(actual)){
    const m=draw([p[0],p[1]+actual,p[2]]);
    ctx.fillStyle='#f3fcff';ctx.fillRect(m[0]-3.5,m[1]-3.5,7,7);
  }
}

export function phone(canvas,row,data,knee) {
  const ctx=background(canvas),w=canvas.width,h=canvas.height;
  const lo=data.phoneMin,hi=data.phoneMax;
  const s=Math.min(w*.77/Math.max(1,hi[0]-lo[0]),h*.81/Math.max(1,hi[1]-lo[1]));
  const pos=p=>[w*.5+(p[0]-(hi[0]+lo[0])*.5)*s,h*.50-(p[1]-(hi[1]+lo[1])*.5)*s];
  for(const [i,j] of links)if(finite(row.phone[i])&&finite(row.phone[j]))stroke(ctx,pos(row.phone[i]),pos(row.phone[j]),'#8aaab2',2.2);
  const head=row.phoneHead||{};
  for(const [a,b] of [[head.nose,head.leftEar],[head.nose,head.rightEar],[head.leftEar,row.phone[0]],[head.rightEar,row.phone[1]]])
    if(finite(a)&&finite(b))stroke(ctx,pos(a),pos(b),'#9fb4b5',1.8);
  for(const p of Object.values(head))if(finite(p))circle(ctx,pos(p),3,'#a2e7df');
  for(const p of row.phone)if(finite(p))circle(ctx,pos(p),3.4,'#a2e7df');
  const sel=row.phone[8+knee];if(finite(sel))circle(ctx,pos(sel),8,null,'#ffbe72');
}
