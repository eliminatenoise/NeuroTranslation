'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const ns = 'http://www.w3.org/2000/svg';
  const lab = {history:'#9cb9be', recorded:'#fff4be', model:'#6ef1be', ordinary:'#ffac92', axes:'#94bdcf'};
  const svg = (tag, attrs, dest, value) => {
    const el = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([k,v]) => el.setAttribute(k, v));
    if (value !== undefined) el.textContent = value;
    dest.append(el);
    return el;
  };
  const num = value => Math.abs(value)<0.0005 ? '0.000' : value.toFixed(3).replace('-', '−');
  const pair = pt => pt.map(num).join(', ');
  const distance = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1]);
  const displayDistance = d => d < .0005 ? '<0.001 mm' : num(d)+' mm';
  let record, state, bound, custom, scheduled=false;
  const byTrial = new Map((globalThis.FrameExamples || []).map(e=>[String(e.trial),e]));
  function limits(sample) {
    const rows=sample.past_mm;
    const pts=[[0,0],...rows,...(sample.measured_mm || [])];
    for (const population of ['han','human','joint']) for (const mode of ['direct','physics']) {
      pts.push(...FrameForecast.predict(rows,{population,mode}).path);
    }
    // Bound the ordinary model at every angle. Its sensor-coordinate output is affine
    // in sin(angle) and cos(angle) before the inverse rotation preserves its length.
    let radius=0;
    for (const reflect of [false,true]) {
      const paths=[0,90,180].map(angle=>FrameForecast.transform(
        FrameForecast.predict(rows,{angle,reflect}).originalLinear,angle,reflect));
      for (let k=0;k<5;k++) {
        const a=paths[0][k], b=paths[1][k], c=paths[2][k];
        const center=a.map((v,j)=>(v+c[j])/2);
        radius=Math.max(radius,Math.hypot(...center)+Math.hypot(
          a[0]-center[0],a[1]-center[1],b[0]-center[0],b[1]-center[1]));
      }
    }
    pts.push([radius,radius],[-radius,-radius]);
    const x=pts.map(p=>p[0]), y=pts.map(p=>p[1]);
    const minX=Math.min(...x),maxX=Math.max(...x),minY=Math.min(...y),maxY=Math.max(...y);
    return {cx:(minX+maxX)/2,cy:(minY+maxY)/2,dx:Math.max(.1,maxX-minX),dy:Math.max(.1,maxY-minY)};
  }
  function niceStep(target) {
    const unit=10**Math.floor(Math.log10(target));
    return [1,2,5,10].find(v=>v*unit>=target)*unit;
  }
  function arrow(dest,x,y,ex,ey,label,color,size=6) {
    const dx=ex-x,dy=ey-y,norm=Math.hypot(dx,dy),u=dx/norm,v=dy/norm;
    svg('line',{x1:x,y1:y,x2:ex,y2:ey,stroke:color,'stroke-width':1.8},dest);
    svg('path',{d:'M '+(ex-size*u-size*.5*v)+' '+(ey-size*v+size*.5*u)+' L '+ex+' '+ey+' L '+(ex-size*u+size*.5*v)+' '+(ey-size*v-size*.5*u),
      fill:'none',stroke:color,'stroke-width':1.8},dest);
    svg('text',{x:ex+10*u,y:ey+9*v+3,'text-anchor':'middle',fill:color,'font-size':12},dest,label);
  }
  function drawDial(angle,reflect) {
    const g=byId('dial-graphic');g.replaceChildren();
    svg('circle',{cx:71,cy:71,r:59,fill:'#e6eee3',stroke:'#b8c9b7'},g);
    for(let i=0;i<36;i++){
      const t=i*Math.PI/18,r=i%3?56:52;
      svg('line',{x1:71+r*Math.cos(t),y1:71+r*Math.sin(t),x2:71+59*Math.cos(t),y2:71+59*Math.sin(t),
        stroke:i%3?'#afbcaf':'#67806f','stroke-width':1.2},g);
    }
    const axes=FrameForecast.transform([[1,0],[0,1]],angle,reflect,true);
    for(let j=0;j<2;j++){
      const [x,y]=axes[j];
      arrow(g,71,71,71+37*x,71-37*y,j?'Y′':'X′',j?'#445e67':'#166c50',5);
    }
    svg('circle',{cx:71,cy:71,r:3.5,fill:'#294c40'},g);
    const dial=byId('dial');dial.setAttribute('aria-valuenow',angle);dial.setAttribute('aria-valuetext',angle+' degrees'+(reflect?', X reflected':''));
  }
  function chart(angle,reflect,idx) {
    const view=byId('plot'),g=byId('chart');g.replaceChildren();
    const W=Math.max(208,Math.round(view.getBoundingClientRect().width));
    const H=W<480?Math.max(245,Math.min(330,W*.76)):Math.min(420,Math.max(304,W*.53));
    view.setAttribute('viewBox',`0 0 ${W} ${H}`);
    const l=48,r=26,t=25,b=37,pw=W-l-r,ph=H-t-b;
    const scale=Math.min(pw/(1.17*bound.dx),ph/(1.17*bound.dy));
    const X=x=>l+pw/2+(x-bound.cx)*scale, Y=y=>t+ph/2-(y-bound.cy)*scale;
    const tick=niceStep(Math.max(38,Math.min(67,pw/5))/scale);
    const edge={left:bound.cx-pw/2/scale,right:bound.cx+pw/2/scale,bottom:bound.cy-ph/2/scale,top:bound.cy+ph/2/scale};
    const tickLabel=v=>Number(v.toPrecision(3)).toString().replace('-', '−');
    for(let k=Math.ceil(edge.left/tick-1e-10);k<=Math.floor(edge.right/tick+1e-10);k++){
      const x=X(k*tick);svg('line',{x1:x,y1:t,x2:x,y2:H-b,stroke:k?'#2b4951':'#64838a','stroke-width':k?1:1.3},g);
      svg('text',{x,y:H-b+17,'text-anchor':'middle',fill:'#c1d3d3','font-size':11},g,tickLabel(k*tick));
    }
    for(let k=Math.ceil(edge.bottom/tick-1e-10);k<=Math.floor(edge.top/tick+1e-10);k++){
      const y=Y(k*tick);svg('line',{x1:l,y1:y,x2:W-r,y2:y,stroke:k?'#2b4951':'#64838a','stroke-width':k?1:1.3},g);
      svg('text',{x:l-8,y:y+4,'text-anchor':'end',fill:'#c1d3d3','font-size':11},g,tickLabel(k*tick));
    }
    svg('text',{x:l,y:t-8,fill:'#c1d3d3','font-size':11},g,'Lab Y (mm)');
    svg('text',{x:W-r,y:H-3,fill:'#c1d3d3','font-size':11,'text-anchor':'end'},g,'Lab X (mm)');
    const line=(points,color,dash,width,kind)=>{
      const d=points.map((p,i)=>(i?'L':'M')+X(p[0])+' '+Y(p[1])).join(' ');
      svg('path',{d,fill:'none',stroke:color,'stroke-width':width,'stroke-linejoin':'round','stroke-linecap':'round','stroke-dasharray':dash,'data-series':kind},g);
    };
    const origin=[0,0];
    line([...record.past_mm,origin],lab.history,'1 5',2,'history');
    for(const p of record.past_mm)svg('circle',{cx:X(p[0]),cy:Y(p[1]),r:2.2,fill:lab.history},g);
    line([origin,...state.originalLinear],lab.ordinary,'7 5',2.2,'han-linear');
    line([origin,...state.path],lab.model,'none',3,'selected');
    if(record.measured_mm){
      line([origin,...record.measured_mm],lab.recorded,'none',1.4,'recorded');
      for(let k=0;k<5;k++){
        const p=record.measured_mm[k],c=svg('circle',{cx:X(p[0]),cy:Y(p[1]),r:k===idx?4.9:3.4,fill:lab.recorded,stroke:'#102c36','stroke-width':1.1,'data-step':k+1,'data-kind':'recorded'},g);
        svg('title',{},c,'Recorded, +'+20*(k+1)+' ms, '+pair(p)+' mm');
      }
    }
    const p=state.path[idx],q=state.originalLinear[idx],ex=X(p[0]),ey=Y(p[1]);
    svg('path',{d:`M ${ex} ${ey-5} L ${ex+5} ${ey} L ${ex} ${ey+5} L ${ex-5} ${ey} Z`,fill:lab.model,stroke:'#102c36','stroke-width':1,'data-kind':'model'},g);
    svg('rect',{x:X(q[0])-3.5,y:Y(q[1])-3.5,width:7,height:7,fill:lab.ordinary,stroke:'#102c36','stroke-width':1,'data-kind':'han-linear'},g);
    svg('circle',{cx:X(0),cy:Y(0),r:4,fill:'#102c36',stroke:'#f2f7ed','stroke-width':1.5},g);
    byId('svg-desc').textContent='Laboratory coordinates in millimetres. '+(record.measured_mm?'Recorded position '+pair(record.measured_mm[idx])+'. ':'')+'Model position '+pair(p)+'. Han linear position '+pair(q)+' at +'+20*(idx+1)+' milliseconds.';
  }
  function render(){
    scheduled=false;if(!record)return;
    const angle=Number(byId('angle').value),reflect=byId('reflect').checked,idx=Number(byId('step').value)-1;
    const population=byId('population').value,mode=byId('head').value;
    state=FrameForecast.predict(record.past_mm,{population,mode,angle,reflect});
    const ref=FrameForecast.predict(record.past_mm,{population,mode});
    const n=state.horizonsMs[idx],obs=record.measured_mm?record.measured_mm[idx]:null;
    byId('display-time').textContent='+'+n+' ms';byId('step').setAttribute('aria-valuetext',n+' milliseconds after issue');
    byId('miss').textContent=obs?num(distance(obs,state.path[idx]))+' mm':'No outcome';
    byId('base-miss').textContent=obs?num(distance(obs,state.originalLinear[idx]))+' mm':'No outcome';
    byId('observation-key').hidden=!obs;
    byId('angle-value').textContent=angle+'°';drawDial(angle,reflect);chart(angle,reflect,idx);
    const m=displayDistance(distance(ref.path[idx],state.path[idx])),b=displayDistance(distance(ref.originalLinear[idx],state.originalLinear[idx]));
    byId('frame-result').textContent=`At +${n} ms, turning the axes moved the selected forecast by ${m} and the Han linear forecast by ${b} from their original-frame positions.`;
    const tbody=byId('table');tbody.replaceChildren();
    for(let k=0;k<5;k++){
      const row=tbody.insertRow();
      [`+${20*(k+1)} ms`,record.measured_mm?pair(record.measured_mm[k]):'—',pair(state.path[k]),pair(state.originalLinear[k])].forEach((v,j)=>{
        const el=document.createElement(j?'td':'th');if(!j)el.scope='row';el.textContent=v;row.append(el);
      });
      if(k===idx)row.dataset.selected='true';
    }
  }
  function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(render);}}
  function choose(obj,isCustom){
    const nextBound=limits(obj);
    record=obj;bound=nextBound;
    byId('source-name').textContent=isCustom?'Local history · no measured future':'Han · 7 Dec 2017 · '+obj.issue_s.toFixed(3)+' s';
    byId('input-error').textContent='';render();
  }
  function setAngle(v){byId('angle').value=Math.max(-180,Math.min(180,Math.round(v)));schedule();}
  try {
    if(!globalThis.FrameWeights?.fits)throw new Error('The fitted weights did not load.');
    if(!globalThis.FrameForecast)throw new Error('The forecast library did not load.');
    if(byTrial.size!==4)throw new Error('The recorded examples did not load.');
    if(globalThis.FrameDistribution==='offline'||location.protocol==='file:')byId('offline').hidden=true;
    const sample=byId('sample');sample.replaceChildren();
    for(const [id,rec] of byTrial)sample.add(new Option('Trial '+id+' · '+rec.event.replace(' trial',''),id));
    sample.value='152';choose(byTrial.get('152'),false);
    sample.disabled=false;byId('dial').setAttribute('aria-disabled','false');byId('dial').tabIndex=0;
    sample.onchange=()=>choose(sample.value==='custom'?custom:byTrial.get(sample.value), sample.value==='custom');
    for(const id of ['head','population','reflect'])byId(id).addEventListener('change',schedule);
    for(const id of ['angle','step'])byId(id).addEventListener('input',schedule);
    document.querySelectorAll('[data-angle]').forEach(el=>el.onclick=()=>setAngle(Number(el.dataset.angle)));
    byId('reset-axes').onclick=()=>{byId('reflect').checked=false;setAngle(0);};
    const dial=byId('dial');let drag=null;
    function polar(e){const r=dial.getBoundingClientRect();return Math.atan2(r.y+r.height/2-e.clientY,e.clientX-(r.x+r.width/2))*180/Math.PI;}
    dial.onpointerdown=e=>{if(e.button!==0||!e.isPrimary)return;e.preventDefault();dial.focus();dial.setPointerCapture(e.pointerId);drag={pointer:e.pointerId,last:polar(e),angle:Number(byId('angle').value)};};
    dial.onpointermove=e=>{if(!drag||e.pointerId!==drag.pointer)return;const a=polar(e);let delta=(a-drag.last+540)%360-180;drag.last=a;drag.angle+=byId('reflect').checked?-delta:delta;drag.angle=(drag.angle+540)%360-180;setAngle(drag.angle);};
    dial.onpointerup=dial.onpointercancel=dial.onlostpointercapture=()=>{drag=null;};
    dial.onkeydown=e=>{let v=Number(byId('angle').value);const d=e.shiftKey?10:1;if(e.key==='ArrowRight'||e.key==='ArrowUp')v+=d;else if(e.key==='ArrowLeft'||e.key==='ArrowDown')v-=d;else if(e.key==='Home')v=0;else if(e.key==='End')v=180;else return;e.preventDefault();setAngle(v);};
    byId('custom-form').onsubmit=e=>{e.preventDefault();try{
      const data=JSON.parse(byId('custom').value);
      const trial={past_mm:data,measured_mm:null};choose(trial,true);custom=trial;
      if(!Array.from(sample.options).some(o=>o.value==='custom'))sample.add(new Option('Local history','custom'));
      sample.value='custom';
    }catch(err){byId('input-error').textContent=err instanceof SyntaxError?'Enter a JSON array of ten [X, Y] pairs.':err.message;}};
    byId('fill-example').onclick=()=>{byId('custom').value=JSON.stringify(record.past_mm);byId('custom').focus();};
    byId('plot').onclick=e=>{
      const cursor=byId('plot').createSVGPoint();cursor.x=e.clientX;cursor.y=e.clientY;
      const where=cursor.matrixTransform(byId('plot').getScreenCTM().inverse());
      const points=Array.from(byId('chart').querySelectorAll('[data-step]'));
      const near=points.map(el=>[el,Math.hypot(where.x-Number(el.getAttribute('cx')),where.y-Number(el.getAttribute('cy')))]).sort((a,b)=>a[1]-b[1])[0];
      if(near && near[1]<15){byId('step').value=near[0].dataset.step;schedule();}
    };
    if(globalThis.ResizeObserver)new ResizeObserver(schedule).observe(byId('plot').parentElement);else window.addEventListener('resize',schedule);
  }catch(error){
    for(const el of document.querySelectorAll('main input, main select, main textarea, main button'))el.disabled=true;
    byId('dial').tabIndex=-1;byId('dial').setAttribute('aria-disabled','true');
    const f=byId('failure');f.hidden=false;
    f.textContent=error.message+' Reload the page to try again. For the offline edition, extract the entire ZIP and open index.html.';
  }
})();
