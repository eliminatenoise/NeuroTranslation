export const targetPositions = Object.freeze({
  Centre: [.5,.5], Left: [.28,.5], Right: [.72,.5], Upper: [.5,.28], Lower: [.5,.72]
});
const radius = [.115,.155];

export function createTargetState() {
  let position = targetPositions.Centre;
  let enabled = false;
  let hits = 0;
  let phase = 'outside-first';
  let started = null;
  let last = null;
  function interrupt() {
    phase = 'outside-first';
    started = null;
    last = null;
  }
  return {
    get enabled() { return enabled; },
    get hits() { return hits; },
    get position() { return position; },
    get phase() { return phase; },
    interrupt,
    enable(value) {enabled = Boolean(value);interrupt();},
    move(name) {
      if (!Object.hasOwn(targetPositions,name)) return;
      position = targetPositions[name];
      interrupt();
    },
    clear() {hits=0;interrupt();},
    observe(point,time) {
      if (!enabled || !Number.isFinite(time) || !point.every(Number.isFinite)) return false;
      if (last !== null && (time <= last || time-last > 180)) interrupt();
      last = time;
      const distance = Math.hypot((point[0]-position[0])/radius[0],(point[1]-position[1])/radius[1]);
      if (distance > 1.18) {
        phase='ready';started=null;
      } else if (distance > 1) {
        if (phase==='entering') phase='ready';
        started=null;
      } else if (phase==='ready') {
        phase='entering';started=time;
      } else if (phase==='entering' && time-started>=150) {
        phase='counted';hits++;started=null;
        return true;
      }
      return false;
    }
  };
}

export function targetControls(doc, redraw) {
  const state=createTargetState();
  const section=doc.createElement('fieldset');section.dataset.screenTarget='';
  const legend=doc.createElement('legend');legend.textContent='Virtual target';
  const label=doc.createElement('label'),toggle=doc.createElement('input');toggle.type='checkbox';
  label.append(toggle,' Practise touching an on-screen target');
  const body=doc.createElement('div');body.hidden=true;
  const location=doc.createElement('label');location.append('Target position ');
  const select=doc.createElement('select');
  for(const name of Object.keys(targetPositions))select.add(new Option(name,name));
  location.append(select);
  const instruction=doc.createElement('p');
  instruction.textContent='Select a visible spot outside the ring. Move it inside and keep it there briefly. Move outside before trying again. Each hit records an on-screen action.';
  const status=doc.createElement('output');status.setAttribute('aria-live','polite');status.style.display='block';
  const reset=doc.createElement('button');reset.type='button';reset.textContent='Reset hits';
  body.append(instruction,location,status,reset);section.append(legend,label,body);
  let previous='';
  function sync() {
    const feedback={'outside-first':'Start with the tracked point outside the ring.','ready':'Move the point into the ring.',
      'entering':'Keep the point inside.','counted':'Hit. Move the point outside to try again.'};
    const message=state.hits+' '+(state.hits===1?'hit':'hits')+'. '+feedback[state.phase];
    if(message!==previous){status.textContent=message;previous=message;}
  }
  toggle.onchange=()=>{state.enable(toggle.checked);body.hidden=!toggle.checked;sync();redraw();};
  select.onchange=()=>{state.move(select.value);sync();redraw();};
  reset.onclick=()=>{state.clear();sync();redraw();};
  sync();
  return {
    element:section,
    open(){if(!toggle.checked){toggle.checked=true;toggle.onchange();}toggle.focus({preventScroll:true});},
    observe(x,y,t){state.observe([x,y],t);sync();},
    interrupt(){state.interrupt();sync();},
    clear(){state.clear();sync();},
    draw(ctx,canvas){
      if(!state.enabled)return;
      ctx.save();const [x,y]=state.position;
      ctx.beginPath();ctx.ellipse(x*canvas.width,y*canvas.height,radius[0]*canvas.width,radius[1]*canvas.height,0,0,2*Math.PI);
      const success=state.phase==='counted';ctx.fillStyle=success?'rgba(66,205,146,.30)':'rgba(110,211,244,.12)';ctx.fill();
      ctx.lineWidth=Math.max(2,canvas.width/130);ctx.strokeStyle=success?'#74ffc4':'#9ceaff';ctx.stroke();ctx.restore();
    }
  };
}
