import {configuredLimb,finite,sub,unit,cross,dot,torso} from './recorded-motion.mjs';

const chain=[[0,2,4],[1,3,5],[6,8,10],[7,9,11]];
const edges=[[0,1],[0,2],[1,3],[2,4],[3,5],[0,6],[1,7],[6,7],[6,8],[7,9],[8,10],[9,11]];
const heads=[['LFHD','RFHD'],['RFHD','RBHD'],['RBHD','LBHD'],['LBHD','LFHD'],['C7','LBHD'],['C7','T10'],['CLAV','STRN'],['T10','LPSI'],['T10','RPSI'],['LPSI','RPSI']];
const anchors=[['C7',0],['C7',1],['STRN',6],['STRN',7],['LPSI',6],['RPSI',7]];
const bg='#142b34',neutral='#81acac',estimated='#f4b674',measured='#79e1d0';

export async function anatomy() {
  const [meta,asset]=await Promise.all(['bones.json','bones.bin'].map(n=>fetch(new URL(n,import.meta.url))));
  if(!meta.ok || !asset.ok)throw new Error('The reference bones could not open.');
  const data=await meta.json(), bytes=await asset.arrayBuffer();
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
  if(digest!==data.sha256)throw new Error('Reference bone file has changed.');
  let offset=0;
  const bones=data.parts.map(b=>{
    const v=new Int16Array(bytes,offset,b.vertices*3);offset+=v.byteLength;
    const faces=new Uint16Array(bytes,offset,b.triangles*3);offset+=faces.byteLength;
    const joint=(['femur','tibia','fibula'].includes(b.name)?2:0)+(b.side==='right'?1:0);
    return {...b, joint, proximal:['humerus','femur'].includes(b.name), v, faces, precision:data.steps_per_mm};
  });
  if(offset!==bytes.byteLength)throw new Error('Incomplete anatomical surfaces.');
  return bones;
}

// One fixed frame for the whole excerpt, valid through a full turn of the view.
export function viewBounds(clip) {
  const points=[];
  let heading=0,found=false;
  for(const row of clip.frames) {
    points.push(...row.marker.filter(finite),...Object.values(row.other??{}).filter(finite));
    const axes=torso(row.marker);
    if(axes && !found){heading=Math.atan2(axes.left[2],axes.left[0])*180/Math.PI;found=true;}
    for(let j=0;j<4;j++)for(const method of ['compact','native','updated','linear','projected','earlier']){
      const tip=configuredLimb(row,j,method)?.tip;
      if(finite(tip))points.push(tip);
    }
  }
  const extent=k=>[Math.min(...points.map(p=>p[k])),Math.max(...points.map(p=>p[k]))];
  const center=[0,1,2].map(k=>{const [a,b]=extent(k);return (a+b)/2;});
  const radius=Math.max(...points.map(p=>Math.hypot(p[0]-center[0],p[2]-center[2])));
  const vertical=extent(1);
  return {center,heading,width:Math.max(450,2*radius+200),height:Math.max(600,vertical[1]-vertical[0]+.18*radius+180)};
}

function line(ctx,a,b,color,width){
  if(!a||!b)return;
  ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
}
function point(ctx,p,r,color){
  if(!p)return;
  ctx.beginPath();ctx.arc(p[0],p[1],r,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
}
function start(canvas){const ctx=canvas.getContext('2d');ctx.fillStyle=bg;ctx.fillRect(0,0,canvas.width,canvas.height);return ctx;}
function drawText(ctx,text,x,y,color){ctx.fillStyle=color;ctx.font='15px system-ui,sans-serif';ctx.fillText(text,x,y);}

export function phone(canvas,frame,bounds,joint) {
  const ctx=start(canvas),w=canvas.width,h=canvas.height,points=frame.points;
  const [[xmin,ymin],[xmax,ymax]]=bounds;
  const scale=Math.min((w-46)/Math.max(1,xmax-xmin),(h-66)/Math.max(1,ymax-ymin));
  const projected=points.map(p=>p?.length===2&&p.every(Number.isFinite)?
    [w/2+(p[0]-(xmax+xmin)/2)*scale,h/2-(p[1]-(ymax+ymin)/2)*scale]:null);
  for(const [a,b] of edges)line(ctx,projected[a],projected[b],neutral,2);
  const [a,b,c]=chain[joint];
  line(ctx,projected[a],projected[b],estimated,4);line(ctx,projected[b],projected[c],estimated,4);
  for(const p of projected)point(ctx,p,3.2,'#c7dedb');
  point(ctx,projected[b],5,estimated);
  drawText(ctx,'Image used by the model',15,h-14,'#b5d0cc');
}

function surfaces(ctx,bones,points,proj,selected) {
  const reference=torso(points);
  if(!reference)return;
  const triangles=[];
  for(const b of bones){
    const [shoulder,hinge,tip]=chain[b.joint];
    const a=points[b.proximal?shoulder:hinge], z=points[b.proximal?hinge:tip];
    if(!finite(a)||!finite(z))continue;
    const segment=sub(z,a),axis=unit(segment);
    if(!axis)continue;
    let rest=reference.left;
    if(Math.abs(dot(rest,axis))>.98)rest=reference.front;
    const across=unit(rest.map((v,i)=>v-axis[i]*dot(rest,axis)));
    if(!across)continue;
    const front=cross(axis,across),s=Math.hypot(...segment)/b.restLength/b.precision;
    const image=[],world=[];
    for(let i=0;i<b.v.length;i+=3){
      const p=a.map((v,k)=>v+s*(across[k]*b.v[i]+axis[k]*b.v[i+1]+front[k]*b.v[i+2]));
      image.push(proj(p));world.push(p);
    }
    for(let i=0;i<b.faces.length;i+=3){
      const a=b.faces[i],c=b.faces[i+1],d=b.faces[i+2];
      const normal=unit(cross(sub(world[c],world[a]),sub(world[d],world[a])));
      if(!normal)continue;
      const light=.32+.68*Math.abs(dot(normal,[.35,.65,.67]));
      const color=(b.joint===selected?[151,101,53]:[100,120,121]).map(v=>Math.round(v*(.55+.75*light)+35*light));
      const u=image[a],v=image[c],w=image[d];
      triangles.push([u,v,w,'rgb('+color.join(',')+')',u[2]+v[2]+w[2]]);
    }
  }
  triangles.sort((a,b)=>a[4]-b[4]);
  for(const [a,b,c,color] of triangles){
    ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(c[0],c[1]);ctx.closePath();
    ctx.fillStyle=color;ctx.fill();
  }
}

export function body(canvas,row,bounds,rotation,joint,method,reveal,bones) {
  const ctx=start(canvas),w=canvas.width,h=canvas.height;
  const center=bounds.center;
  const a=(rotation+bounds.heading)*Math.PI/180,co=Math.cos(a),si=Math.sin(a);
  const scale=Math.min((w-38)/bounds.width,(h-55)/bounds.height);
  function proj(p) {
    if(!finite(p))return null;
    const [x,y,z]=sub(p,center),depth=-si*x+co*z;
    return [w/2+(co*x+si*z)*scale,(h-20)/2+(-y+.09*depth)*scale,depth];
  }
  const points=row.marker.slice();
  for(let j=0;j<4;j++)points[chain[j][2]]=configuredLimb(row,j,method)?.tip??null;
  for(let k=-800;k<=800;k+=200){
    for(const [p,q] of [[[k,-800],[k,800]],[[-800,k],[800,k]]]){
      line(ctx,proj([center[0]+p[0],0,center[2]+p[1]]),proj([center[0]+q[0],0,center[2]+q[1]]),'#29434b',1);
    }
  }
  for(const [i,j] of edges)line(ctx,proj(points[i]),proj(points[j]),neutral,2);
  for(const [a,b] of heads)line(ctx,proj(row.other?.[a]),proj(row.other?.[b]),neutral,1.6);
  for(const [a,b] of anchors)line(ctx,proj(row.other?.[a]),proj(points[b]),neutral,1.6);
  if(reveal){
    for(const [j,name] of [[4,'LFIN'],[5,'RFIN'],[10,'LHEE'],[11,'RHEE'],[10,'LTOE'],[11,'RTOE']]){
      line(ctx,proj(row.marker[j]),proj(row.other?.[name]),neutral,1.4);
    }
    for(const [heel,toe] of [['LHEE','LTOE'],['RHEE','RTOE']])line(ctx,proj(row.other?.[heel]),proj(row.other?.[toe]),neutral,1.4);
  }
  if (bones?.length)surfaces(ctx,bones,points,proj,joint);
  for(const p of Object.values(row.other??{}))point(ctx,proj(p),2,'#a8c5c3');
  const [i,k,t]=chain[joint];
  line(ctx,proj(points[i]),proj(points[k]),estimated,2.8);line(ctx,proj(points[k]),proj(points[t]),estimated,3);
  point(ctx,proj(points[k]),4.5,estimated);point(ctx,proj(points[t]),4.5,estimated);
  if(reveal){
    ctx.setLineDash([6,4]);line(ctx,proj(row.marker[k]),proj(row.marker[t]),measured,3.4);ctx.setLineDash([]);
    point(ctx,proj(row.marker[t]),4.3,measured);
  }
  drawText(ctx,'Estimate',15,h-14,estimated);
  if(reveal)drawText(ctx,'Measured',90,h-14,measured);
}
