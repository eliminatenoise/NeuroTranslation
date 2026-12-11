import {cameraRig} from './rig.mjs';
const by=id=>document.getElementById(id);
const modes=['image','pressure','both','hold','motion'];
const descriptions={
  image:'The model receives four elapsed camera frames.',
  pressure:'The model receives four earlier sets of pad readings.',
  both:'The model receives four camera frames with the matching pad readings.',
  hold:'The comparison repeats the last measured load and its distribution.',
  motion:'The comparison uses image motion and time since the start of the recording.'
};
const rig=cameraRig(by('rig')),loaded=new Map(),photos=new Map();
let cases=[],chosen=null,record=null,revealed=false,generation=0;
function transform(h,x,y){
  const z=h[6]*x+h[7]*y+h[8];return [(h[0]*x+h[1]*y+h[2])/z,(h[3]*x+h[4]*y+h[5])/z];
}
function color(value){
  const stops=[[20,47,70],[40,134,138],[244,203,104],[245,153,71]];
  const t=Math.max(0,Math.min(3,value/12*3)),a=Math.min(2,Math.floor(t)),c=stops[a].map((v,i)=>Math.round(v+(stops[a+1][i]-v)*(t-a)));
  return 'rgb('+c.join(',')+')';
}
function pressure(v,i){
  const column=i%8,w=Math.floor((column+1)*185/8)-Math.floor(column*185/8);
  return v/(w*21*.00125**2*1000);
}
function map(canvas,vector){
  const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
  if(!vector){
    ctx.fillStyle='#dce4e3';ctx.fillRect(0,0,w,h);ctx.fillStyle='#344d50';ctx.font='16px system-ui,sans-serif';ctx.textAlign='center';ctx.fillText('Measurement hidden',w/2,h/2);return;
  }
  for(let y=0;y<5;y++)for(let x=0;x<8;x++){
    const i=y*8+x;ctx.fillStyle=color(pressure(vector[i+2],i));ctx.fillRect(x*w/8,y*h/5,w/8+1,h/5+1);
    ctx.strokeStyle='rgba(240,250,250,.26)';ctx.lineWidth=1;ctx.strokeRect(x*w/8,y*h/5,w/8,h/5);
  }
}
function table(title,r){
  const e=document.createElement('table'),caption=e.createCaption();caption.textContent=title;
  for(let y=0;y<5;y++){const row=e.insertRow();for(let x=0;x<8;x++){const i=y*8+x;row.insertCell().textContent=pressure(r[2+i],i).toFixed(2);}}
  return e;
}
function clearPhoto(){
  const hand=by('hand');
  hand.getContext('2d').clearRect(0,0,hand.width,hand.height);
  delete hand.dataset.frame;delete hand.dataset.view;
}
function sheet(url){
  if(!photos.has(url)){
    const request=new Promise((ok,no)=>{
      const i=new Image();
      i.onload=()=>ok(i);
      i.onerror=i.onabort=()=>no(Error('A recorded photograph could not be opened.'));
      i.src=new URL(url,import.meta.url);
    });
    photos.set(url,request);
    request.catch(()=>{if(photos.get(url)===request)photos.delete(url);});
  }
  return photos.get(url);
}
async function draw(){
  if(!chosen)return;
  const item=chosen,v=Number(by('view').value);
  by('rig-file').href=item.rig_file;rig.set(item.rig,v);
  if(!record)return;
  const id=++generation,vi=item.views.indexOf(v),mode=by('mode').value,mi=modes.indexOf(mode);
  const t=Number(by('time').value),hz=Number(by('lead').value),lead=hz===1?0:1;
  const frame=item.frames[t],truth=record.truth.subarray(42*(t*2+lead),42*(t*2+lead+1));
  const offset=42*(((t*2+lead)*item.views.length+vi)*modes.length+mi),forecast=record.predictions.subarray(offset,offset+42);
  const seconds=item.seconds[t],later=seconds+hz/3;by('clock').textContent=seconds.toFixed(2)+' s';
  by('input-summary').textContent=descriptions[mode]+' The sensor reference is at '+later.toFixed(2)+' s.'+(hz===3 && mode==='image'?' At one second, motion and elapsed time gave a higher ranking score on the familiar-action camera test.':'');
  by('context').textContent='Recorded '+item.hand+' hand. '+(item.familiar?'This action appeared in training on other people.':'This action was held out with the participant.');
  by('estimate').textContent=forecast[1].toFixed(2)+' N';
  by('probability').textContent=mode==='hold'?(forecast[0]?'Above threshold at last reading':'Below threshold at last reading'):(100*forecast[0]).toFixed(1)+'%';
  by('later').textContent=revealed?truth[1].toFixed(2)+' N':'Hidden';
  by('reveal').disabled=false;by('reveal').textContent=revealed?'Hide later measurement':'Reveal later measurement';by('reveal').setAttribute('aria-pressed',String(revealed));
  map(by('forecast-map'),forecast);map(by('measured-map'),revealed?truth:null);
  by('measured-map').setAttribute('aria-label',revealed?'Measured pressure in forty pad regions':'Later measured pressure is hidden until revealed');
  by('tables').replaceChildren(table('Forecast',forecast));if(revealed)by('tables').append(table('Measured',truth));
  clearPhoto();by('status').textContent='';
  try{
    const photo=await sheet(item.photos[vi]);if(id!==generation)return;
    const canvas=by('hand'),ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
    ctx.drawImage(photo,t*196,0,196,112,0,0,w,h);
    const camera=item.rig.cameras.find(a=>a.id===v);
    ctx.beginPath();[[1,0],[1,1],[0,1],[0,0]].forEach((p,i)=>{const q=transform(camera.padToCrop,...p);ctx[i?'lineTo':'moveTo'](q[0]*w,q[1]*h);});
    ctx.closePath();ctx.strokeStyle='#a4f2dc';ctx.lineWidth=1.6;ctx.stroke();canvas.dataset.frame=String(frame);canvas.dataset.view=String(v);
  }catch(e){if(id===generation)by('status').textContent=e.message;}
}
async function choose(){
  const id=++generation;chosen=cases.find(c=>c.id===by('case').value);record=null;revealed=false;
  by('status').textContent='';by('reveal').disabled=true;by('estimate').textContent='—';by('probability').textContent='—';by('later').textContent='Hidden';
  clearPhoto();by('tables').replaceChildren();
  by('clock').textContent=by('context').textContent=by('input-summary').textContent='';
  by('reveal').textContent='Reveal later measurement';by('reveal').setAttribute('aria-pressed','false');
  by('measured-map').setAttribute('aria-label','Later measured pressure is hidden until revealed');
  for(const name of ['forecast-map','measured-map'])by(name).getContext('2d').clearRect(0,0,by(name).width,by(name).height);
  by('view').replaceChildren(...chosen.views.map(v=>new Option('Camera '+v+(v===3?' · reserved view':''),String(v))));
  by('time').max=String(chosen.frames.length-1);by('time').value=String(chosen.initial_sample);draw();
  try{
    if(!loaded.has(chosen.id)){
      const response=await fetch(new URL(chosen.readings,import.meta.url));if(!response.ok)throw Error('The recorded readings could not be opened.');
      const data=await response.arrayBuffer(),values=new Float32Array(data),truthLength=chosen.frames.length*2*42;
      if(id!==generation)return;
      if(values.length!==truthLength*(1+chosen.views.length*modes.length))throw Error('The reading count differs from the selected case.');
      loaded.set(chosen.id,{truth:values.subarray(0,truthLength),predictions:values.subarray(truthLength)});
    }
    if(id!==generation)return;record=loaded.get(chosen.id);draw();
  }catch(e){if(id===generation)by('status').textContent=e.message;}
}
for(const id of ['mode','view','lead'])by(id).onchange=()=>{revealed=false;draw();};
by('time').oninput=()=>{revealed=false;draw();};by('case').onchange=choose;
by('reveal').onclick=()=>{revealed=!revealed;draw();};
try{
  const r=await fetch(new URL('recordings.json',import.meta.url));if(!r.ok)throw Error('The recording list could not be opened.');
  cases=(await r.json()).cases;by('case').replaceChildren(...cases.map(c=>new Option(c.title,c.id)));choose();
}catch(e){by('status').textContent=e.message;}
addEventListener('pagehide',e=>{if(!e.persisted)rig.dispose();});
