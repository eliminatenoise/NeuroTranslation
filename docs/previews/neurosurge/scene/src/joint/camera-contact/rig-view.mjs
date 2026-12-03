import {bindMovementView} from '../../activity/view-controls.mjs';

const component={5122:Int16Array,5123:Uint16Array,5126:Float32Array};
const sizes={SCALAR:1,VEC3:3,VEC4:4};
function matrix(t=[0,0,0],r=[0,0,0,1],scale=[1,1,1]){
  const [x,y,z,w]=r;
  const m=new Float32Array([1-2*y*y-2*z*z,2*x*y+2*z*w,2*x*z-2*y*w,0,2*x*y-2*z*w,1-2*x*x-2*z*z,2*y*z+2*x*w,0,2*x*z+2*y*w,2*y*z-2*x*w,1-2*x*x-2*y*y,0,...t,1]);
  for(let j=0;j<3;j++)for(let i=0;i<3;i++)m[4*j+i]*=scale[j];return m;
}
function multiply(a,b){
  const o=new Float32Array(16);
  for(let col=0;col<4;col++)for(let row=0;row<4;row++)for(let i=0;i<4;i++)o[row+4*col]+=a[row+4*i]*b[i+4*col];
  return o;
}
const vertex=`#version 300 es
layout(location=0) in vec3 position;
uniform mat4 model;
uniform vec3 center;
uniform float scale,aspect,zoom;
uniform vec2 angle,pan;
out vec3 shown;
void main(){
  vec3 v=((model*vec4(position,1.)).xyz-center)*scale;
  float x=cos(angle.x)*v.x+sin(angle.x)*v.z;
  float z=-sin(angle.x)*v.x+cos(angle.x)*v.z;
  shown=vec3(x,cos(angle.y)*v.y-sin(angle.y)*z,sin(angle.y)*v.y+cos(angle.y)*z);
  vec2 plane=shown.xy*zoom;
  gl_Position=vec4(plane.x/max(aspect,1.)+pan.x,plane.y*min(aspect,1.)+pan.y,-shown.z*.4,1.);
}`;
const fragment=`#version 300 es
precision highp float;
in vec3 shown;
uniform vec3 color;
out vec4 outputColor;
void main(){vec3 n=normalize(cross(dFdx(shown),dFdy(shown)));float light=.40+.60*abs(dot(n,normalize(vec3(-.35,.50,.83))));outputColor=vec4(color*light,1.);}`;
function shader(gl,type,code){
  const s=gl.createShader(type);gl.shaderSource(s,code);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('The browser could not draw the recorded glove geometry.');
  return s;
}
export async function mechanicalView(canvas){
  const response=await fetch(new URL('recorded-hands.glb',import.meta.url));
  if(!response.ok)throw Error('The recorded 3D file could not be opened.');
  const bin=await response.arrayBuffer(),dv=new DataView(bin);
  if(dv.getUint32(0,true)!==0x46546c67||dv.getUint32(4,true)!==2||dv.getUint32(8,true)!==bin.byteLength)throw Error('The recorded 3D file is incomplete.');
  const textLength=dv.getUint32(12,true);
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(bin,20,textLength))),dataAt=28+textLength;
  function access(i){
    const a=doc.accessors[i],v=doc.bufferViews[a.bufferView],T=component[a.componentType];
    const stride=v.byteStride??(sizes[a.type]*T.BYTES_PER_ELEMENT);
    return new T(bin,dataAt+(v.byteOffset??0)+(a.byteOffset??0),a.count*stride/T.BYTES_PER_ELEMENT);
  }
  const gl=canvas.getContext('webgl2',{antialias:true,alpha:false});
  if(!gl)throw Error('This browser needs WebGL 2 to display the model. The model download and readings are still available.');
  function prepareGraphics(){
    const program=gl.createProgram();gl.attachShader(program,shader(gl,gl.VERTEX_SHADER,vertex));gl.attachShader(program,shader(gl,gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('3D graphics could not start.');
    gl.useProgram(program);
    const loc=Object.fromEntries(['model','color','angle','pan','aspect','scale','zoom','center'].map(n=>[n,gl.getUniformLocation(program,n)]));
    const meshes=doc.meshes.map(item=>{
      const p=item.primitives[0],pos=access(p.attributes.POSITION),index=access(p.indices),vao=gl.createVertexArray();
      gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,pos,gl.STATIC_DRAW);
      const accessor=doc.accessors[p.attributes.POSITION],view=doc.bufferViews[accessor.bufferView];
      gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,accessor.componentType,false,view.byteStride??0,0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,index,gl.STATIC_DRAW);
      return {vao,count:index.length,color:doc.materials[p.material].pbrMetallicRoughness.baseColorFactor.slice(0,3)};
    });
    return {loc,meshes};
  }
  let graphics=prepareGraphics();
  const anim=doc.animations[0],motion=doc.nodes.map(()=>({}));
  for(const c of anim.channels)motion[c.target.node][c.target.path]=access(anim.samplers[c.sampler].output);
  const extra=doc.scenes[0].extras;let frame=0,side='both',yaw=0,pitch=-.20;
  function draw(){
    if(!graphics||gl.isContextLost()||!canvas.clientWidth||!canvas.clientHeight)return;
    const {loc,meshes}=graphics;
    const {zoom,panX,panY}=controls.state;
    const ratio=Math.min(2,window.devicePixelRatio||1),w=Math.round(canvas.clientWidth*ratio),h=Math.round(canvas.clientHeight*ratio);
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    gl.viewport(0,0,w,h);gl.enable(gl.DEPTH_TEST);gl.clearColor(.045,.094,.115,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(loc.aspect,w/h);gl.uniform1f(loc.scale,1.92/extra.span);gl.uniform1f(loc.zoom,zoom);gl.uniform2f(loc.angle,yaw,pitch);gl.uniform3fv(loc.center,extra.center);
    // Movement controls store CSS pixels. The shader pans in clip coordinates.
    gl.uniform2f(loc.pan,2*panX/canvas.clientWidth,-2*panY/canvas.clientHeight);
    function drawNode(i,parent){
      const n=doc.nodes[i];if(side!=='both'&&n.name.includes('/')&&!n.name.startsWith(side+'/'))return;
      const a=motion[i],tr=a.translation?.subarray(frame*3,frame*3+3)??n.translation,rot=a.rotation?.subarray(frame*4,frame*4+4)??n.rotation;
      const world=multiply(parent,matrix(tr,rot,n.scale));
      if(n.mesh!==undefined){const mesh=meshes[n.mesh];gl.uniformMatrix4fv(loc.model,false,world);gl.uniform3fv(loc.color,mesh.color);gl.bindVertexArray(mesh.vao);gl.drawElements(gl.TRIANGLES,mesh.count,gl.UNSIGNED_SHORT,0);}
      for(const child of n.children??[])drawNode(child,world);
    }
    for(const i of doc.scenes[0].nodes)drawNode(i,matrix());
    canvas.dataset.drawn=String(frame);canvas.dataset.parts=String(meshes.length);
  }
  const controls=bindMovementView(canvas,{
    enabled:()=>!!graphics&&!gl.isContextLost(),
    draw,
    orbit(dx,dy){
      yaw+=dx*Math.PI/180;
      pitch=Math.max(-1.5,Math.min(1.5,pitch+dy*Math.PI/180));
      draw();
    },
    home(){yaw=0;pitch=-.20;draw();}
  });
  // A canvas drag belongs to the rig. End the browser touch gesture here so
  // Chromium can deliver the next tap to the nearby view controls.
  canvas.addEventListener('touchmove',event=>{
    if(event.cancelable)event.preventDefault();
  },{passive:false});
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();
    graphics=null;
    controls.cancel();
    delete canvas.dataset.drawn;
  });
  canvas.addEventListener('webglcontextrestored',()=>{
    graphics=prepareGraphics();
    draw();
  });
  new ResizeObserver(draw).observe(canvas);draw();
  return {frames:extra.frames,show(t,which){if(!Number.isInteger(t)||t<0||t>=extra.frames||!['both','left','right'].includes(which))return;frame=t;side=which;draw();}};
}
