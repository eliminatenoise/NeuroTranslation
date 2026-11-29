const labels=['Index','Middle','Ring','Little'];
export class RelativeHandTrial {
  constructor(target,lead) {
    if(!Array.isArray(target)||target.length!==4||!target.every(Number.isFinite)||![100,300,600].includes(lead))throw Error('Choose a measured hand comparison.');
    this.target=target.slice();this.lead=lead;this.reset();
  }
  reset(){this.samples=[];this.last=null;this.baseline=null;this.began=null;this.result=null;}
  observe(t,angles) {
    if(this.result)return;
    const four=Array.isArray(angles)||ArrayBuffer.isView(angles)?[4,7,10,13].map(i=>angles[i]):[];
    if(!Number.isFinite(t)||four.length!==4||!four.every(Number.isFinite)){this.reset();return;}
    if(this.last!==null&&(t<=this.last||t-this.last>160))this.reset();
    this.last=t;
    if(!this.baseline) {
      this.samples.push({t,four});
      if(this.samples.length>=3 && t-this.samples[0].t>=80) {
        this.baseline=four.map((_,j)=>this.samples.reduce((total,frame)=>total+frame.four[j],0)/this.samples.length);
        this.began=t;
      }
      return;
    }
    if(t-this.began<this.lead)return;
    if(t-this.began>this.lead+80){this.reset();return;}
    const change=four.map((v,j)=>v-this.baseline[j]);
    this.result={change,time:t-this.began,difference:change.map((v,j)=>Math.abs(v-this.target[j]))};
  }
}
export function bindGlovePractice(doc) {
  const box=doc.createElement('fieldset'); box.hidden=true;
  const legend=doc.createElement('legend');legend.textContent='Compare with a glove recording';
  const intro=doc.createElement('p'),status=doc.createElement('output'),go=doc.createElement('button'),end=doc.createElement('button');
  go.type=end.type='button';go.textContent='Set my starting posture';end.textContent='End this comparison';status.style.display='block';
  box.append(legend,intro,go,end,status);
  let target=null,trial=null,source='',selected='';
  function clear(){target=null;trial=null;box.hidden=true;status.textContent='';}
  function description(){return labels.map((name,i)=>name+' '+target.target[i].toFixed(1)+'°').join(', ');}
  function sync(){box.hidden=!target||!['clip','camera'].includes(source)||selected!==(target.side??'rightHand');}
  function reset(){if(trial&&!trial.result){trial.reset();status.textContent='Tracking paused. Show all four middle knuckles to set a fresh starting posture.';}}
  go.onclick=()=>{
    if(!target||box.hidden)return;
    trial=new RelativeHandTrial(target.target,target.lead);
    status.textContent='Hold the starting posture briefly, then make the movement. Waiting for four visible finger joints.';
  };
  end.onclick=clear;
  return {element:box,reset,clear,source(kind,limb){
    if(source!==kind||selected!==limb)trial=null;
    source=kind;selected=limb;sync();
  },begin(data){
    new RelativeHandTrial(data.target,data.lead);
    target=data;trial=null;sync();
    const optical=data.kind==='optical-marker';
    legend.textContent=optical?'Compare with recorded optical markers':'Compare with a glove recording';intro.textContent=data.label+' · target change over '+data.lead+' ms. '+description()+'.';
    status.textContent='Start the camera or local video, then choose Set my starting posture. '+(optical?'The camera measures changes in visible finger bend. Fingertip forces belong to the archive.':'The camera and glove estimate joint angles in different ways.');
  },wants:()=>Boolean(trial&&!trial.result&&!box.hidden),observe(t,angles){
    if(!trial||trial.result||box.hidden)return;
    trial.observe(t,angles?.[target.side??'rightHand']);
    if(trial.result){
      const {change,time,difference}=trial.result;
      status.textContent='Camera change over '+time.toFixed(0)+' ms: '+labels.map((v,i)=>v+' '+change[i].toFixed(1)+'°').join(', ')+'. Mean difference from the recorded '+(target.kind==='optical-marker'?'marker':'glove')+' change '+(difference.reduce((a,b)=>a+b,0)/4).toFixed(1)+'°. Repeat to compare another attempt.';
    }else if(trial.baseline){status.textContent='Starting posture recorded. Measuring the change.';}
  }};
}
