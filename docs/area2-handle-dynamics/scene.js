/* Perspective projection of the two recorded axes. Height belongs to the schematic display. */
(function (global) {
  'use strict';
  const tau = 2 * Math.PI;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const nice = n => {
    const power = 10 ** Math.floor(Math.log10(n));
    return ([1, 2, 5, 10].find(v => v >= n / power) || 10) * power;
  };
  class HandleScene {
    constructor(canvas, scaleLabel) {
      this.canvas = canvas; this.ctx = canvas.getContext('2d');
      if (!this.ctx) throw Error('The browser could not start the 2D drawing canvas.');
      this.scaleLabel = scaleLabel; this.mode = 'orbit'; this.points = new Map(); this.modified = false;
      this.home();
      this.listen();
      this.resize = new ResizeObserver(() => this.render()); this.resize.observe(canvas);
    }
    home() {
      this.yaw = -.28; this.elevation = .83; this.zoom = 1; this.px = 0; this.py = 0; this.modified = false; this.render();
    }
    update(data, step) {
      this.data = data; this.step = step;
      const all = [...data.history, ...data.recorded, ...data.sim, ...data.baseline, [0, 0]];
      const min = axis => Math.min(...all.map(p => p[axis]));
      const max = axis => Math.max(...all.map(p => p[axis]));
      this.cx = (max(0) + min(0)) / 2; this.cy = (max(1) + min(1)) / 2;
      this.span = Math.max(.65, max(0)-min(0), max(1)-min(1));
      this.interval = nice(this.span / 8);
      this.render();
    }
    project(x, y, z=0) {
      x -= this.cx; y -= this.cy;
      const c = Math.cos(this.yaw), s = Math.sin(this.yaw), e = Math.sin(this.elevation), f = Math.cos(this.elevation);
      const right = c*x-s*y, away = s*x+c*y;
      const depth = this.span*4.5 + away*f-z*e;
      const factor = this.scale * this.span*4.5 / Math.max(this.span*.45, depth);
      return [this.width*.50+this.px+factor*right, this.height*.51+this.py-factor*(away*e+z*f), depth];
    }
    path(vertices, colour, width, fill, dash=[]) {
      const ctx=this.ctx;ctx.beginPath();
      vertices.forEach((v,i)=>i?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1]));
      if (fill) {ctx.closePath();ctx.fillStyle=fill;ctx.fill();}
      if (colour) {ctx.lineWidth=width;ctx.strokeStyle=colour;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);}
    }
    poly(world, fill, stroke) { this.path(world.map(p=>this.project(...p)),stroke,1,fill); }
    line(points, colour, width=1,dash=[]) {this.path(points.map(p=>this.project(...p)),colour,width,null,dash);}
    dot(point, radius, fill, stroke) {
      const [x,y]=this.project(...point),ctx=this.ctx;ctx.beginPath();ctx.arc(x,y,radius,0,tau);ctx.fillStyle=fill;ctx.fill();
      if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1.5;ctx.stroke();}
    }
    label(text,point,dx,dy,colour) {
      const [x,y]=this.project(...point),ctx=this.ctx;ctx.font='600 11px Arial, sans-serif';ctx.textAlign='left';
      ctx.lineWidth=3;ctx.strokeStyle='#183537';ctx.strokeText(text,x+dx,y+dy);ctx.fillStyle=colour;ctx.fillText(text,x+dx,y+dy);
    }
    cylinder(x,y,r,z,height,material) {
      const count=32,ring=h=>Array.from({length:count},(_,i)=>[x+r*Math.cos(i*tau/count),y+r*Math.sin(i*tau/count),h]);
      const low=ring(z),high=ring(z+height),faces=[];
      for(let i=0;i<count;i++){
        const j=(i+1)%count,a=(i+.5)*tau/count;
        const depth=this.project((low[i][0]+low[j][0])/2,(low[i][1]+low[j][1])/2,z)[2];
        const lighting=.63+.26*Math.cos(a-2.4)+.09*Math.cos(3*a);
        const colour='rgb('+material.map(v=>Math.round(clamp(v*lighting,0,255))).join(',')+')';
        faces.push({depth,colour,world:[low[i],low[j],high[j],high[i]]});
      }
      faces.sort((a,b)=>b.depth-a.depth).forEach(face=>this.poly(face.world,face.colour));
      this.poly(high,'rgb('+material.map(v=>Math.min(255,Math.round(v*1.08))).join(',')+')','#647875');
    }
    handle(point) {
      const [x,y]=point,r=this.span*.031,h=this.span*.13;
      this.cylinder(x,y,r*1.26,0,h*.12,[193,151,87]);
      this.cylinder(x,y,r*.90,h*.12,h*.69,[150,165,160]);
      for (const k of [.28,.40,.52,.64]) this.cylinder(x,y,r*.93,h*k,h*.034,[83,104,100]);
      this.cylinder(x,y,r*1.04,h*.80,h*.12,[193,204,193]);
      this.cylinder(x,y,r*.67,h*.92,h*.016,[217,174,105]);
    }
    render() {
      if(!this.data)return;
      const canvas=this.canvas,ctx=this.ctx,box=canvas.getBoundingClientRect();
      if(!box.width||!box.height)return;
      const dpr=window.devicePixelRatio||1,w=box.width,h=box.height;
      const cw=Math.round(w*dpr),ch=Math.round(h*dpr);
      if(canvas.width!==cw||canvas.height!==ch){canvas.width=cw;canvas.height=ch;}
      this.width=w;this.height=h;this.scale=Math.min(w*.64,h*.92)/this.span*this.zoom;
      ctx.setTransform(cw/w,0,0,ch/h,0,0);ctx.clearRect(0,0,w,h);ctx.lineJoin='round';ctx.lineCap='round';
      const bg=ctx.createRadialGradient(w*.52,h*.38,4,w*.5,h*.5,Math.max(w,h)*.65);bg.addColorStop(0,'#284848');bg.addColorStop(1,'#10262a');ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
      const t=this.interval,wx=Math.ceil((this.span*.70)/t)*t,wy=Math.ceil((this.span*.69)/t)*t;
      const loX=Math.floor((this.cx-wx)/t)*t,hiX=Math.ceil((this.cx+wx)/t)*t;
      const loY=Math.floor((this.cy-wy)/t)*t,hiY=Math.ceil((this.cy+wy)/t)*t,z=-this.span*.026;
      const corners=[[loX,loY],[hiX,loY],[hiX,hiY],[loX,hiY]];
      this.poly(corners.map(p=>[...p,z]),'#102e31');
      const edges=corners.map((p,i)=>({p,q:corners[(i+1)%4]}));
      edges.sort((a,b)=>this.project(...b.p)[2]-this.project(...a.p)[2]).forEach(({p,q})=>this.poly([[...p,z],[...q,z],q,p],'#2e5353','#274748'));
      this.poly(corners,'#284b4c','#598481');
      for(let i=Math.round(loX/t);i<=Math.round(hiX/t);i++) this.line([[i*t,loY],[i*t,hiY]],i===0?'#648b84':'#426866',i===0?1.25:.7);
      for(let i=Math.round(loY/t);i<=Math.round(hiY/t);i++) this.line([[loX,i*t],[hiX,i*t]],i===0?'#648b84':'#426866',i===0?1.25:.7);
      const d=this.data,up=this.span*.002;
      this.line([...d.history,[0,0]],'#a2b6a8',1.8,[2,4]);
      if(d.changed)this.line(d.baseline.map(p=>[...p,up]),'#bed0c4',1.8,[2,5]);
      for(const [points,colour,dash] of [[d.recorded,'#ffbf62',[7,4]],[d.sim,'#67e2cf',[]]]){
        this.line(points.map(p=>[...p,up]),'#123f3d',5.4);
        this.line(points.map(p=>[...p,up*2]),colour,3.2,dash);
        points.slice(1).forEach((p,i)=>this.dot([...p,up*2],i+1===this.step?4:2.7,colour,'#214343'));
      }
      const orig=[0,0,up*2];this.dot(orig,4,'#f3f4de','#1d383a');this.label('Issue',orig,6,15,'#fffde1');
      const measured=d.recorded[this.step],sim=d.sim[this.step];
      this.handle(measured);
      const [sx,sy]=this.project(...sim,up*3);ctx.beginPath();ctx.arc(sx,sy,7,0,tau);ctx.lineWidth=2.8;ctx.strokeStyle='#6cf5d9';ctx.stroke();
      ctx.font='600 11px Arial, sans-serif';const ox=w-52,oy=h-37;const root=this.project(this.cx,this.cy,0);
      for(const [a,b,k] of [[1,0,'X'],[0,1,'Y']]){
        const to=this.project(this.cx+a*this.span*.1,this.cy+b*this.span*.1,0);
        const x=to[0]-root[0],y=to[1]-root[1],length=Math.hypot(x,y)||1,ux=x/length,uy=y/length;
        this.path([[ox,oy],[ox+18*ux,oy+18*uy]],'#c5dcd0',1.5);ctx.fillStyle='#e4efdf';ctx.textAlign='center';ctx.fillText(k,ox+26*ux,oy+26*uy+3);
      }
      this.scaleLabel.textContent='Source XY · grid '+Number(t.toPrecision(3))+' mm';
    }
    orbit(dx,dy){this.modified=true;this.yaw+=dx*.009;this.elevation=clamp(this.elevation+dy*.008,.16,Math.PI*.492);this.render();}
    pan(dx,dy){this.modified=true;this.px=clamp(this.px+dx,-this.width*1.5,this.width*1.5);this.py=clamp(this.py+dy,-this.height*1.5,this.height*1.5);this.render();}
    zoomBy(factor){this.modified=true;this.zoom=clamp(this.zoom*factor,.32,7);this.render();}
    listen(){
      const c=this.canvas,points=this.points;
      c.addEventListener('wheel',e=>{e.preventDefault();this.zoomBy(Math.exp(-clamp(e.deltaY,-250,250)*.002));},{passive:false});
      c.addEventListener('pointerdown',e=>{if(e.button!==0&&e.button!==1&&e.button!==2)return;c.focus({preventScroll:true});this.tap=points.size?null:{id:e.pointerId,x:e.clientX,y:e.clientY};points.set(e.pointerId,[e.clientX,e.clientY]);c.setPointerCapture(e.pointerId);});
      c.addEventListener('contextmenu',e=>e.preventDefault());
      c.addEventListener('pointermove',e=>{
        if(!points.has(e.pointerId))return;
        if(this.tap&&Math.hypot(e.clientX-this.tap.x,e.clientY-this.tap.y)>4)this.tap=null;
        const before=[...points.values()],old=points.get(e.pointerId),now=[e.clientX,e.clientY];points.set(e.pointerId,now);
        if(points.size===1){if(this.mode==='pan'||e.shiftKey||(e.buttons&6))this.pan(now[0]-old[0],now[1]-old[1]);else this.orbit(now[0]-old[0],now[1]-old[1]);}
        else if(points.size===2){const after=[...points.values()],sep=p=>Math.hypot(p[1][0]-p[0][0],p[1][1]-p[0][1]);if(sep(before)>1&&sep(after)>1)this.zoomBy(sep(after)/sep(before));this.pan((now[0]-old[0])/2,(now[1]-old[1])/2);}
      });
      const release=e=>{
        if(e.type==='pointerup'&&this.tap?.id===e.pointerId&&this.data){
          const rect=c.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
          const hits=[...this.data.recorded,...this.data.sim].map((p,i)=>{const q=this.project(...p);return {step:i%6,dist:Math.hypot(q[0]-x,q[1]-y)};}).sort((a,b)=>a.dist-b.dist);
          if(hits[0].dist<=15)c.dispatchEvent(new CustomEvent('handle-step',{detail:hits[0].step}));
        }
        this.tap=null;points.delete(e.pointerId);
      };for(const name of ['pointerup','pointercancel','lostpointercapture'])c.addEventListener(name,release);
      c.addEventListener('keydown',e=>{
        const delta={ArrowLeft:[-16,0],ArrowRight:[16,0],ArrowUp:[0,-16],ArrowDown:[0,16]}[e.key];
        if(delta){e.preventDefault();(e.shiftKey?this.pan:this.orbit).call(this,...delta);}
        else if(['+','=','-','_','Home'].includes(e.key)){e.preventDefault();if(e.key==='Home')this.home();else this.zoomBy(['+','='].includes(e.key)?1.2:1/1.2);}
      });
    }
  }
  global.HandleScene=HandleScene;
})(globalThis);
