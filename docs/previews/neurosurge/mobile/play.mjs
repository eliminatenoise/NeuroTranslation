import {BODY_MOTOR_MAP} from '../scene/src/ns-bodymap.mjs';
import {createActivity, composePose} from '../scene/src/ns-actions.mjs';
import {poseBodySegments} from '../scene/src/ns-body.mjs';
import {resolveAction, resolveActionSequence} from '../scene/src/ns-command-movements.mjs';
import {loadMesh,createCompactRenderer} from './render.mjs';
import {attachGamepad} from './gamepad.mjs';
import {bindLocalVoice} from '../scene/src/ns-local-voice.mjs';

const el=id=>document.getElementById(id);
const status=el('status');
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const article=document.querySelector('.scene');
const regions=BODY_MOTOR_MAP.regions.filter(r=>/_(shoulder|elbow|forearm|wrist|hand|hip|knee|ankle|toes)$/.test(r.id));
const regionById=new Map(BODY_MOTOR_MAP.regions.map(r=>[r.id,r]));
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const detail=new URL('../scene/example/preview.html',location.href);
detail.searchParams.set('graphics','detail');
if(new URLSearchParams(location.search).get('edition')?.toLowerCase()==='lite')detail.searchParams.set('edition','lite');
el('detail').href=detail.href;
const say=text=>{status.textContent=text;};
function category(part){
  const s=part.segment;
  if(/upperarm|girdle|clav/.test(s))return 'shoulder';
  if(/forearm|radius/.test(s))return 'elbow';
  if(/wrist/.test(s))return 'wrist';
  if(/hand|index|little|middle|ring|thumb/.test(s))return 'hand';
  if(/thigh|quad/.test(s))return 'hip';
  if(/shank|patella/.test(s))return 'knee';
  if(/hallux|toes/.test(s))return 'toes';
  if(/foot/.test(s))return 'ankle';
  return '';
}
function belongs(part,region){
  if(!region)return false;
  if(part.id==='FJ1800'||part.id==='FJ1801')return part.side===region.hemisphere;
  return part.side===region.bodySide && category(part)===region.id.split('_').at(-1);
}
const ident=Float64Array.of(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1);
const worldReflection=i=>i%4===0?-1:1;
const nativeHandRest = composePose({}).joints;
function leftTransforms(joints,rig,pose,observed,base){
  const hand=pose.joints;
  const arm={
    r_elbow_flex:clamp(pose.elbowDeltaDeg,0,145),r_shoulder_flex:pose.shoulderLiftDeg||0,r_shoulder_abd:pose.shoulderOutDeg||0,
    r_wrist_flex:hand.wrist_flex-nativeHandRest.wrist_flex,r_wrist_dev:hand.wrist_dev-nativeHandRest.wrist_dev,
    r_index_flex:hand.index_mcp_flex-nativeHandRest.index_mcp_flex,r_middle_flex:hand.middle_mcp_flex-nativeHandRest.middle_mcp_flex,
    r_ring_flex:hand.ring_mcp_flex-nativeHandRest.ring_mcp_flex,r_little_flex:hand.little_mcp_flex-nativeHandRest.little_mcp_flex,
    r_thumb_flex:hand.thumb_mcp_flex-nativeHandRest.thumb_mcp_flex,r_thumb_opp:hand.thumb_cmc_opp-nativeHandRest.thumb_cmc_opp
  };
  if(observed?.leftArm){
    const a=observed.leftArm;
    if(Number.isFinite(a.elbowDeg))arm.r_elbow_flex=a.elbowDeg;
    if(Array.isArray(a.upper) && a.upper.length===3 && a.upper.every(Number.isFinite)){
      const [x,y,z]=a.upper;
      const horizontal=Math.hypot(x,z), elevation=Math.atan2(horizontal,-y)*180/Math.PI;
      const scale=horizontal>.001?elevation/horizontal:0;
      arm.r_shoulder_flex=clamp(-z*scale,-60,180);
      arm.r_shoulder_abd=clamp(-x*scale,0,180);
    }
  }
  const source=poseBodySegments(rig,{...joints,...arm}),left={};
  for(const [id,m] of Object.entries(source)){
    if(!/^r_(upperarm|armwrap|forearm|radius|hand|thumb_|index_|middle_|ring_|little_)/.test(id))continue;
    const mirror=new Float64Array(16);
    for(let i=0;i<16;i++)mirror[i]=m[i]*worldReflection(i)*(i<4?-1:1);
    left['l_'+id.slice(2)]=mirror;
  }
  return {...base,...left};
}

async function json(url){const r=await fetch(url);if(!r.ok)throw Error('Could not load '+url);return r.json();}
async function start(){
  const phaseStart=performance.now();
  const [meta,rig,blob]=await Promise.all([json('./specimen.json'),json('./joints.json'),fetch('./specimen.bin').then(r=>{if(!r.ok)throw Error('Could not load the specimen.');return r.arrayBuffer();})]);
  if(globalThis.crypto?.subtle){
    const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',blob));
    if(Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('')!==meta.sha256)throw Error('The compact specimen checksum differs. Reload the page.');
  }
  const mesh=loadMesh(meta,blob);
  let raf=0,renderer,dirty=true,paused=false,map=false,held=false,lastWall=null,wakeUntil=0;
  let camera=null,observed=null,observedAt=-Infinity,cameraLoading=false,selectedPart=-1;
  let sequence=[],stepIndex=0,nextStep=0,history=null,lastName='',active=[];
  const gripOwners=new Map();
  let voice,gamepad;
  let state;
  let readyMs=0;
  const activity=createActivity({bodyMap:BODY_MOTOR_MAP,bodyJointLimits:rig.limits,introSeconds:0});
  state=activity.state;
  const initialRegion=regions.find(r=>r.id==='rh_knee')||regions[0];
  for(const region of regions)el('region').add(new Option(region.label,region.id));
  function setRegion(region,actionId){
    if(!regions.some(r=>r.id===region?.id))return;
    el('region').value=region.id;
    const menu=el('movement');menu.replaceChildren();
    for(const action of region.actions)menu.add(new Option(action.label,action.id));
    if(actionId && region.actions.some(a=>a.id===actionId))menu.value=actionId;
  }
  setRegion(initialRegion);
  const overlay=document.createElementNS('http://www.w3.org/2000/svg','svg');
  overlay.classList.add('electrical');overlay.setAttribute('viewBox','0 0 1000 1000');
  overlay.setAttribute('preserveAspectRatio','none');overlay.setAttribute('aria-hidden','true');
  el('specimen').after(overlay);
  function schedule(){
    dirty=true;
    if(!raf && !document.hidden)raf=requestAnimationFrame(frame);
  }
  renderer=createCompactRenderer(el('specimen'),mesh,schedule);
  const phase=()=>paused?'paused':'playing';
  function dispatch(events){state=activity.step(state,events,0);wakeUntil=Math.max(wakeUntil,state.t+2.7);schedule();}
  function ordinaryPose(t){
    const live=t-observedAt<350?observed:null;
    const joints={...state.bodyJointTargets,...(live?.joints||{})};
    if(Array.from(gripOwners.values()).includes('right')){
      Object.assign(joints,regionById.get('lh_hand').actions.find(a=>a.id==='lh_r_grasp').joints);
    }
    return leftTransforms(joints,rig,composePose(activity.drives(state)),live,poseBodySegments(rig,joints));
  }
  function level(){
    if(held)return .86;
    const age=state.lastTriggerAt==null?Infinity:state.t-state.lastTriggerAt;
    return age>=0&&age<1.1?clamp(Math.min(age/.13,(1.1-age)/.4),0,1):0;
  }
  function electrical(level){
    overlay.replaceChildren();
    if(!map||level<=.01||!active.length)return;
    const drawn=new Set();
    for(const move of active){
      const region=regionById.get(move.regionId);if(!region)continue;
      const cortex=mesh.parts.findIndex(p=>p.id===(region.hemisphere==='right'?'FJ1801':'FJ1800'));
      const target=mesh.parts.findIndex(p=>p.kind==='muscle'&&belongs(p,region));
      if(cortex<0||target<0||drawn.has(cortex+':'+target))continue;
      drawn.add(cortex+':'+target);
      for(const mirror of renderer.view.mirror?[false,true]:[false]){
        const a=renderer.centerOf(cortex,mirror),b=renderer.centerOf(target,mirror);
        const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1,points=[];
        for(let j=0;j<=11;j++){
          const f=j/11,noise=j===0||j===11||reduced.matches?0:Math.sin(j*19+Math.floor(state.t*10)*1.3)*.009*level;
          points.push([(a[0]+dx*f-dy/len*noise)*1000,(a[1]+dy*f+dx/len*noise)*1000].join(','));
        }
        const line=document.createElementNS(overlay.namespaceURI,'polyline');
        line.setAttribute('points',points.join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','#a6eaff');
        line.setAttribute('stroke-width',String(1.3+level));line.setAttribute('vector-effect','non-scaling-stroke');overlay.append(line);
      }
    }
  }
  function step(){
    const item=sequence[stepIndex];if(!item)return;
    active=item.actions||[item.action];
    dispatch([active.length>1?{type:'muscleGroup',movements:active}:active[0]]);
    nextStep=state.t+1.1;lastName=item.label||active[0].actionId;
    say(sequence.length>1?'Step '+(stepIndex+1)+' of '+sequence.length+' · '+lastName:lastName);
    const reg=regionById.get(active[0].regionId);if(reg)setRegion(reg,active[0].actionId);
  }
  function frame(now){
    raf=0;if(document.hidden)return;
    const dt=lastWall===null?0:Math.min(.07,(now-lastWall)/1000);
    lastWall=now;
    if(!paused && (sequence.length||state.t<wakeUntil||held||now-observedAt<400)){
      state=activity.step(state,[],dt);
      if(sequence.length&&state.t>=nextStep){
        if(++stepIndex<sequence.length)step();
        else{sequence=[];stepIndex=0;}
      }
      dirty=true;
    }
    if(dirty){
      dirty=false;
      const matrices=ordinaryPose(now),charge=level();
      renderer.pose(part=>matrices[part.segment]||ident,part=>active.some(a=>belongs(part,regionById.get(a.regionId)))?charge:part.kind==='eye'?charge*.82:0,selectedPart,map);
      renderer.draw();electrical(charge);
    }
    if(!paused && (sequence.length||held||state.t<wakeUntil||now-observedAt<400))raf=requestAnimationFrame(frame);
    else lastWall=null;
  }
  function play(steps){
    if(!steps.length)return;
    if(paused)togglePause();
    sequence=steps;stepIndex=0;history=steps;step();
  }
  function runCommand(){
    voice?.stop();
    const text=el('command').value.trim();
    const group=resolveActionSequence(text,BODY_MOTOR_MAP),one=group?null:resolveAction(text,BODY_MOTOR_MAP);
    if(group?.error){say(group.error);return;}
    if(!group&&!one){say('Use a named movement with a side, such as “bend my left knee”, or select a movement above.');return;}
    play(group?.steps||[{action:one,label:text}]);
  }
  function activate(){
    const region=regionById.get(el('region').value),action=region?.actions.find(a=>a.id===el('movement').value);
    if(action)play([{action:{type:'muscle',regionId:region.id,actionId:action.id},label:action.label}]);
  }
  function grip(on, owner='keyboard'){
    const hadLeft=Array.from(gripOwners.values()).includes('left');
    const hadRight=Array.from(gripOwners.values()).includes('right');
    if(on){
      if(paused||gripOwners.has(owner))return;
      const side=regionById.get(el('region').value)?.bodySide==='right'?'right':'left';
      gripOwners.set(owner,side);
    }else if(!gripOwners.delete(owner))return;
    const sides=new Set(gripOwners.values());
    held=sides.size>0;sequence=[];
    const actions=[];
    if(hadLeft!==sides.has('left'))actions.push({type:'grip',on:sides.has('left')});
    if(hadRight!==sides.has('right'))actions.push({type:'muscle',regionId:'lh_hand',actionId:sides.has('right')?'lh_r_grasp':'lh_r_open'});
    if(actions.length)dispatch(actions);
    active=Array.from(sides,side=>({regionId:side==='right'?'lh_hand':'rh_hand',actionId:side==='right'?'lh_r_grasp':'grasp_close'}));
    say(held?'Holding a grasp · '+Array.from(sides).join(' and '):'Grasp released');
  }
  function releaseInputs(){
    for(const key of Array.from(gripOwners.keys()))grip(false,key);
    gamepad?.release();
    voice?.stop();
  }
  function togglePause(){
    if(!paused){releaseInputs();camera?.stop();}
    paused=!paused;lastWall=null;
    el('pause').setAttribute('aria-pressed',String(paused));el('pause').textContent=paused?'Resume':'Pause';
    say(paused?'Paused':'Playing');schedule();
  }
  function reset(){
    releaseInputs();camera?.stop();observed=null;observedAt=-Infinity;state=activity.state;
    sequence=[];active=[];selectedPart=-1;stepIndex=0;wakeUntil=0;lastWall=null;say('Body reset');schedule();
  }
  function chooseAt(x,y){
    const index=renderer.pick(x,y);if(index<0)return;
    selectedPart=index;const part=mesh.parts[index];
    const region=regions.find(r=>r.bodySide===part.side && r.id.split('_').at(-1)===category(part));
    if(region)setRegion(region);
    say(part.label);schedule();
  }
  function zoom(f){renderer.view.zoom=clamp(renderer.view.zoom*f,.5,4);schedule();}
  function toggleMirror(){renderer.view.mirror=!renderer.view.mirror;el('mirror').setAttribute('aria-pressed',String(renderer.view.mirror));schedule();}
  function toggleMap(){map=!map;el('map').setAttribute('aria-pressed',String(map));schedule();}
  async function openCamera(){
    if(cameraLoading)return;
    if(camera?.visible){camera.close();return;}
    cameraLoading=true;releaseInputs();
    try{
      if(!camera){
        const {createCameraCapture}=await import('../scene/src/camera.mjs');
        camera=createCameraCapture({host:document.body,returnFocus:()=>el('camera').focus(),onPose:(result,selection,at)=>{
          observed=result;observedAt=result?(Number.isFinite(at)?at:performance.now()):-Infinity;schedule();
        }});
      }
      camera.openBodyPose();
    }catch{say('Camera controls are unavailable. You can still play with the movement controls.');}
    finally{cameraLoading=false;}
  }
  el('commands').addEventListener('submit',e=>{e.preventDefault();runCommand();});
  el('region').addEventListener('change',()=>setRegion(regionById.get(el('region').value)));
  el('activate').onclick=activate;el('repeat').onclick=()=>history?play(history):say('Choose a movement first.');
  el('map').onclick=toggleMap;el('mirror').onclick=toggleMirror;el('pause').onclick=togglePause;el('reset').onclick=reset;el('camera').onclick=openCamera;
  el('zoom-in').onclick=()=>zoom(1.23);el('zoom-out').onclick=()=>zoom(1/1.23);
  el('reset-view').onclick=()=>{renderer.reset();schedule();};
  const gripButton=el('grasp');
  gripButton.onpointerdown=e=>{if(e.button!==0)return;gripButton.setPointerCapture(e.pointerId);grip(true,'pointer:'+e.pointerId);};
  gripButton.onpointerup=gripButton.onpointercancel=gripButton.onlostpointercapture=e=>grip(false,'pointer:'+e.pointerId);
  gripButton.onclick=e=>{if(e.detail===0){grip(true,'button');setTimeout(()=>grip(false,'button'),400);}};
  const pointers=new Map();
  function geometry(){
    const a=Array.from(pointers.values());
    return a.length===1?{x:a[0].x,y:a[0].y,d:0}:{x:(a[0].x+a[1].x)/2,y:(a[0].y+a[1].y)/2,d:Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)};
  }
  article.addEventListener('pointerdown',e=>{
    if(e.target!==renderer.canvas||e.button!==0&&e.button!==2)return;
    const p={x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,moved:false,pan:e.shiftKey||e.button===2};
    pointers.set(e.pointerId,p);if(pointers.size>1)for(const q of pointers.values())q.moved=true;
    article.setPointerCapture(e.pointerId);renderer.canvas.focus({preventScroll:true});
  });
  article.addEventListener('pointermove',e=>{
    const p=pointers.get(e.pointerId);if(!p)return;
    const old=geometry();p.x=e.clientX;p.y=e.clientY;p.moved||=Math.hypot(p.x-p.x0,p.y-p.y0)>4;
    const curr=geometry(),box=renderer.canvas.getBoundingClientRect();
    if(pointers.size>1||p.pan){renderer.view.panX=clamp(renderer.view.panX+(curr.x-old.x)/box.width,-1,1);renderer.view.panY=clamp(renderer.view.panY+(curr.y-old.y)/box.height,-1,1);
      if(old.d>1&&curr.d>1)zoom(curr.d/old.d);
    }else if(p.moved){renderer.view.yaw+=(curr.x-old.x)*.012;renderer.view.pitch=clamp(renderer.view.pitch-(curr.y-old.y)*.010,-1.4,1.4);}
    schedule();
  });
  article.addEventListener('pointerup',e=>{const p=pointers.get(e.pointerId);if(p&&!p.moved&&!p.pan)chooseAt(e.clientX,e.clientY);pointers.delete(e.pointerId);});
  for(const name of ['pointercancel','lostpointercapture'])article.addEventListener(name,e=>pointers.delete(e.pointerId));
  article.addEventListener('contextmenu',e=>{if(e.target===renderer.canvas)e.preventDefault();});
  article.addEventListener('wheel',e=>{if(e.target!==renderer.canvas)return;e.preventDefault();zoom(Math.exp(clamp(-e.deltaY*.0015,-.5,.5)));},{passive:false});
  document.addEventListener('keydown',e=>{
    if(camera?.visible){
      const typing=e.target.closest('input,select,textarea,[contenteditable=true]');
      if(e.key==='Escape'||(!typing&&e.code==='KeyC'&&!e.ctrlKey&&!e.metaKey&&!e.altKey)){
        e.preventDefault();camera.close();releaseInputs();el('camera').focus({preventScroll:true});schedule();
      }
      return;
    }
    if(e.altKey||e.metaKey||e.ctrlKey||e.target.closest('input,select,textarea,summary,a'))return;
    if(e.target.closest('button') && ['Enter',' '].includes(e.key))return;
    const k=e.key.toLowerCase(),view=renderer.view;
    if(k==='f'){el('command-panel').open=true;el('command').focus();}else if(k==='m')toggleMap();else if(k==='e')toggleMirror();else if(k==='c')openCamera();
    else if(k==='escape'||k==='p')togglePause();else if(k===' '){if(!e.repeat)grip(true);}
    else if(k==='home'){renderer.reset();schedule();}
    else if(k==='+'||k==='=')zoom(1.2);else if(k==='-')zoom(1/1.2);
    else if(k.startsWith('arrow')){
      const x=Number(k==='arrowright')-Number(k==='arrowleft'),y=Number(k==='arrowdown')-Number(k==='arrowup');
      if(e.shiftKey){view.panX=clamp(view.panX+x*.05,-1,1);view.panY=clamp(view.panY+y*.05,-1,1);}
      else{view.yaw+=x*.13;view.pitch=clamp(view.pitch-y*.11,-1.4,1.4);}schedule();
    }else if(k==='a'||k==='d'){cycle(el('region'),k==='a'?-1:1);setRegion(regionById.get(el('region').value));say(el('region').selectedOptions[0].textContent);}
    else if(k==='w'||k==='s'){if(e.repeat)return;if(k==='s')cycle(el('movement'),1);activate();}
    else if(/^[1-9]$/.test(k) && Number(k)<=el('movement').options.length){el('movement').selectedIndex=Number(k)-1;activate();}
    else if(k==='enter')activate();else return;
    e.preventDefault();
  });
  document.addEventListener('keyup',e=>{if(e.code==='Space'&&held){grip(false);e.preventDefault();}});
  function suspend(){pointers.clear();releaseInputs();camera?.stop();observed=null;observedAt=-Infinity;lastWall=null;if(raf){cancelAnimationFrame(raf);raf=0;}}
  window.addEventListener('blur',()=>{pointers.clear();releaseInputs();});
  document.addEventListener('visibilitychange',()=>document.hidden?suspend():schedule());
  window.addEventListener('pagehide',suspend);window.addEventListener('pageshow',schedule);
  if(typeof ResizeObserver==='function')new ResizeObserver(schedule).observe(article);else window.addEventListener('resize',schedule);
  const commandPanel=el('command-panel'),field=el('command'),voiceStatus=el('voice-status');
  voice=bindLocalVoice({dialog:commandPanel,field,button:el('voice'),help:el('voice-help'),status:voiceStatus,
    onListen:()=>{field.focus();},onTranscript:text=>{field.value=text;voiceStatus.textContent='Review the command, then select Move.';}});
  commandPanel.addEventListener('toggle',()=>commandPanel.open?voice.open():voice.close());
  voice.open();
  function cycle(select,amount){select.selectedIndex=(select.selectedIndex+amount+select.options.length)%select.options.length;}
  gamepad=attachGamepad({grip:on=>grip(on,'controller'),activate,mirror:toggleMirror,map:toggleMap,pause:togglePause,
    region:d=>{cycle(el('region'),d);setRegion(regionById.get(el('region').value));},
    action:d=>cycle(el('movement'),d),orbit:(dx,dy)=>{renderer.view.yaw+=dx;renderer.view.pitch=clamp(renderer.view.pitch+dy,-1.4,1.4);schedule();},
    available:()=>!document.hidden&&!camera?.visible&&!['INPUT','SELECT'].includes(document.activeElement?.tagName)});
  window.__nsCompact=Object.freeze({inspect:()=>({phase:phase(),graphics:renderer.mode,region:el('region').value,action:state.lastMove?.actionId||null,
    simTime:state.t,moveSeq:state.moveSeq,step:sequence.length?stepIndex+1:0,sequenceLength:sequence.length,grip:held,gripSides:[...new Set(gripOwners.values())],gamepadReady:!!gamepad?.armed,map,draws:renderer.draws,
    view:{...renderer.view},bodyJointTargets:{...state.bodyJointTargets},selectedPart:selectedPart>=0?mesh.parts[selectedPart].id:null,
    cameraOpen:!!camera?.visible,triangleCount:mesh.triangleCount,vertices:mesh.vertexCount,buffer:[renderer.canvas.width,renderer.canvas.height],
    startupMs:readyMs})});
  readyMs=Math.round(performance.now()-phaseStart);document.body.dataset.phase='playing';say('Choose a region and activate its movement.');schedule();
}
start().catch(error=>{
  console.error('Compact game:',error.message);document.body.dataset.phase='failed';
  say('The compact game could not load its anatomy. Check the connection, then reload this page.');
  const retry=document.createElement('button');retry.textContent='Reload compact game';retry.onclick=()=>location.reload();status.after(retry);
});
