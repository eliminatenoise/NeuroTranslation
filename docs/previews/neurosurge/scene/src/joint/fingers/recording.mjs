import {forecasts,loadModel,MotionCorrection,predictors} from './model.mjs';
import {handPose} from './hand.mjs';
import {loadBlendSettings,RecentBlend} from './recent-blend.mjs';

let archive;
export async function loadCases() {
  if (!archive) archive=Promise.all(['examples.json','examples.bin'].map(async path=>{
    const r=await fetch(new URL(path,import.meta.url));
    if(!r.ok)throw Error('The finger recordings could not be opened.');
    return path.endsWith('json')?r.json():r.arrayBuffer();
  })).then(async ([info,raw])=>{
    const blendSettings=await loadBlendSettings().catch(()=>null);
    const data=new Float32Array(raw),cases=new Map();
    let offset=0;
    for(const item of info.cases){
      const frames=Array.from({length:item.frames},(_,i)=>data.subarray(offset+i*46,offset+(i+1)*46));
      cases.set(item.person,{...item,frames,blendSettings});offset+=item.frames*46;
    }
    if(data.length!==offset)throw Error('The finger recording file has the wrong length.');
    return {info,cases};
  }).catch(error=>{archive=null;throw error;});
  return archive;
}

export const methods={calibrated:'Personalized camera forecast',recent_error_blend:'Blend using recent errors',learned_motion:'Fixed camera forecast',
  carry:'Hold the last reading',attention:'Recurrent attention model',ridge:'Linear model',velocity:'Velocity forecast'};
export const cameraMethods=['calibrated','learned_motion','recent_error_blend'];
export function caseSeries(model,record,mode) {
  const blend=mode==='camera'&&record.blendSettings?new RecentBlend(record.blendSettings):null;
  const frames=record.frames,correction=new MotionCorrection(model.spec),series=[],pending=[];
  for(let i=7;i<frames.length-6;i+=4){
    while(pending.length&&pending[0].due<=i){
      const prev=pending.shift();
      const actual=frames[prev.due].subarray(0,15);
      correction.learn(prev.carry,prev.features,actual);
      if(blend)blend.observe(prev.experts,actual);
    }
    const history=frames.slice(i-7,i+1),p=forecasts(model,history,mode);
    if(mode==='camera'){
      const features=predictors(history,p.attention);
      p.learned_motion=correction.apply(p.carry,features,p.attention[15],false);
      p.calibrated=correction.apply(p.carry,features,p.attention[15]);
      const experts=[p.carry,p.ridge,p.calibrated];
      if(blend)p.recent_error_blend=Float64Array.from([...blend.predict(experts),p.attention[15]]);
      pending.push({due:i+6,features,experts,carry:p.carry});
    }
    series.push({time:(i-7)*50,clock:record.start_ms+i*50,obs:frames[i],later:frames[i+6],p});
  }
  return series;
}

export function fingerRequest(text) {
  const m=/^(?:play|replay) (?:the )?(?:(left|right) )?(recorded fingers|finger motion|blended finger forecast|finger forecast)(?: (?:from )?recording (5|15|17|19|20))?$/.exec(text);
  return m?{kind:'recorded-fingers',person:Number(m[3]??5),side:m[1]??'right',
    method:m[2]==='blended finger forecast'?'recent_error_blend':m[2]==='finger forecast'?'calibrated':'recorded',mode:'camera'}:null;
}
export async function fingerTake(request) {
  const [{info,cases},model]=await Promise.all([loadCases(),loadModel()]);
  const rec=cases.get(request.person),side=request.side,mode=request.mode,method=request.method;
  if(!rec||!['left','right'].includes(side)||!model.spec.modes.includes(mode)||
      (method!=='recorded'&&!Object.hasOwn(methods,method))||
      ((mode!=='camera'&&cameraMethods.includes(method))||(method==='recent_error_blend'&&!rec.blendSettings)))throw Error('Choose a recording, hand and available forecast.');
  const rows=caseSeries(model,rec,mode);
  const frames=rows.map(row=>({
    time:row.time,pose:{...handPose(method==='recorded'?row.obs:row.p[method],info.angles_reference,side),
      fingerReading:{person:request.person,side,method,clock:row.clock,
        band:Math.expm1(row.obs[17]),error:method==='recorded'?null:
          row.p[method].subarray(0,15).reduce((sum,v,i)=>sum+Math.abs(v-row.later[i]),0)/15}}
  }));
  const label='Recording '+rec.person+' · '+side+' virtual hand · '+(method==='recorded'?'recorded motion':methods[method]);
  return {label,take:{source:'archive',kind:'recorded-fingers',limb:side+'Hand',name:label,frames,count:frames.length,
    counts:[frames.length],duration:frames.at(-1).time+200}};
}

export function fingerReadings(doc,stop) {
  const panel=doc.createElement('aside'),line=doc.createElement('span'),button=doc.createElement('button');
  panel.setAttribute('aria-label','Finger recording');panel.hidden=true;
  panel.style.cssText='position:fixed;right:.7rem;bottom:4.5rem;max-width:min(26rem,90vw);z-index:9;background:#10201fec;color:#e5f4ef;padding:.55rem .7rem;border-radius:.35rem;font:14px/1.4 system-ui,sans-serif';
  button.type='button';button.textContent='Stop finger replay';button.addEventListener('click',stop);
  button.style.cssText='display:block;margin:.3rem 0 0';
  panel.append(line,button);doc.body.append(panel);
  return {show(reading){
    panel.hidden=!reading;
    if(!reading)return;
    line.textContent='Recording '+reading.person+' · '+(reading.clock/1000).toFixed(2)+' s · '+reading.side+' hand · '+
      (reading.method==='recorded'?'video-estimated motion':methods[reading.method]+' · error '+reading.error.toFixed(1)+'°')+
      ' · measured forearm signal '+reading.band.toFixed(2)+' × early recording level';
  },dispose(){panel.remove();}};
}
