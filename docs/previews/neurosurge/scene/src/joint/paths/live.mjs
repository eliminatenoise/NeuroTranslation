import {loadPathModel,PathHistory} from './trajectory.mjs';
import {trackingChoices} from '../../camera/limb-pose.mjs';

const parts={leftArm:[0,'Left wrist'],rightArm:[1,'Right wrist'],leftLeg:[2,'Left ankle'],rightLeg:[3,'Right ankle']};
export function bindMovementPaths(doc) {
  const box=doc.createElement('fieldset');box.className='ns-limb-paths';box.hidden=true;
  const legend=doc.createElement('legend');legend.textContent='Wrist and ankle paths';
  const label=doc.createElement('label'),toggle=doc.createElement('input');toggle.type='checkbox';
  label.append(toggle,' Show the tracked path and forecast');
  const methodLabel=doc.createElement('label'),method=doc.createElement('select');
  methodLabel.append('Forecast ',method);methodLabel.hidden=true;
  for(const [value,text] of [['adaptive','Use earlier camera errors'],['recurrent','Use the model directly'],['hold','Hold the last position']])
    method.add(new Option(text,value));
  const output=doc.createElement('output');output.style.cssText='display:block;max-width:29rem;line-height:1.4';
  box.append(legend,label,methodLabel,output);
  let source=null,selection=null,weights=null,epoch=0,size='',available=[];
  const trackers=new Map();
  function reset(){
    trackers.clear();size='';delete box.dataset.issued;
    output.textContent=toggle.checked?'Waiting for a continuous tracked path.':'';
  }
  toggle.onchange=async()=>{
    const id=++epoch;methodLabel.hidden=!toggle.checked;reset();
    if(!toggle.checked)return;
    try{
      const w=await loadPathModel();if(epoch===id && toggle.checked)weights=w;
    }catch{
      if(epoch===id){toggle.checked=false;methodLabel.hidden=true;output.textContent='The model could not open. Select the path option to retry.';}
    }
  };
  function setSource(kind,part){
    if(source!==kind || selection!==part){source=kind;selection=part;reset();}
    const sites=trackingChoices[part]?.parts??[];
    available=Object.keys(parts).filter(p=>sites.includes(p) ||
      (p.endsWith('Leg') && sites.includes(p.replace('Leg','Ankle'))));
    box.hidden=!['camera','clip'].includes(kind) || !available.length;
    if(box.hidden){epoch++;toggle.checked=false;methodLabel.hidden=true;reset();}
  }
  function observe(t,paths,width,height){
    if(box.hidden || !toggle.checked || !weights || !(width>0&&height>0))return [];
    if(size!==width+'x'+height){reset();size=width+'x'+height;}
    const traces=[],lines=[];let ready=0;
    for(const part of available){
      const [index,name]=parts[part];
      if(!trackers.has(part))trackers.set(part,new PathHistory(weights,index));
      const track=trackers.get(part);
      // The knee chain ends at the ankle. The separate foot chain begins there.
      const point=paths?.[part]?.at(-1) ?? (part.endsWith('Leg') ? paths?.[part.replace('Leg','Ankle')]?.[0] : null);
      const pixel=point?.length===2 && point.every(Number.isFinite) ? [point[0]*width,point[1]*height] : null;
      const s=track.observe(t,pixel);
      if(!pixel){lines.push(name+' · out of view.');continue;}
      const history=track.frames.map(v=>v.p);
      const show=s && t-s.time<=300.001;
      traces.push({history,forecast:show?[s.origin,...s[method.value]]:[]});
      if(!s){lines.push(name+' · collecting 0.32 s of movement.');continue;}
      ready++;
      const error=track.lastError;
      let text=name+' · '+s.counts[2]+' recent comparisons';
      if(error)text+=' · last 300 ms forecast missed the camera reading by '+error[method.value].toFixed(1)+' px';
      lines.push(text+'.');
    }
    box.dataset.issued=String(ready);
    output.textContent='Solid line shows tracking. Dashed line and dots show the forecast at 0.10, 0.20 and 0.30 s. '+lines.join(' / ');
    return traces;
  }
  return {element:box,source:setSource,reset,observe};
}
