const identity=Float32Array.of(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1);
function shader(gl,type,src){
  const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
  return s;
}
function program(gl,vert,frag){
  const p=gl.createProgram();gl.attachShader(p,shader(gl,gl.VERTEX_SHADER,vert));gl.attachShader(p,shader(gl,gl.FRAGMENT_SHADER,frag));gl.linkProgram(p);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
  return p;
}
const vertex=`#version 300 es
layout(location=0) in vec3 position;
uniform mat4 bone;
uniform vec3 centre, axis;
uniform vec2 turn;
uniform float size, aspect, zoom;
out vec3 location;
void main(){
  vec3 p=((bone*vec4(position,1.)).xyz-centre)*axis*zoom;
  float x=cos(turn.x)*p.x+sin(turn.x)*p.z,z=-sin(turn.x)*p.x+cos(turn.x)*p.z;
  location=vec3(x,cos(turn.y)*p.y-sin(turn.y)*z,sin(turn.y)*p.y+cos(turn.y)*z);
  gl_Position=vec4(location.x/aspect,location.y,-location.z*.35,1.);
  gl_PointSize=size;
}`;
const fragment=`#version 300 es
precision highp float;
in vec3 location;uniform vec3 colour;uniform bool marker;uniform float opacity;out vec4 outColor;
void main(){
  if(marker){float d=length(gl_PointCoord-.5);if(d>.5)discard;outColor=vec4(colour*(d>.4?.68:1.),1.);return;}
  vec3 n=normalize(cross(dFdx(location),dFdy(location)));
  float l=.38+.62*abs(dot(n,normalize(vec3(-.36,.50,.73))));
  outColor=vec4(colour*l,opacity);
}`;

export function colour(v){
  const t=Math.min(1,Math.abs(v)/3), base=[.83,.83,.77],end=v<0?[.18,.63,.90]:[1.,.39,.18];
  return base.map((a,i)=>a+(end[i]-a)*t);
}
export function anatomyView(canvas,view,meta,buffer,poses,locations){
  let gl=canvas.getContext('webgl2',{antialias:true,alpha:false});
  if(!gl){canvas.setAttribute('aria-label','3D graphics unavailable. The signal values and controls remain available.');return {draw(){},available:false};}
  const p=program(gl,vertex,fragment);
  const u=Object.fromEntries(['bone','centre','axis','turn','size','aspect','zoom','colour','marker','opacity'].map(n=>[n,gl.getUniformLocation(p,n)]));
  function bind(positions,indices){
    const vao=gl.createVertexArray();gl.bindVertexArray(vao);
    const v=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,v);gl.bufferData(gl.ARRAY_BUFFER,positions,gl.STATIC_DRAW);
    gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(0);
    if(indices){const f=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,f);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);}
    return vao;
  }
  const hand=meta.parts.filter(a=>a.view==='hand');
  const minima=[Infinity,Infinity,Infinity],maxima=[-Infinity,-Infinity,-Infinity];
  const parts=meta.parts.filter(o=>o.view===view).map(o=>{
    const v=Float32Array.from(new Int16Array(buffer,o.byteOffset,o.points*3),n=>n/meta.scale_per_mm);
    if(view==='muscle')for(let j=0;j<v.length;j++){
      const axis=j%3;minima[axis]=Math.min(minima[axis],v[j]);maxima[axis]=Math.max(maxima[axis],v[j]);
    }
    const i=new Uint16Array(buffer,o.byteOffset+v.length*2,o.faces*3);
    return {...o,vao:bind(v,i),joint:hand.indexOf(o)};
  });
  const scalp=bind(Float32Array.from(locations.flatMap(([x,y,z])=>[78*y,-80-106*x,1538+105*z])));
  const centreOfAxis=i=>(minima[i]+maxima[i])/2;
  const muscleRadius=.55*Math.max(...maxima.map((v,i)=>v-minima[i]));
  let drag=null, yaw=view==='muscle'?-.48:view==='head'?-.3:.64, tilt=view==='head'?.34:.10, redraw=()=>{};
  canvas.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{if(!drag)return; yaw+=(e.clientX-drag[0])*.012;tilt=Math.max(-1.45,Math.min(1.45,tilt+(e.clientY-drag[1])*.009));drag=[e.clientX,e.clientY];redraw();});
  for(const name of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(name,()=>{drag=null;});
  canvas.addEventListener('keydown',e=>{
    const v={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
    if(!v)return;e.preventDefault();yaw+=v[0];tilt=Math.max(-1.45,Math.min(1.45,tilt+v[1]));redraw();
  });
  function draw(row,state){
    redraw=()=>draw(row,state);
    const rect=canvas.getBoundingClientRect(),dpr=Math.min(1.7,window.devicePixelRatio||1);
    const w=Math.max(1,Math.round(rect.width*dpr)),h=Math.max(1,Math.round(rect.height*dpr));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    gl.viewport(0,0,w,h);gl.clearColor(.067,.100,.106,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.useProgram(p);
    gl.uniform1f(u.opacity,1);
    gl.uniform2f(u.turn,yaw,tilt);gl.uniform1f(u.aspect,w/h);gl.uniform1f(u.zoom,Math.min(w/h,1)/(view==='head'?132:96));
    if(view==='muscle'){
      gl.uniform1f(u.zoom,Math.min(w/h,1)/muscleRadius);
      gl.uniform3fv(u.centre,[centreOfAxis(0),centreOfAxis(2),-centreOfAxis(1)]);
      gl.uniform3fv(u.axis,[state.side==='right'?-1:1,1,1]);
      gl.uniformMatrix4fv(u.bone,false,new Float32Array([1,0,0,0,0,0,-1,0,0,1,0,0,0,0,0,1]));
      gl.uniform1i(u.marker,0);
      const selected=parts.filter(o=>o.channel===state.channel && Number.isFinite(state.amplitude));
      const intensity=Number.isFinite(state.amplitude)?Math.min(1,Math.log1p(Math.max(0,state.amplitude))/Math.log(7)):0;
      gl.uniform3fv(u.colour,[.45+.55*intensity,.59-.12*intensity,.56-.42*intensity]);
      const drawPart=o=>{gl.bindVertexArray(o.vao);gl.drawElements(gl.TRIANGLES,o.faces*3,gl.UNSIGNED_SHORT,0);};
      for(const o of selected)drawPart(o);
      gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
      for(const o of parts){
        if(selected.includes(o))continue;
        const bone=o.channel==='bone';
        gl.uniform1f(u.opacity,bone?.30:.085);
        gl.uniform3fv(u.colour,bone?[.81,.83,.76]:[.49,.64,.64]);drawPart(o);
      }
      gl.depthMask(true);gl.disable(gl.BLEND);
      canvas.dataset.coloured=String(selected.length);canvas.dataset.drawn='1';
      return;
    }
    gl.uniform3fv(u.axis,view==='head'?[1,1,1]:[state.side==='left'?-1:1,1,1]);
    // Convert the archive axes (left, posterior, up) to screen axes before rotation.
    gl.uniform1i(u.marker,0);
    const code=meta.codes.indexOf(row.code),step=Math.round(state.amount*meta.steps);
    const flip=view==='head'?1:-1;
    const fromSource=new Float32Array([1,0,0,0,0,0,-flip,0,0,flip,0,0,0,0,0,1]);
    function remap(m){
      const out=new Float32Array(m);
      for(let i=0;i<4;i++){const a=i*4;out[a+1]=flip*m[a+2];out[a+2]=-flip*m[a+1];}
      return out;
    }
    const centre=view==='head'?[0,1536,80]:[-267,-732,-151];
    gl.uniform3fv(u.centre,centre);
    for(const o of parts){
      if(state.hiddenSegments?.has(o.segment))continue;
      const i=((code*(meta.steps+1)+step)*hand.length+o.joint)*16;
      const m=view==='head'?fromSource:remap(poses.subarray(i,i+16));
      gl.uniformMatrix4fv(u.bone,false,m);
      const active=view==='hand' && (row.code==='WH'||o.name.includes('thumb')||o.name.includes(row.code==='UG'?'ring finger':'index finger'));
      gl.uniform3fv(u.colour,state.estimatedSegments?.has(o.segment)?[.44,.70,.86]:view==='head'?[.64,.70,.70]:active?[.95,.74,.44]:[.75,.78,.73]);
      gl.bindVertexArray(o.vao);gl.drawElements(gl.TRIANGLES,o.faces*3,gl.UNSIGNED_SHORT,0);
    }
    if(view==='head'){
      gl.bindVertexArray(scalp);gl.uniform1i(u.marker,1);gl.uniformMatrix4fv(u.bone,false,fromSource);
      for(let i=0;i<locations.length;i++){
        gl.uniform1f(u.size,(i===state.site?14:8)*dpr);gl.uniform3fv(u.colour,colour(row.scalp[state.frame][i]));
        gl.drawArrays(gl.POINTS,i,1);
      }
    }
    canvas.dataset.drawn='1';
  }
  new ResizeObserver(()=>redraw()).observe(canvas);
  return {draw,available:true};
}
