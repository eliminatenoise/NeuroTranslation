const phases=['Open the selected hand','Bend the fingers','Open the hand again'];
export function middleBend(angles){
  if(!angles || angles.length!==15)return null;
  const v=[4,7,10,13].map(i=>angles[i]).filter(Number.isFinite).sort((a,b)=>a-b);
  return v.length<3?null:(v.length%2?v[(v.length-1)/2]:(v[v.length/2-1]+v[v.length/2])/2);
}
export class HandCue {
  constructor(){this.start();}
  start(){this.phase=0;this.began=null;this.last=null;this.entered=null;this.done=false;this.elapsed=null;this.resets=0;}
  lose(){
    if(this.done)return;
    if(this.began!==null||this.entered!==null)this.resets++;
    this.began=null;this.entered=null;this.last=null;this.phase=0;
  }
  observe(time,bends){
    if(this.done)return;
    if(!Number.isFinite(time)||!bends.length||bends.some(x=>!Number.isFinite(x))){this.lose();return;}
    if(this.last!==null&&(time<=this.last||time-this.last>200.001))this.lose();
    this.last=time;this.began??=time;
    const inRange=this.phase===1?bends.every(x=>x>=65):bends.every(x=>x<=35);
    if(!inRange){this.entered=null;return;}
    this.entered??=time;
    if(time-this.entered+1e-5<80)return;
    this.phase++;this.entered=null;
    if(this.phase===3){this.done=true;this.elapsed=time-this.began;}
  }
}
export function bindCuePractice(doc){
  const box=doc.createElement('fieldset');box.className='ns-cue-practice';box.hidden=true;
  const label=doc.createElement('legend');label.textContent='Hand cue practice';
  const start=doc.createElement('button');start.type='button';start.textContent='Start hand cue';
  const stop=doc.createElement('button');stop.type='button';stop.textContent='End hand cue';stop.hidden=true;
  const status=doc.createElement('output');status.style.cssText='display:block;max-width:30rem';
  box.append(label,start,stop,status);
  let key='',parts=[],track=null;
  const steps=doc.createElement('ol');steps.setAttribute('aria-label','Hand cue sequence');
  steps.style.cssText='display:flex;gap:.4rem;padding:0;list-style:none';
  for(const word of ['Open','Bend','Open again']){const li=doc.createElement('li');li.textContent=word;steps.append(li);}
  box.insertBefore(steps,status);
  function highlight(index){
    [...steps.children].forEach((li,i)=>{
      li.style.cssText='padding:.15rem .45rem;border:1px solid currentColor;border-radius:.3rem;'+(i===index?'font-weight:750;background:#d5efe6;color:#14342e':'');
      if(i===index)li.setAttribute('aria-current','step');else li.removeAttribute('aria-current');
    });
  }
  const initial='Follow estimated finger bends on the camera or a local video. Show the middle knuckles of at least three fingers on each selected hand.';
  function finish(){track=null;highlight(-1);start.disabled=false;stop.hidden=true;status.textContent=initial;delete box.dataset.phase;}
  function source(kind,selection){
    const next=kind+'/'+selection;
    if(next!==key){key=next;finish();}
    parts=selection==='bothHands'?['leftHand','rightHand']:['leftHand','rightHand'].includes(selection)?[selection]:[];
    box.hidden=!parts.length||!['clip','camera'].includes(kind);
  }
  start.onclick=()=>{
    track=new HandCue();highlight(0);start.disabled=true;stop.hidden=false;box.dataset.phase='0';
    status.textContent='Open the selected hand. For both hands, show both open together. Waiting for visible fingers.';
  };
  stop.onclick=finish;
  function reset(){if(track&&!track.done){track.lose();highlight(0);box.dataset.phase='0';status.textContent='Tracking paused. Show the selected hand open to start a continuous measurement.';}}
  function observe(t,measurements){
    if(!track||track.done||box.hidden)return;
    const bends=parts.map(p=>middleBend(measurements?.[p]));track.observe(t,bends);box.dataset.phase=String(track.phase);highlight(track.phase);
    if(track.done){
      status.textContent='The camera angle estimates crossed all three thresholds in '+(track.elapsed/1000).toFixed(2)+' s from the first usable frame of this continuous segment.';
      start.disabled=false;stop.hidden=true;return;
    }
    const current=bends.map((x,j)=>(parts[j]==='leftHand'?'Left':'Right')+' '+(x===null?'out of view':x.toFixed(0)+'°')).join(' · ');
    status.textContent=phases[track.phase]+(parts.length===2?' on both sides together.':'.')+' '+current+'.';
  }
  finish();
  return {element:box,source,reset,observe,begin:()=>{if(!box.hidden){finish();start.click();}},wants:()=>Boolean(track&&!track.done&&!box.hidden)};
}
