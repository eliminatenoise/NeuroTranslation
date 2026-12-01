import {noiseForecast,loadEngine,JOINTS,LEADS} from './engine.mjs';
import {handPose} from './shared.mjs';

const real=Number.isFinite;
const alpha=[0,.25,.5,.75,1];
const labels={hold:'Hold the last visible angle',mixture:'Noise-aware forecast',feedback:'Use earlier camera feedback'};
const none=()=>Array(4).fill(NaN);
const fmt=v=>real(v)?(v>0?'+':'')+v.toFixed(1)+'°':'out of view';
const mean=v=>v.length?v.reduce((a,b)=>a+b,0)/v.length:NaN;
const joints=[4,7,10,13];

export class CameraHand {
  constructor(engine){this.engine=engine;this.start();}
  start(){
    this.origin=null;this.next=50;this.bin=-1;this.lastFrameTime=null;this.lastPair=null;
    this.lastIssue=null;this.observedBins=0;this.issues=0;this.completed=0;this.segment=0;this.lose();
  }
  lose(){
    this.history=[];this.seen=[];this.active=false;this.current=null;this.wrist=null;this.validTime=-Infinity;this.samples=[];
    this.pending=[];this.returned=[];this.loss=LEADS.map(()=>new Float64Array(alpha.length));this.mass=[0,0,0];this.count=[0,0,0];this.lastIssue=null;
  }
  beginVisible(){
    if(this.active)return;
    this.active=true;this.segment++;
  }
  closeBin(t,method){
    this.bin++;
    if(!this.current || t-this.validTime>80.000001){this.lose();return null;}
    this.beginVisible();
    const sample=this.current.map((cur,j)=>this.samples.length?mean(this.samples.map(a=>a[j]).filter(real)):cur);
    const seen=sample.map(v=>Boolean(this.samples.length)&&real(v));this.samples=[];
    this.history.push(sample);this.seen.push(seen);
    if(this.history.length>9){this.history.shift();this.seen.shift();}
    if(seen.some(Boolean))this.observedBins++;
    for(const event of this.returned){
      const d=Math.pow(2,-1/16),h=event.h;
      this.loss[h]=this.loss[h].map((v,i)=>d*v+event.errors[i]);this.mass[h]=d*this.mass[h]+1;this.count[h]++;
    }
    this.returned=[];
    let issued=null;
    if(this.bin>=9&&(this.bin-9)%5===0&&seen.some(Boolean)){
      const history=[...this.history],mask=[...this.seen];
      while(history.length<9){history.unshift(none());mask.unshift([false,false,false,false]);}
      const n=noiseForecast(this.engine,history,mask),chosen=labels[method]?method:'hold',estimates={hold:[],mixture:[],feedback:[]};
      for(let h=0;h<3;h++){
        const risk=alpha.map((a,i)=>(this.loss[h][i]+3*.5*(1-a))/(this.mass[h]+3));
        const first=risk.indexOf(Math.min(...risk)),change=n.deltas[h].map((v,j)=>seen[j]?v:NaN);
        estimates.hold.push(change.map(v=>real(v)?0:NaN));estimates.mixture.push(change);
        estimates.feedback.push(change.map(v=>v*alpha[first]));
        this.pending.push({due:this.bin+LEADS[h],h,initial:sample.slice(),initialSeen:seen.slice(),change,method:chosen,
          forecast:estimates[chosen][h].slice(),correction:chosen==='hold'?[0,0,0,0]:n.offset.slice(),path:[{bin:this.bin,angles:sample.slice(),seen:seen.slice()}]});
      }
      issued={bin:this.bin,method:chosen,current:sample.slice(),seen:seen.slice(),estimates,count:this.count.slice(),
        correction:chosen==='hold'?[0,0,0,0]:n.offset.slice(),quality:n.group};
      this.lastIssue=issued;this.issues++;
    }
    for(const p of this.pending){
      if(p.path.at(-1).bin!==this.bin&&seen.some(Boolean))p.path.push({bin:this.bin,angles:sample.slice(),seen:seen.slice()});
      if(p.due!==this.bin)continue;
      const indices=[0,1,2,3].filter(j=>p.initialSeen[j]&&seen[j]&&real(p.change[j]));
      if(!indices.length)continue;
      const actual=sample.map((v,j)=>indices.includes(j)?v-p.initial[j]:NaN);
      this.returned.push({h:p.h,errors:alpha.map(a=>mean(indices.map(j=>Math.abs(a*p.change[j]-actual[j]))))});
      if(p.h===1){
        this.completed++;
        this.lastPair={method:p.method,bin:this.bin,from:p.initial.slice(),forecast:p.forecast.slice(),correction:p.correction.slice(),
          actual,seen:indices,path:p.path.map(r=>({time:(r.bin-(this.bin-6))*50,angles:r.angles.map((v,j)=>r.seen[j]?v:NaN)})),
          difference:mean(indices.map(j=>Math.abs(p.forecast[j]-actual[j])))};
      }
    }
    this.pending=this.pending.filter(p=>p.due>this.bin);
    return issued;
  }
  observe(time,angles,wrist,method='hold'){
    if(!real(time))return [];
    if(this.lastFrameTime!==null&&time<=this.lastFrameTime)this.start();
    this.origin??=time;
    const t=time-this.origin;
    if(this.lastFrameTime!==null&&time-this.lastFrameTime>900){
      this.lose();this.bin=Math.floor(t/50)-1;this.next=50*(this.bin+2);
    }
    this.lastFrameTime=time;const emitted=[];
    while(this.next<t-1e-7){
      const row=this.closeBin(this.next,method);if(row)emitted.push(row);this.next+=50;
    }
    const q=angles?.length===15?joints.map(i=>real(angles[i])?angles[i]:NaN):none();
    if(!q.some(real)){this.lose();}
    else{
      const validWrist=Array.isArray(wrist)&&wrist.length>=2&&wrist.slice(0,2).every(real)?wrist.slice(0,2):null;
      if(t-this.validTime>160 || (validWrist&&this.wrist&&Math.hypot(validWrist[0]-this.wrist[0],validWrist[1]-this.wrist[1])>.35))this.lose();
      this.current=q;this.wrist=validWrist;this.validTime=t;this.samples.push(q);
    }
    if(Math.abs(this.next-t)<=1e-7){
      const row=this.closeBin(this.next,method);if(row)emitted.push(row);this.next+=50;
    }
    return emitted;
  }
}
export function replayComparison(pair,side,kind,source='camera'){
  if(!['leftHand','rightHand'].includes(side)||!['measurement','forecast'].includes(kind)||!pair)throw Error('Complete a 300 ms hand comparison first.');
  const body=side==='leftHand'?'left':'right',ref=Array(15).fill(0);
  function pose(a){
    const q=Array(15).fill(null);for(let j=0;j<4;j++)if(real(a[j]))q[joints[j]]=a[j];
    return handPose(q,ref,body);
  }
  const frames=kind==='measurement' ? pair.path.map(r=>({time:r.time,pose:pose(r.angles)})) :
    Array.from({length:7},(_,i)=>({time:i*50,pose:pose(pair.from.map((v,j)=>{
      if(!real(v)||!real(pair.forecast[j]))return NaN;
      return v+(pair.correction[j]+pair.forecast[j])*i/6;
    }))}));
  if(frames.length<2)throw Error('This comparison has too few measured frames to replay.');
  const label=(body==='left'?'Left':'Right')+' virtual hand · '+(kind==='forecast'?labels[pair.method]:'later tracked movement')+' · '+(source==='clip'?'local video':'camera');
  return {label,take:{source:'archive',kind:'personal-finger-forecast',limb:side,name:label,frames,count:frames.length,counts:[frames.length],duration:350}};
}
export function bindPersonalHand(doc){
  const panel=doc.createElement('details');panel.dataset.personalHand='';
  const summary=doc.createElement('summary');summary.textContent='Predict finger movement';
  const choose=doc.createElement('select'),control=doc.createElement('label');control.textContent='Prediction ';
  for(const [id,label] of Object.entries(labels))choose.add(new Option(label,id));
  control.append(choose);
  const start=doc.createElement('button');start.type='button';start.textContent='Enable hand forecast';
  const end=doc.createElement('button');end.type='button';end.textContent='End hand forecast';end.hidden=true;
  const status=doc.createElement('output');status.style.cssText='display:block;max-width:37rem';
  const list=doc.createElement('div');panel.append(summary,control,start,end,status,list);
  let source='',limb='',enabled=false,engine=null,loadNumber=0,track={},saved={},lastRender=-Infinity;
  function parts(){return limb==='bothHands'?['leftHand','rightHand']:['leftHand','rightHand'].includes(limb)?[limb]:[];}
  function closeRun(preserve=true){
    if(preserve)for(const [k,v] of Object.entries(track))if(v.lastPair)saved[k]={pair:v.lastPair,source};
    track={};enabled=false;loadNumber++;start.disabled=false;end.hidden=true;status.textContent='';list.replaceChildren();lastRender=-Infinity;
  }
  function refresh(){
    const ok=parts().length>0&&['camera','clip'].includes(source);panel.hidden=!ok;return ok;
  }
  async function begin(){
    if(!refresh())return;
    const seq=++loadNumber;enabled=true;start.disabled=true;end.hidden=false;panel.open=true;
    status.textContent='Opening the local model…';saved={};
    try {
      engine??=await loadEngine();
      if(seq!==loadNumber||!enabled)return;
      track=Object.fromEntries(parts().map(k=>[k,new CameraHand(engine)]));
      choose.value=engine.config.camera.default;status.textContent='Start the camera or play the local video. Show the selected hand.';
    }catch(e){if(seq!==loadNumber)return;enabled=false;start.disabled=false;end.hidden=true;status.textContent=e.message;}
  }
  start.onclick=begin;end.onclick=()=>closeRun(true);
  return {element:panel,begin,wants:()=>enabled&&Boolean(engine)&&refresh(),
    source(kind,selection){
      if(kind===source&&selection===limb)return;
      if(enabled)closeRun(true);
      if(kind&&source&&(source!==kind||selection!==limb))saved={};
      source=kind;limb=selection;refresh();
    },stop(){closeRun(true);source='';limb='';refresh();},
    reset(){for(const v of Object.values(track))v.lose();},
    observe(t,angles,paths){
      if(!enabled||!engine)return;
      for(const k of parts())track[k]?.observe(t,angles?.[k],paths?.[k]?.[0]?.[0],choose.value);
      if(t-lastRender<180&&t>=lastRender)return;lastRender=t;
      const rows=[];
      for(const k of parts()){
        const v=track[k];if(!v)continue;
        const side=k==='leftHand'?'Left':'Right',iss=v.lastIssue,done=v.lastPair;
        if(iss){
          const line=doc.createElement('p');line.textContent=side+' · 300 ms ahead · '+labels[iss.method]+'. '+JOINTS.map((n,j)=>n+' '+fmt(iss.estimates[iss.method][1][j])).join(', ')+'.';rows.push(line);
        }
        if(done){
          saved[k]={pair:done,source};
          const line=doc.createElement('p');line.dataset.handReturn=k;line.textContent=side+' · later tracked change · '+JOINTS.map((n,j)=>n+' '+fmt(done.actual[j])).join(', ')+'. Mean difference '+done.difference.toFixed(1)+'°. '+v.completed+(v.completed===1?' comparison.':' comparisons.');rows.push(line);
        }
      }
      status.textContent=rows.length?'Positive angles mean more bending. Stop the recording to replay the latest forecast or tracked movement in the Command box.':'Waiting for freshly visible finger joints.';
      list.replaceChildren(...rows);
    },replay(side,kind){
      const p=saved[side];if(!p)throw Error('Complete a forecast for the selected hand, then stop the camera or video.');
      return replayComparison(p.pair,side,kind,p.source);
    },dispose(){closeRun(false);saved={};}};
}
