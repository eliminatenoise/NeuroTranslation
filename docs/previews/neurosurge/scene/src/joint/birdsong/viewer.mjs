import {edges} from './inference.mjs';
const e=id=>document.getElementById(id),past='#65d5d5',predicted='#ffc47b',measured='#b6a1ff',grid='#3b535f';
const worker=new Worker(new URL('worker.mjs',import.meta.url),{type:'module'});
let recordings=[],clip,frame=0,revealed=false,forecast=null,serial=0,uploaded=null,userName='',audioCtx,source=null;
let savedUpload=null,pendingUpload=null,uploadNumber=0;
const audioCache=new Map(),fmt=v=>Number.isFinite(v)?Number(v.toPrecision(4)).toString():'Unavailable';
const names={mean:'fitting-data average',last:'last reading',clock:'elapsed motif time',neural:'electrodes',sound:'sound',both:'electrodes and sound',
             scratch:'from-scratch ensemble',transfer:'grasp-initialized ensemble',linear:'linear model'};
function describe(rule){if(!rule)return '';if(names[rule])return names[rule];const [a,b]=rule.split('_');return names[a]+' using '+names[b];}
function options(select,rows){select.replaceChildren(...rows.map(([k,v])=>new Option(v,k)));}
options(e('band'),edges.slice(0,-1).map((x,i)=>[String(i),x+'–'+edges[i+1]+' Hz']));
options(e('channel'),Array.from({length:85},(_,i)=>[String(i),'Channel '+(i+1)]));
function record(){return uploaded||clip?.frames[frame]?.input;}
function gold(){return !uploaded&&revealed?clip?.frames[frame]?.observed:null;}
function canvas(id){
  const node=e(id),rect=node.getBoundingClientRect(),w=Math.max(1,Math.round(rect.width)),h=Math.max(1,Math.round(rect.height)),r=Math.min(devicePixelRatio||1,2);
  if(node.width!==Math.round(w*r)||node.height!==Math.round(h*r)){node.width=Math.round(w*r);node.height=Math.round(h*r);}
  const c=node.getContext('2d');c.setTransform(r,0,0,r,0,0);c.clearRect(0,0,w,h);c.font='11px system-ui,sans-serif';c.lineJoin='round';c.lineCap='round';return {c,w,h};
}
function line(c,points,ink,width=1){if(!points.length)return;c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.lineWidth=width;c.strokeStyle=ink;c.stroke();}
function dot(c,[x,y],ink,ring=false){c.beginPath();c.arc(x,y,ring?6:4,0,Math.PI*2);if(ring){c.lineWidth=2;c.strokeStyle=ink;c.stroke();}else{c.fillStyle=ink;c.fill();}}
function spectrum(r){
  const {c,w,h}=canvas('spectrum'),a=Number(e('angle').value)*Math.PI/180;
  const scale=Math.min(w*.64,h*1.5),origin=[w*.48,h*.79];
  const project=(t,b,v)=>{
    const x=(t-.5)*scale,y=(b-.5)*scale*.47;
    return [origin[0]+x*Math.cos(a)-y*Math.sin(a),origin[1]+.36*(x*Math.sin(a)+y*Math.cos(a))-Math.max(-1,Math.min(v,18))*h*.036];
  };
  for(let j=0;j<8;j++)line(c,[project(0,j/7,0),project(1,j/7,0)],grid);
  for(const j of [0,.25,.5,.75,1])line(c,[project(j,0,0),project(j,1,0)],grid);
  const history=r.band_energy||(uploaded?savedUpload?.pastBands:null);
  if(history){
    for(let b=6;b>=0;b--)for(let t=0;t<7;t++){
      const corners=[[t,b],[t+1,b],[t+1,b+1],[t,b+1]];
      const points=corners.map(([i,j])=>project(i/9,j/7,history[i][j]));
      c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();
      c.fillStyle='hsla(182,56%,'+(21+Math.min(20,history[t][b]*1.6))+'%,.72)';c.fill();line(c,[...points,points[0]],'rgba(110,215,212,.5)',.8);
    }
  }
  const band=Number(e('band').value);
  for(const [v,ink,ring] of [[forecast?.band_energy,predicted,false],[gold()?.band_energy,measured,true]]){
    if(v){const points=v.map((x,i)=>project(1,i/7,x));line(c,points,ink,2.3);dot(c,points[band],ink,ring);}
  }
  c.fillStyle='#bfced6';c.fillText('Earlier 320 ms',10,h-10);c.fillText('Forecast at +40 ms',Math.max(115,w-115),h-10);
}
function events(r){
  const {c,w,h}=canvas('events'),ch=Number(e('channel').value),values=r.event_counts?.map(row=>row[ch])||[];
  const p=forecast?.expected_events?.[ch],m=gold()?.events?.[ch];
  const top=Math.max(1,...values,Number.isFinite(p)?p:0)*1.16;
  const pos=(j,v)=>[22+(w-41)*j/8,h-24-(h-43)*Math.min(v,top)/top];
  for(const a of [0,.5,1])line(c,[pos(0,a*top),pos(8,a*top)],grid);
  if(values.length){line(c,values.map((v,j)=>pos(j,v)),past,2.5);if(Number.isFinite(p))line(c,[pos(7,values[7]),pos(8,p)],predicted,2);}
  if(Number.isFinite(p))dot(c,pos(8,p),predicted);if(Number.isFinite(m))dot(c,pos(8,m),measured,true);
  c.fillStyle='#bfced6';c.fillText('−280 ms',10,h-6);c.fillText('+40 ms',w-42,h-6);
  if(Number.isFinite(m)&&m>top)c.fillText('Measured count exceeds earlier scale',10,13);
}
function waveform(r){
  const {c,w,h}=canvas('wave');
  let bands=clip?.waveform,len=clip?.recorded_samples,at=clip?.frames[frame]?.issue_sample;
  if(uploaded){
    const raw=r.microphone_samples;
    if(!Array.isArray(raw)){c.fillStyle='#a6b8c4';c.fillText('This history contains band values.',12,h/2+3);return;}
    len=raw.length;at=len;const peak=Math.max(1,...raw.map(Math.abs));bands=[];
    for(let i=0;i<len;i+=50){const part=raw.slice(i,i+50);bands.push([Math.min(...part)/peak,Math.max(...part)/peak]);}
  }
  if(!bands)return;
  const current=w*Math.min(1,(at+1)/len);line(c,[[0,h/2],[w,h/2]],grid);
  bands.forEach(([lo,hi],i)=>{
    const x=(i+.5)*w/bands.length,end=(i+1)*w/bands.length;
    if(revealed||end<=current){line(c,[[x,h/2-h*.45*hi],[x,h/2-h*.45*lo]],end<=current?past:measured,Math.max(1,w/bands.length-1));}
  });
  line(c,[[current,3],[current,h-3]],predicted,1.7);
}
function draw(){
  const r=record();if(!r)return;
  const band=Number(e('band').value),ch=Number(e('channel').value),target=gold();
  spectrum(r);events(r);waveform(r);
  e('band-pred').textContent=fmt(forecast?.band_energy?.[band]);
  e('count-pred').textContent=fmt(forecast?.expected_events?.[ch]);
  e('band-true').textContent=revealed?fmt(target?.band_energy?.[band]):'Hidden';
  e('count-true').textContent=revealed?fmt(target?.events?.[ch]):'Hidden';
  e('band-error').textContent=revealed&&Number.isFinite(forecast?.band_energy?.[band])&&target?fmt(Math.abs(forecast.band_energy[band]-target.band_energy[band])):'—';
  e('truth-key').hidden=!revealed;e('time').textContent=uploaded?'End of supplied history':r.elapsed_ms+' ms into the motif';
  const off=!!uploaded;e('frame').disabled=off;e('previous').disabled=off||frame===0;e('next').disabled=off||frame===clip.frames.length-1;
  e('reveal').disabled=off;e('reveal').setAttribute('aria-pressed',String(revealed));e('reveal').textContent=revealed?'Hide measurement':'Reveal measurement';
  e('play').disabled=!!uploaded&&!Array.isArray(r.microphone_samples);e('play-all').hidden=!!uploaded||!revealed;
  e('energy-source').textContent=forecast?.band_energy===null?'Repeating sound requires an earlier microphone reading.':forecast?.used.energy?'Energy uses the '+describe(forecast.used.energy)+'. Values are log band power in the source microphone scale.':'';
  e('count-source').textContent=forecast?.expected_events===null?'Repeating a count requires an earlier electrode reading.':forecast?.used.counts_standardized?'Event counts use the '+describe(forecast.used.counts_standardized)+'.':'';
  if(revealed&&!target&&!uploaded)e('status').textContent='The source mask or motif boundary excludes this later interval from scoring.';
}
function request(){
  const r=record();if(!r)return;const id=++serial;forecast=null;e('status').setAttribute('aria-busy','true');e('status').textContent='Calculating the forecast…';draw();
  worker.postMessage({id,record:r,mode:e('inputs').value,method:e('method').value});
}
worker.onmessage=({data})=>{
  if(typeof data.id==='string'){
    if(data.id!==pendingUpload?.id)return;
    const item=pendingUpload;pendingUpload=null;
    if(data.error){e('file-status').textContent=data.error;return;}
    savedUpload={...item,pastBands:data.pastBands};stopAudio();uploaded=item.record;userName=item.name;revealed=false;
    if(![...e('record').options].some(o=>o.value==='user'))e('record').append(new Option('Your history','user'));
    e('record').value='user';e('inputs').value=item.mode;
    e('file-status').textContent='Loaded '+userName+'. Choose a method to run on this history.';request();return;
  }
  if(data.id!==serial)return;
  e('status').setAttribute('aria-busy','false');
  if(data.error){forecast=null;e('status').textContent=data.error;draw();return;}
  forecast=data.value;e('status').textContent=uploaded?'Calculated from '+userName+' on this device.':
    'Recorded '+clip.date.slice(0,4)+'-'+clip.date.slice(4,6)+'-'+clip.date.slice(6)+' · same bird · forecast '+(frame+1)+' of '+clip.frames.length;
  draw();
};
worker.onerror=()=>{e('status').textContent='The local model could not start. Use the included launcher to open all study files together.';};
let playRequest=0;
function stopAudio(){
  ++playRequest;
  if(source){source.onended=null;try{source.stop();}catch{}source=null;}
  e('stop').hidden=true;e('audio-status').textContent='';
}
async function play(all){
  stopAudio();
  const token=playRequest,r=record();
  try{
    const Context=window.AudioContext||window.webkitAudioContext;if(!Context)throw Error('This browser does not provide audio playback.');
    audioCtx??=new Context();await audioCtx.resume();let buf,end;
    if(uploaded){
      const pcm=r.microphone_samples;if(!Array.isArray(pcm))throw Error('Supply microphone samples to play an uploaded waveform.');
      buf=audioCtx.createBuffer(1,pcm.length,25000);const peak=Math.max(1,...pcm.map(Math.abs));buf.copyToChannel(Float32Array.from(pcm,x=>.75*x/peak),0);end=buf.duration;
    }else{
      if(!audioCache.has(clip.audio)){
        const url=clip.audio;const promise=fetch(url).then(response=>{if(!response.ok)throw Error('Could not read the audio clip.');return response.arrayBuffer();}).then(bytes=>audioCtx.decodeAudioData(bytes));
        audioCache.set(url,promise);promise.catch(()=>audioCache.delete(url));
      }
      buf=await audioCache.get(clip.audio);end=all?buf.duration:Math.min(buf.duration,(clip.frames[frame].issue_sample+1)/clip.sample_rate_hz);
    }
    if(token!==playRequest)return;source=audioCtx.createBufferSource();source.buffer=buf;source.connect(audioCtx.destination);
    e('stop').hidden=false;e('audio-status').textContent=all?'Playing the complete recorded motif.':'Playing sound measured up to the forecast time.';
    source.onended=()=>{if(token===playRequest){source=null;e('stop').hidden=true;e('audio-status').textContent='Playback finished.';}};
    source.start(0,0,end);
  }catch(err){if(token===playRequest)e('audio-status').textContent=err.message;}
}
function choose(){
  stopAudio();const sel=e('record').value;if(sel==='user'){if(!savedUpload)return;uploaded=savedUpload.record;userName=savedUpload.name;e('inputs').value=savedUpload.mode;}else{uploaded=null;clip=recordings[Number(sel)];}
  frame=0;revealed=false;e('frame').max=clip.frames.length-1;e('frame').value=0;request();
}
function step(i){if(uploaded)return;stopAudio();frame=Math.max(0,Math.min(clip.frames.length-1,i));e('frame').value=frame;revealed=false;request();}
e('record').onchange=choose;e('frame').oninput=()=>step(Number(e('frame').value));e('previous').onclick=()=>step(frame-1);e('next').onclick=()=>step(frame+1);
e('inputs').onchange=e('method').onchange=()=>{
  stopAudio();
  revealed=false;
  request();
};
e('angle').oninput=e('channel').onchange=e('band').onchange=draw;
e('reveal').onclick=()=>{revealed=!revealed;stopAudio();if(!revealed)e('status').textContent='Forecast shown. The later measurement is hidden.';draw();};
e('play').onclick=()=>play(false);e('play-all').onclick=()=>play(true);e('stop').onclick=stopAudio;
e('upload').onchange=async()=>{
  const file=e('upload').files[0];if(!file)return;
  try{
    const r=JSON.parse(await file.text());if(r?.format!==1||r.history_end_ms?.length!==8)throw Error('Choose a format 1 measurement history.');
    if(!Array.isArray(r.event_counts)&&!Array.isArray(r.band_energy)&&!Array.isArray(r.microphone_samples))throw Error('Supply electrode counts, microphone samples or band energies.');
    const mode=r.event_counts?(r.band_energy||r.microphone_samples?'both':'neural'):'sound';
    pendingUpload={id:'upload-'+(++uploadNumber),record:r,name:file.name,mode};
    e('file-status').textContent='Checking '+file.name+'…';
    worker.postMessage({id:pendingUpload.id,record:r,mode,method:'linear',previewBands:true});
  }catch(err){e('file-status').textContent=err.message;}
};
window.addEventListener('pagehide',()=>{stopAudio();worker.terminate();audioCtx?.close();});
window.addEventListener('keydown',event=>{if(event.key==='Escape'&&window.parent!==window)window.parent.postMessage('ns-close-grasp-study',location.origin);});
new ResizeObserver(draw).observe(e('spectrum'));
try{
 const response=await fetch('recordings.json');if(!response.ok)throw Error();
 recordings=(await response.json()).recordings;options(e('record'),recordings.map((c,i)=>[String(i),c.date.slice(0,4)+'-'+c.date.slice(4,6)+'-'+c.date.slice(6)]));
 e('record').disabled=false;choose();
}catch{e('status').textContent='The recording file could not be read. Open the extracted folder with its launcher.';}
