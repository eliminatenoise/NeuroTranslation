import {handPose} from '../fingers/hand.mjs';
const answers=new URL('answers.json',import.meta.url);
let catalogue;
export function illustration(label,origin='recorded instruction'){
  if(!['Left fist','Right fist','Both fists','Both feet'].includes(label))throw Error('Choose a listed cue.');
  const feet=label==='Both feet',left=label!=='Right fist'&&!feet,right=label!=='Left fist'&&!feet;
  const frames=[],neutral=Array(15).fill(0);
  for(let i=0;i<=40;i++){
    const time=50*i,amount=(1-Math.cos(2*Math.PI*i/40))/2;
    let pose;
    if(feet){
      const flex=-6+36*amount;
      pose={joints:{toe_flex_L:flex,toe_flex_R:flex,hallux_flex_L:flex,hallux_flex_R:flex}};
    }else{
      const angles=Array.from({length:15},(_,j)=>j<3?[8,38,50][j]*amount:[55,78,52][(j-3)%3]*amount);
      pose={...(left?handPose(angles,neutral,'left'):{}),...(right?handPose(angles,neutral,'right'):{})};
    }
    pose.cueReading={label,time,origin};
    frames.push({time,pose});
  }
  const name=label+' · '+origin+' · virtual cue illustration';
  return {label:name,take:{name,kind:'movement-cue',source:'illustration',limb:feet?'bothKnees':left&&right?'bothHands':left?'leftHand':'rightHand',
    frames,count:frames.length,counts:left&&right||feet?[frames.length,frames.length]:[frames.length],duration:2050}};
}
async function recordedCue(request){
  if(typeof request.id!=='string'||!/^excerpt-\d{2}$/.test(request.id))throw Error('Choose a recorded cue first.');
  catalogue??=fetch(answers).then(r=>{if(!r.ok)throw Error('The cue labels could not open.');return r.json();}).catch(e=>{catalogue=null;throw e;});
  const item=(await catalogue)[request.id];
  if(!item)throw Error('This excerpt has no cue label.');
  return item.instruction;
}

let excerpts;
export async function cueTake(request){
  if(request.kind!=='estimated-movement-cue')return illustration(await recordedCue(request));
  const {id,lead,probability}=request;
  if(typeof id!=='string'||!/^excerpt-\d{2}$/.test(id)||![1,2,3].includes(lead)||!Number.isFinite(probability)||probability<0||probability>1||probability===.5)
    throw Error('Recalculate a scored EEG example first.');
  excerpts??=fetch(new URL('samples.json',import.meta.url)).then(r=>{if(!r.ok)throw Error('The EEG example could not open.');return r.json();}).catch(e=>{excerpts=null;throw e;});
  const sample=(await excerpts).cases.find(row=>row.id===id);
  if(!sample||Math.abs(probability-sample.issued.mixture[lead-1])>.0002)throw Error('The calculation differs from this recording’s verified forecast.');
  return illustration(sample.choices[Number(probability>.5)],'EEG model choice');
}
export async function cueHand(request){
  const part={'Left fist':'leftHand','Right fist':'rightHand','Both fists':'bothHands'}[await recordedCue(request)];
  if(!part)throw Error('Camera practice here follows finger bends. Choose a hand cue.');
  return part;
}

export function cueCaption(doc,stop){
  const box=doc.createElement('aside'),text=doc.createElement('span'),button=doc.createElement('button');
  box.setAttribute('aria-label','Virtual cue rehearsal');box.hidden=true;
  box.style.cssText='position:fixed;right:.7rem;bottom:4.5rem;max-width:min(24rem,87vw);z-index:9;background:#10201fed;color:#e5f4ef;padding:.55rem .7rem;border-radius:.35rem;font:14px/1.4 system-ui,sans-serif';
  button.type='button';button.textContent='Stop illustration';button.style.display='block';button.onclick=stop;
  box.append(text,button);doc.body.append(box);
  return {show(value){box.hidden=!value;if(value)text.textContent=value.label+' · '+value.origin+' · virtual movement illustration · '+(value.time/1000).toFixed(2)+' s';},dispose(){box.remove();}};
}
