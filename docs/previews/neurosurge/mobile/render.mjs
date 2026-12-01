const clamp = (v, low, high) => Math.min(high, Math.max(low, v));

export function loadMesh(meta, bytes) {
  const {vertexCount, triangleCount, parts} = meta;
  if (meta.format !== 'neurosurge-mobile-1' || !Number.isInteger(vertexCount) || vertexCount < 3 || vertexCount > 65535 ||
      !Number.isInteger(triangleCount) || triangleCount < 1 || triangleCount > 60000 || !Array.isArray(parts) ||
      bytes.byteLength !== 6 * (vertexCount + triangleCount)) throw Error('The compact anatomy file is incomplete.');
  const positions = new Int16Array(bytes, 0, vertexCount * 3);
  const indices = new Uint16Array(bytes, vertexCount * 6, triangleCount * 3);
  let nextV = 0, nextT = 0;
  const partOf = new Uint16Array(vertexCount), facePart = new Uint16Array(triangleCount);
  const normal = new Float32Array(vertexCount * 3);
  for (let i=0; i<parts.length; i++) {
    const part=parts[i], start=part.firstVertex, stop=start+part.vertexCount;
    if (start!==nextV || part.firstTriangle!==nextT || stop>vertexCount || nextT+part.triangleCount>triangleCount ||
      !part.color || part.color.length!==3 || !part.color.every(v=>Number.isFinite(v)&&v>=0&&v<=255)) throw Error('The compact part inventory is invalid.');
    partOf.fill(i,start,stop);facePart.fill(i,nextT,nextT+part.triangleCount);
    for(let t=nextT*3;t<(nextT+part.triangleCount)*3;t+=3){
      const a=indices[t],b=indices[t+1],c=indices[t+2];
      if(a<start||b<start||c<start||a>=stop||b>=stop||c>=stop)throw Error('A compact surface index is out of range.');
      const ax=positions[b*3]-positions[a*3],ay=positions[b*3+1]-positions[a*3+1],az=positions[b*3+2]-positions[a*3+2];
      const bx=positions[c*3]-positions[a*3],by=positions[c*3+1]-positions[a*3+1],bz=positions[c*3+2]-positions[a*3+2];
      for(const v of [a,b,c]){normal[v*3]+=ay*bz-az*by;normal[v*3+1]+=az*bx-ax*bz;normal[v*3+2]+=ax*by-ay*bx;}
    }
    nextV=stop;nextT+=part.triangleCount;
  }
  if(nextV!==vertexCount||nextT!==triangleCount)throw Error('The compact anatomy parts do not cover the mesh.');
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(()=>-Infinity);
  for(let i=0;i<vertexCount;i++){
    const n=Math.hypot(normal[3*i],normal[3*i+1],normal[3*i+2])||1;
    for(let k=0;k<3;k++){normal[i*3+k]/=n;lo[k]=Math.min(lo[k],positions[3*i+k]);hi[k]=Math.max(hi[k],positions[3*i+k]);}
  }
  return {positions,indices,normal,parts,partOf,facePart,vertexCount,triangleCount,lo,hi};
}

function gpu(canvas, mesh) {
  const gl=canvas.getContext('webgl',{alpha:false,antialias:false,depth:true,stencil:false,preserveDrawingBuffer:false,powerPreference:'low-power'});
  if(!gl)return null;
  const vertex='attribute vec3 p; attribute vec3 tint; varying lowp vec3 color; void main(){gl_Position=vec4(p,1.0);color=tint;}';
  const fragment='precision mediump float; varying lowp vec3 color; void main(){gl_FragColor=vec4(color,1.0);}';
  const program=gl.createProgram();
  for(const [type,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
    const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
    if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error('Compact graphics shader is unavailable.');
    gl.attachShader(program,sh);gl.deleteShader(sh);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('Compact graphics could not start.');
  gl.useProgram(program);
  const position=gl.createBuffer(),colour=gl.createBuffer(),triangles=gl.createBuffer();
  function attr(buffer,name,size,type,norm){
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);const loc=gl.getAttribLocation(program,name);
    gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,type,norm,0,0);gl.bufferData(gl.ARRAY_BUFFER,size,gl.DYNAMIC_DRAW);
  }
  attr(position,'p',mesh.vertexCount*12,gl.FLOAT,false);
  attr(colour,'tint',mesh.vertexCount*3,gl.UNSIGNED_BYTE,true);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,triangles);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,mesh.indices,gl.STATIC_DRAW);
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clearColor(.065,.094,.114,1);
  return {
    clear(){gl.viewport(0,0,canvas.width,canvas.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);},
    draw(xyz,colors){gl.bindBuffer(gl.ARRAY_BUFFER,position);gl.bufferSubData(gl.ARRAY_BUFFER,0,xyz);gl.bindBuffer(gl.ARRAY_BUFFER,colour);gl.bufferSubData(gl.ARRAY_BUFFER,0,colors);gl.drawElements(gl.TRIANGLES,mesh.indices.length,gl.UNSIGNED_SHORT,0);},
  };
}

function fallback(canvas,mesh) {
  const ctx=canvas.getContext('2d',{alpha:false});
  if(!ctx)throw Error('This browser cannot create a drawing surface.');
  const order=Array.from({length:mesh.triangleCount},(_,i)=>i),depth=new Float32Array(order.length);
  return {
    clear(){ctx.fillStyle='#11181d';ctx.fillRect(0,0,canvas.width,canvas.height);},
    draw(xyz,colors){
      const {indices}=mesh,w=canvas.width/2,h=canvas.height/2;
      for(let t=0;t<order.length;t++)depth[t]=xyz[indices[t*3]*3+2]+xyz[indices[t*3+1]*3+2]+xyz[indices[t*3+2]*3+2];
      order.sort((a,b)=>depth[b]-depth[a]);
      for(const t of order){
        const a=indices[t*3]*3,b=indices[t*3+1]*3,c=indices[t*3+2]*3;
        ctx.fillStyle='rgb('+colors[a]+','+colors[a+1]+','+colors[a+2]+')';ctx.beginPath();
        ctx.moveTo((xyz[a]+1)*w,(1-xyz[a+1])*h);ctx.lineTo((xyz[b]+1)*w,(1-xyz[b+1])*h);ctx.lineTo((xyz[c]+1)*w,(1-xyz[c+1])*h);ctx.closePath();ctx.fill();
      }
    }
  };
}

export function createCompactRenderer(firstCanvas,mesh,changed) {
  let canvas=firstCanvas,backend,mode='webgl',draws=0;
  const world=new Float32Array(mesh.vertexCount*3),xyz=new Float32Array(world.length),colors=new Uint8Array(world.length);
  const bounds=mesh.hi[2]-mesh.lo[2],center=[0,(mesh.hi[1]+mesh.lo[1])/2,(mesh.hi[2]+mesh.lo[2])/2];
  const view={yaw:-.09,pitch:.015,panX:0,panY:0,zoom:1,mirror:false};
  const lastProjection=new Float32Array(xyz.length), light=[-.32,-.74,.59];
  let activePart=-1,activeLevel=0;
  function useFallback(){
    const heldFocus = document.activeElement === canvas;
    const replacement = canvas.cloneNode(false);
    canvas.replaceWith(replacement);
    canvas = replacement;
    backend = fallback(canvas,mesh);
    mode = 'canvas2d';
    if (heldFocus) canvas.focus({preventScroll:true});
    changed();
  }
  try {backend=gpu(canvas,mesh);} catch {backend=null;}
  if(!backend)useFallback();
  else canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();useFallback();},{once:true});
  function size(){
    const b=canvas.getBoundingClientRect(),ratio=Math.min(devicePixelRatio||1,1.25,Math.sqrt(230400/Math.max(1,b.width*b.height)));
    const w=Math.max(1,Math.min(720,Math.floor(b.width*ratio))),h=Math.max(1,Math.min(720,Math.floor(b.height*ratio)));
    if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;
    return [w,h];
  }
  function pose(matrixFor,regionLevel,selected,map){
    activePart=selected;activeLevel=0;
    for(let i=0;i<mesh.parts.length;i++){
      const part=mesh.parts[i],mat=matrixFor(part),[r,g,b]=part.color;
      const power=regionLevel(part);
      activeLevel=Math.max(activeLevel,power);
      for(let v=part.firstVertex;v<part.firstVertex+part.vertexCount;v++){
        const j=3*v,x=mesh.positions[j],y=mesh.positions[j+1],z=mesh.positions[j+2];
        world[j]=mat[0]*x+mat[4]*y+mat[8]*z+mat[12];world[j+1]=mat[1]*x+mat[5]*y+mat[9]*z+mat[13];world[j+2]=mat[2]*x+mat[6]*y+mat[10]*z+mat[14];
        const a=mesh.normal[j],b1=mesh.normal[j+1],c=mesh.normal[j+2];
        const nx=mat[0]*a+mat[4]*b1+mat[8]*c,ny=mat[1]*a+mat[5]*b1+mat[9]*c,nz=mat[2]*a+mat[6]*b1+mat[10]*c;
        const shade=.61+.37*Math.abs(nx*light[0]+ny*light[1]+nz*light[2]);
        const mix=Math.min(.92,power*(map?1:.73)+(i===activePart?.08:0));
        colors[j]=shade*r*(1-mix)+174*mix;colors[j+1]=shade*g*(1-mix)+239*mix;colors[j+2]=shade*b*(1-mix)+255*mix;
      }
    }
  }
  function project(w,h,mirror){
    const co=Math.cos(view.yaw),sn=Math.sin(view.yaw),ct=Math.cos(view.pitch),st=Math.sin(view.pitch);
    const factor=view.zoom*(view.mirror?.77:.90)*2/Math.max(1,bounds);
    const offset=view.mirror?(mirror?.5:-.46):0;
    for(let j=0;j<world.length;j+=3){
      const x=(world[j]-center[0])*(mirror?-1:1),y=world[j+1]-center[1],z=world[j+2]-center[2];
      const u=co*x-sn*y,d=sn*x+co*y;
      xyz[j]=offset+view.panX*2+u*factor*h/w;
      xyz[j+1]=-view.panY*2+(z*ct-d*st)*factor-.015;
      xyz[j+2]=clamp((d*ct+z*st)/Math.max(1,bounds),-.98,.98);
    }
  }
  function draw(){
    const [w,h]=size();backend.clear();project(w,h,false);lastProjection.set(xyz);backend.draw(xyz,colors);
    if(view.mirror){project(w,h,true);backend.draw(xyz,colors);}
    draws++;
  }
  function pick(x,y){
    const box=canvas.getBoundingClientRect(),u=(x-box.left)/box.width*2-1,v=1-(y-box.top)/box.height*2;
    const img=view.mirror && u>view.panX*2?xyz:lastProjection;
    let hit=-1,front=Infinity;
    for(let t=0;t<mesh.triangleCount;t++){
      const ai=mesh.indices[t*3]*3,bi=mesh.indices[t*3+1]*3,ci=mesh.indices[t*3+2]*3;
      const a=img[ai],b=img[ai+1],dx=img[bi]-a,dy=img[bi+1]-b,ex=img[ci]-a,ey=img[ci+1]-b;
      const den=dx*ey-dy*ex;if(Math.abs(den)<1e-9)continue;
      const f=((u-a)*ey-(v-b)*ex)/den,g=(dx*(v-b)-dy*(u-a))/den;
      if(f<0||g<0||f+g>1)continue;
      const d=img[ai+2]*(1-f-g)+img[bi+2]*f+img[ci+2]*g;
      if(d<front){front=d;hit=mesh.facePart[t];}
    }
    return hit;
  }
  function centerOf(index,mirror){
    const part=mesh.parts[index],image=mirror?xyz:lastProjection;
    let x=0,y=0;
    for(let k=part.firstVertex;k<part.firstVertex+part.vertexCount;k++){x+=image[k*3];y+=image[k*3+1];}
    return [(x/part.vertexCount+1)/2,(1-y/part.vertexCount)/2];
  }
  return {get canvas(){return canvas;},get mode(){return mode;},get draws(){return draws;},get level(){return activeLevel;},view,pose,draw,pick,centerOf,reset(){Object.assign(view,{yaw:-.09,pitch:.015,panX:0,panY:0,zoom:1});}};
}
