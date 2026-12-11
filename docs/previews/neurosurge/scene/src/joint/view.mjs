import {cameraDisplaySnapshot,prepareObservation} from '../observation-display.mjs';
import {BONES,WRIST,TRACKED_POINTS,trackedPoint,observation,endpoint,observeTarget,parseGoal,virtualFrame,checkGoal,virtualUnits} from './landmark.mjs';
import {captureSource,readKeyframes} from './media.mjs';
import {ankleNames, calibratedPose, hipJoints, poseForSelection, sideArmParts, sideLegs, trackedLimbs, trackingChoices} from '../camera/limb-pose.mjs';
import {createVideoTakeWindow, pictureOffsetMs, poseForFollow} from '../camera/limb-take.mjs';
import {handSelections, handTrackingMessages} from '../camera/hand-pose.mjs';
import {localMotion} from './forecast-controls.mjs';
import {advanceCameraHistory,cameraForecasts,movementForecast,newCameraHistory,queueCameraForecast} from './adaptive-motion.mjs';
import {describeLiveForecast,liveForecastWindow} from './live-clock.mjs';

import {bindTouch, isTouchQuestion, touchPanel} from './touch.mjs';

const markup=`
<header class="joint-title"><div><h1>Movement mirror</h1></div><div><button data-size type="button">Compact</button> <button data-close type="button">Close</button></div></header>
<div class="joint-layout"><div class="joint-stage">
<canvas width="640" height="480" aria-label="Skeleton, selected tracked point and its forecast"></canvas>
<p class="joint-key"><span>● Observed or simulated</span><span class="joint-selection" hidden><span aria-hidden="true">⌜⌟</span> Selected point</span><span>◎ Forecast +120 ms</span></p>
<p data-point-cue role="status"></p><p data-frame>Waiting for movement.</p><p data-camera-follow role="status" hidden></p><p data-forecast></p><p data-live-timing hidden></p><p data-score></p><p data-goal role="status"></p>
<p data-take-status role="status" hidden></p><button data-take-command type="button" hidden>Open Command box</button>
</div><div class="joint-inputs"><fieldset><legend>Forecast inputs</legend>
<label>Source <select data-source><option value="camera">Live camera</option><option value="clip">Recorded video</option><option value="stills">Timestamped stills</option></select></label>
<p data-hint>Face the camera with your shoulders, elbows and wrists in view.</p>
<label data-clip-wrap hidden>Local video <input data-clip type="file" accept="video/*"></label>
<div data-stills-wrap hidden><label>Still images <input data-stills type="file" multiple accept="image/*"></label>
<p data-names></p><label>Times in seconds, in file order <input data-times placeholder="0, .1, .2, .3, .4"></label></div>
<label data-follow-wrap hidden>Body follows <select data-follow aria-describedby="joint-follow-help"></select></label>
<p id="joint-follow-help" hidden>Choose what moves the avatar. Choose Forecast only to keep manual control. Show a clear knee bend to start following a knee in live or side-view leg tracking.</p>
<label>Point to forecast <select data-side><option value="auto">Either visible wrist</option></select></label>
<p id="joint-forecast-help" hidden>The forecast can use a different point, including a hip or ankle. It shows where that point may appear in the image 0.12 seconds later.</p>
<label>Forecast method <select data-method aria-describedby="joint-method-help"><option value="model">NeuroTranslate 0.0</option><option value="adaptive">Adapt to recent tracking</option><optgroup label="Human motion"><option value="human">Human motion model</option><option value="human_adaptive">Human motion with tracking feedback</option></optgroup><optgroup label="Known movement"><option value="A1D1">Walking</option><option value="A3D1">Squat</option><option value="A6D1">Shoulder press</option><option value="A9D3">Jumping jacks</option></optgroup></select></label>
<p id="joint-method-help">The human motion model estimates where the selected body point will appear 0.12 seconds later. Tracking feedback adjusts its contribution as later frames arrive. Choose a named movement when you already know the action.</p>
<p><a href="https://eliminatenoise.github.io/NeuroTranslation/reaching-ultrasound-300ms/" target="_blank" rel="noopener">300 ms reaching forecast from recorded readings</a></p>
<p id="joint-take-help" hidden>Save up to eight seconds of tracked movement for the limbs the avatar follows. The movement readings stay in this tab.</p>
<button data-start type="button">Start camera</button> <button data-save-take type="button" aria-describedby="joint-take-help" hidden disabled>Save take</button> <button data-stop type="button" disabled>Stop</button>
<video muted playsinline hidden></video><p data-status role="status">Camera off. Images stay on this device.</p>
</fieldset><form><label for="joint-outcome"><strong>Virtual movement goal</strong></label>
<input id="joint-outcome" maxlength="240" value="Raise my left hand above my shoulder">
<button type="submit">Run virtual goal</button> <button data-voice type="button">Dictate locally</button>
<p data-language role="status">Try “Raise my left hand above my shoulder.” The avatar attempts the goal. The ring forecasts its wrist.</p></form>
${touchPanel}
<details><summary>Virtual brain</summary><p>The model ranks three units from invented spike histories. This example uses separate inputs.</p><button data-brain type="button">Score virtual units</button><output data-brain-output></output></details>

<details><summary>Measurements and limits</summary><p>The tracker estimates joint positions in each image. The forecast uses five frames to predict where the selected point will be 120 ms later. Both scores use the same tracked frame within 40 ms of the target time. The stay-put forecast uses the last tracked position. A virtual goal uses a simulated frame for both scores.</p><p>In live camera mode, the marker expires at its target time. A result that comes back late can still be scored. Timing uses the browser's camera timestamp when available. Otherwise it starts when the tracker takes the image, so it leaves out earlier camera delay.</p><p>Results are in image pixels. Sparse pictures and tracking losses can leave gaps. NeuroTranslate 0.0's attention model learned from animal tracks. The human motion model learned from Carnegie Mellon and Georgia Tech optical recordings. Human motion with tracking feedback combines it with the earlier blend. The two-camera benchmark used 86 people. Accuracy with a physical webcam on this computer remains unmeasured. The game measures a virtual goal on the drawn body in metres.</p><p><a href="${new URL('./model/NOTICE.html',import.meta.url)}">NeuroTranslate 0.0 sources</a> · <a href="${new URL('./model/HUMAN-CAMERA.html',import.meta.url)}">Human motion sources and results</a></p></details>
<p data-model></p>
</div></div>
<details data-spatial-panel><summary>3D motion forecast</summary>
<p>One camera estimates the positions of visible joints relative to the midpoint of your hips. Depth is estimated. Keep both hips and the selected point in view. The green outline shows the 120 ms forecast. Keeping the last estimate gave the smaller error in our two-person single-camera test.</p>
<label>3D method <select data-spatial-method><option value="hold">Keep the last position</option><option value="model">Trained 3D model</option></select></label>
<canvas data-spatial-canvas width="470" height="270" aria-label="Estimated body and movement relative to the hips" style="display:block;width:100%;height:auto"></canvas>
<button type="button" data-turn-left>Turn 3D view left</button><button type="button" data-turn-right>Turn 3D view right</button>
<p data-spatial-value>Waiting for a camera, recorded video or timestamped pictures.</p><p data-spatial-score></p>
<a data-spatial-study target="_blank" rel="noopener">Open the recorded 3D study</a></details>`;
const finitePair=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite);
const dedicatedChoices=new Set([...Object.keys(sideArmParts),...Object.keys(hipJoints),...Object.keys(sideLegs),...Object.keys(handSelections)]);
export function bindJointView({host,onPose=()=>{},embedded=false,readRig=null,onClose=()=>{},onSaveTake=null,onOpenCommand=null,backend='local-model'}) {
  const node=document.createElement('section');
  node.className='joint-view'+(embedded?' joint-overlay':'');
  if (embedded) node.tabIndex = -1;
  node.setAttribute('aria-label','Movement mirror'); node.innerHTML=markup;
  host.append(node);
  const el=s=>node.querySelector(s), text=(s,v)=>{el(s).textContent=v;};
  const browserModel = backend === 'browser';
  text('[data-model]', browserModel ? 'NeuroTranslate 0.0 runs in this browser.' : 'Waiting for the local NeuroTranslate model.');
  const canvas=el('canvas'),ctx=canvas.getContext('2d'),video=el('video');
  const liveTiming=el('[data-live-timing]');
  const displayFrame=cameraDisplaySnapshot(canvas);
  const stageImage=document.createElement('canvas'), frameCtx=stageImage.getContext('2d',{alpha:false});
  const source=el('[data-source]'),pointControl=el('[data-side]'),followControl=el('[data-follow]'),goalField=el('#joint-outcome');
  const methodControl=el('[data-method]');
  const spatialPanel=el('[data-spatial-panel]');
  el('[data-spatial-study]').href=new URL('./spatial/index.html',import.meta.url).href;
  let spatialView=null;
  spatialPanel.addEventListener('toggle',async()=>{
    if(!spatialPanel.open){spatialView?.clear();return;}
    try {
      const module=await import('./spatial/live.mjs');
      if(spatialPanel.open&&node.isConnected){spatialView??=module.bindSpatial(spatialPanel);spatialView.clear();}
    }catch{ text('[data-spatial-value]','The 3D model could not be loaded.'); }
  });
  if (!browserModel) methodControl.querySelector('option[value="adaptive"]').remove();
  const cameraFollow=el('[data-camera-follow]'), title=el('.joint-title h1');
  const pointCue=el('[data-point-cue]'), selectionKey=el('.joint-selection');
  const startButton=el('[data-start]'), stopButton=el('[data-stop]'), sizeButton=el('[data-size]');
  const saveTake = el('[data-save-take]');
  const takeStatus = el('[data-take-status]');
  const takeCommand = el('[data-take-command]');
  const canSaveTake = embedded && Boolean(onSaveTake);
  let takeWindow = null;
  if (canSaveTake) {
    saveTake.hidden = false;
    el('#joint-take-help').hidden = false;
  }
  const partList=new Intl.ListFormat('en');
  if (embedded) {
    title.tabIndex=-1;
    el('[data-follow-wrap]').hidden=false;
    el('#joint-follow-help').hidden=false;
    el('#joint-forecast-help').hidden=false;
    pointControl.setAttribute('aria-describedby','joint-forecast-help');
    for (const choice of ['armsAndKnees','leftArm','rightArm','bothArms','leftLeg','rightLeg','bothKnees',...dedicatedChoices]) {
      followControl.add(new Option(trackingChoices[choice].name, choice));
    }
    followControl.add(new Option('Forecast only', 'none'));
  }
  for (const [key, point] of Object.entries(TRACKED_POINTS)) {
    const title=point.label[0].toUpperCase()+point.label.slice(1);
    pointControl.add(new Option(title,key));
  }
  const comparisons=new Set();
  let media=null,epoch=0,controller=new AbortController(),pending=null,busy=false,rows=[],latest=null,shown=null,schedule=null,modelHash=null,recognizer=null,active=false,simSide=null,lastIssue=-Infinity,activePoint=null;
  let markerTimer;
  let adaptiveHistory=newCameraHistory(), browserPredictor=null;
  let humanModule=null,humanFeedback=null;
  const usingHuman=()=>['human','human_adaptive'].includes(methodControl.value);
  const usingFeedback=()=>['adaptive','human_adaptive'].includes(methodControl.value);
  let lastComparisonIssue=-Infinity;
  let lastBodyPose = null, bodyRevision = 0;
  let captureChoice = null, kneeState = {}, lastKneeTime = null;
  const poseChoice = () => dedicatedChoices.has(followControl.value) ? followControl.value : 'armsAndKnees';
  function resetKnees() {
    kneeState={};
    lastKneeTime=null;
  }
  if (!embedded) {el('[data-close]').hidden=true;el('[data-size]').hidden=true;}
  function compact(value) {
    const collapsed=embedded && value;
    const hidesFocus=collapsed && el('.joint-inputs').contains(document.activeElement);
    if (collapsed !== node.classList.contains('joint-compact')) {
      if (collapsed) {
        stopDictation();
        sizeButton.before(saveTake,stopButton);
      } else startButton.after(saveTake,stopButton);
    }
    node.classList.toggle('joint-compact',collapsed);
    sizeButton.textContent=value?'Controls':'Compact';
    sizeButton.setAttribute('aria-expanded',String(!value));
    if (hidesFocus) title.focus({preventScroll:true});
  }
  el('[data-size]').onclick=()=>compact(!node.classList.contains('joint-compact'));

  function clearTake() {
    takeWindow = null;
    saveTake.disabled = true;
  }
  function refreshTake() {
    const disabled = !takeWindow?.hasSamples;
    if (saveTake.disabled !== disabled) saveTake.disabled = disabled;
  }
  function advanceVideoTake() {
    if (source.value === 'stills' || video.seeking || !takeWindow) return;
    takeWindow.advance(video.currentTime * 1000);
    refreshTake();
  }
  function updateTake(frame, pose, firstPictureTime) {
    const limb = followControl.value;
    if (!canSaveTake || !Object.hasOwn(trackingChoices, limb)) return;
    // Picture times define the spacing for replay. A long video gap releases
    // the avatar during replay instead of holding the previous movement.
    const pictureTimes = firstPictureTime !== undefined;
    const time = pictureTimes ? pictureOffsetMs(frame.t, firstPictureTime) : frame.t * 1000;
    takeWindow ??= createVideoTakeWindow(limb, pictureTimes ? Infinity : 400, {pictureTimes});
    takeWindow.observe(pose, time, frame.wrists, frame.armGeometry);
    refreshTake();
  }
  saveTake.onclick = () => {
    if (source.value === 'clip' && video.seeking) return;
    advanceVideoTake();
    const take = takeWindow?.finish();
    const kind = {camera:'camera', clip:'video', stills:'pictures'}[source.value];
    if (!take || !onSaveTake(take, kind)) return;
    takeStatus.hidden = false;
    takeStatus.textContent = 'Take saved. In the Command box, type “replay my take”.';
    takeCommand.hidden = !onOpenCommand;
  };
  takeCommand.onclick = () => onOpenCommand?.();

  function paint() {
    const w=latest?.w??640,h=latest?.h??480;
    if (!prepareObservation(canvas,ctx,w,h)) return;
    ctx.fillStyle='#102a32';ctx.fillRect(0,0,w,h);
    if(latest?.photo) {ctx.drawImage(stageImage,0,0,w,h);ctx.fillStyle='rgba(7,24,29,.22)';ctx.fillRect(0,0,w,h);}
    const xy=latest?.xy??virtualFrame('left',0);
    function line(a,b,clr,width) {if(!finitePair(a)||!finitePair(b))return;ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle=clr;ctx.lineWidth=width;ctx.stroke();}
    if(!latest?.photo) {ctx.fillStyle='#abbdba';ctx.beginPath();ctx.arc(320,100,31,0,Math.PI*2);ctx.fill();}
    for(const [a,b] of BONES)line(xy[a],xy[b],latest?.photo?'#cbf7e5':'#97beb0',Math.max(2,w*.009));
    for(const p of xy) if(finitePair(p)){ctx.fillStyle='#c6ffe1';ctx.beginPath();ctx.arc(...p,Math.max(2,w*.007),0,Math.PI*2);ctx.fill();}
    const selected=latest?.photo && activePoint!==null ? xy[activePoint] : null;
    if (finitePair(selected)) {
      const [x,y]=selected;
      const radius=Math.max(7,w*.017);
      ctx.beginPath();
      for (const [side,vertical] of [[-1,-1],[1,-1],[1,1],[-1,1]]) {
        ctx.moveTo(x+side*radius*.48,y+vertical*radius);
        ctx.lineTo(x+side*radius,y+vertical*radius);
        ctx.lineTo(x+side*radius,y+vertical*radius*.48);
      }
      ctx.strokeStyle='#102a32';ctx.lineWidth=5;ctx.stroke();
      ctx.strokeStyle='#75f3f6';ctx.lineWidth=2;ctx.stroke();
    }
    const targetAhead = shown && latest && (shown.deadline === undefined
      ? latest.t <= shown.issue + .18
      : performance.now() < shown.deadline && latest.t < shown.issue + shown.lead);
    if(targetAhead && shown.point!==undefined && finitePair(xy[shown.point])) {
      line(shown.origin,shown.pred,'#ffba61',3);
      ctx.strokeStyle='#ffba61';ctx.lineWidth=3;ctx.beginPath();ctx.arc(...shown.pred,Math.max(6,w*.016),0,Math.PI*2);ctx.stroke();
    }
  }
  function clearHistory(reason='', {keepImage=false}={}) {
    spatialView?.clear();
    clearTimeout(markerTimer);
    liveTiming.hidden=true;liveTiming.textContent='';
    epoch++;controller.abort();controller=new AbortController();pending=null;rows=[];shown=null;lastIssue=-Infinity;activePoint=null;
    adaptiveHistory=newCameraHistory();
    humanFeedback=humanModule?.newHumanFeedback()??null;
    delete node.dataset.humanCheckpoint;
    if (!keepImage) latest=null;
    pointCue.textContent='';
    selectionKey.hidden=true;
    comparisons.clear();lastComparisonIssue=-Infinity;
    text('[data-frame]',reason||'Waiting for movement.');text('[data-forecast]','');text('[data-score]','');paint();
  }
  function applyCapturePose(pose) {
    lastBodyPose = pose;
    onPose(pose);
  }
  function releaseCapturePose() {
    bodyRevision++;
    applyCapturePose(null);
  }
  function cameraMessage(message) {
    if (!cameraFollow.hidden && cameraFollow.textContent !== message) cameraFollow.textContent=message;
  }
  function showCameraFollow(pose, observed, kind) {
    if (cameraFollow.hidden) return;
    const choice = trackingChoices[followControl.value];
    if (!choice) {
      cameraMessage('Manual body controls. Forecasts use the source images.');
      return;
    }
    const followed = trackedLimbs(pose), seen = trackedLimbs(observed);
    const accepted = choice.parts.filter(limb => followed.includes(limb));
    const names = limbs => partList.format(limbs.map(limb => (ankleNames[limb] ?? trackingChoices[limb].name).toLowerCase()));
    const missing = choice.parts.filter(limb => !followed.includes(limb));
    const waitingForBend = kind==='camera' || Object.hasOwn(sideLegs,followControl.value)
      ? missing.filter(limb => limb.endsWith('Leg') && seen.includes(limb)) : [];
    const statements = [];
    if (accepted.length) statements.push('Following '+names(accepted)+'.');
    if (missing.length) statements.push('Waiting for '+names(missing)+'.');
    if (waitingForBend.length) statements.push('Show a clear bend in your '+names(waitingForBend)+'.');
    cameraMessage(statements.join(' '));
  }
  function stopDictation() {
    const speech=recognizer;
    if (!speech) return;
    recognizer=null;
    speech.onresult=speech.onerror=speech.onend=null;
    try {speech.abort();} catch { /* already ended */ }
  }
  let armedKey=false, retryOwner=null;
  if (!embedded) {
    startButton.addEventListener('blur',()=>{armedKey=false;});
    startButton.addEventListener('keyup',e=>{
      if (!armedKey) return;
      if (!e.isTrusted || e.defaultPrevented || e.key!==' ') {armedKey=false;return;}
      const release=armedKey=e;
      setTimeout(()=>{if(armedKey===release)armedKey=false;},0);
    });
    stopButton.addEventListener('blur',()=>{retryOwner=null;});
  }
  function stop(keep=false) {
    if (!embedded) {armedKey=false;retryOwner=null;}
    displayFrame.clear();
    media?.stop();media=null;clearTimeout(schedule);schedule=null;active=false;simSide=null;
    stopDictation();
    clearTake();
    resetKnees();
    video.hidden=true;stopButton.disabled=true;startButton.disabled=false;
    cameraFollow.hidden=true;cameraFollow.textContent='';
    if(!keep){clearHistory();text('[data-goal]','');}
    text('[data-status]','Capture stopped.');releaseCapturePose();
  }
  async function getBrowserPredictor() {
    browserPredictor ??= (await import('./browser-forecast.mjs')).predictBrowserTask;
    return browserPredictor;
  }
  function acceptPrediction(task,d) {
    if(d.task!==task || !/^[a-f0-9]{64}$/.test(d.checkpoint_sha256) || (modelHash && d.checkpoint_sha256!==modelHash)) throw Error('The selected checkpoint changed. Reopen this session.');
    modelHash=d.checkpoint_sha256;
    node.dataset.checkpoint=modelHash;
    return d.prediction[0];
  }
  async function forecast(task,X,signal) {
    let d;
    if (browserModel) {
      const predictBrowserTask = await getBrowserPredictor();
      signal.throwIfAborted();
      d = predictBrowserTask(task, X);
    } else {
      const r=await fetch('/api/forecast',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({task,X}),signal});
      if(!r.ok) throw Error('Local forecast service returned '+r.status+'.');
      d=await r.json();
    }
    signal.throwIfAborted();
    const prediction=acceptPrediction(task,d);
    text('[data-model]', (browserModel ? 'Browser checkpoint ' : 'Local checkpoint ') + modelHash);
    return prediction;
  }
  function forecastFromTracking(packet) {
    let human;
    if (usingHuman()) {
      human=humanModule.humanCameraForecast(rows,packet.point);
      node.dataset.humanCheckpoint=human.checkpoint;
      if (methodControl.value==='human') return {position:human.position,summary:human.fallback
        ? 'Holding the last visible point while the model collects enough body measurements.'
        : 'Human motion forecast from five earlier camera frames.'};
    }
    const previous=rows.slice(0,-1).findLast(row=>finitePair(row.xy[packet.point]));
    const velocity=packet.origin.map((value,axis)=>value+packet.lead*(value-previous.xy[packet.point][axis])/(packet.issue-previous.t));
    const base={persistence:packet.origin,velocity,...localMotion(rows,packet.point,packet.lead)};
    if (!usingFeedback()) {
      const {known_movement}=movementForecast(methodControl.value,base);
      return {position:known_movement,summary:'Forecast uses the movement name.'};
    }
    base.attention=endpoint(packet,acceptPrediction('landmark_motion',browserPredictor('landmark_motion',packet.X)));
    const {camera_blend,cameraEvidence}=cameraForecasts(adaptiveHistory,base);
    queueCameraForecast(adaptiveHistory,packet,base);
    if (human) {
      const mix=humanModule.blendHumanForecast(humanFeedback,packet,human,camera_blend);
      return {position:mix.position,summary:'Human motion with tracking feedback · '+mix.matured+' earlier forecasts scored.'};
    }
    return {position:camera_blend,summary:cameraEvidence.matured
      ? 'Forecast uses recent tracking feedback.' : 'Holding the last point while collecting tracking feedback.'};
  }
  async function changeForecastMethod() {
    if (!simSide) {
      clearHistory('Forecast method changed. Building a new window.',{keepImage:true});
      text('[data-model]','Waiting for tracked movement.');
    }
    const selected=methodControl.value;
    if ((!usingHuman() || humanModule) && (!usingFeedback() || browserPredictor)) return;
    if (!simSide) text('[data-model]','Loading the forecast model.');
    try {
      await Promise.all([usingFeedback()?getBrowserPredictor():null,
        usingHuman()&&!humanModule?import('./human-camera.mjs').then(m=>{
          humanModule=m;humanFeedback??=m.newHumanFeedback();
        }):null]);
      if (!simSide && methodControl.value===selected) text('[data-model]','Waiting for tracked movement.');
    } catch {
      if (methodControl.value!==selected) return;
      methodControl.value='model';
      if (!simSide) text('[data-model]','Could not load the forecast model. A named movement can still use tracked positions.');
    }
  }
  async function drain() {
    if(busy || !pending) return;
    busy=true;
    const job=pending;pending=null;
    try {
      const pred=job.direct?.position ?? endpoint(job.packet,await forecast('landmark_motion',job.packet.X,controller.signal));
      if(job.epoch!==epoch) return;
      if(job.direct) text('[data-model]',job.direct.summary);
      const p={...job.packet,pred,label:job.label};
      job.pred=pred;
      job.replyThrough=latest?.t??p.issue;
      const live=liveForecastWindow(job.liveClock,p.lead);
      const beforeTarget=job.replyThrough<p.issue+p.lead && (!live || live.remaining>0);
      liveTiming.hidden=!live;
      liveTiming.textContent=live ? describeLiveForecast(live,beforeTarget) : '';
      clearTimeout(markerTimer);
      shown=beforeTarget ? p : null;
      if (shown && live) {
        shown.deadline=live.deadline;
        markerTimer=setTimeout(()=>{
          if (shown!==p) return;
          shown=null;
          paint();
        },Math.ceil(live.remaining));
      }
      text('[data-forecast]',job.label+' · frame '+p.frameId+' → '+(p.issue+p.lead).toFixed(3)+' s · forecast ('+pred.map(x=>x.toFixed(1)).join(', ')+') px');
      showComparison(job);
      paint();
    } catch(e) {
      comparisons.delete(job);
      if(job.epoch===epoch && e.name!=='AbortError')text('[data-forecast]',e.message);
    }
    finally {busy=false;if(pending) drain();}
  }

  function showComparison(job) {
    if (!job.closed || !job.pred) return;
    comparisons.delete(job);
    const {packet, match, pred} = job;
    if (packet.issue < lastComparisonIssue) return;
    lastComparisonIssue = packet.issue;
    const prefix = job.label + ' · forecast from frame ' + packet.frameId;
    const frameName = job.tracked ? 'tracked frame' : 'simulated frame';
    if (!match) {
      text('[data-score]', prefix + ' · no ' + frameName + ' within 40 ms of ' +
        (packet.issue + packet.lead).toFixed(3) + ' s');
      return;
    }
    const error = Math.hypot(match.coordinates[0] - pred[0], match.coordinates[1] - pred[1]);
    const stayPutError = Math.hypot(match.coordinates[0] - packet.origin[0], match.coordinates[1] - packet.origin[1]);
    const timing = match.time <= job.replyThrough ? ' · reply arrived after frame processing' : '';
    text('[data-score]', prefix + ' · ' + frameName + ' at ' + match.time.toFixed(3) +
      ' s · error ' + error.toFixed(1) + ' px · stay-put error ' + stayPutError.toFixed(1) + ' px' + timing);
  }

  function finishComparisons() {
    for (const job of comparisons) {
      job.closed = true;
      showComparison(job);
    }
  }

  function add(frame,kind,chosen) {
    if (latest && (frame.w!==latest.w || frame.h!==latest.h || frame.t<=latest.t || frame.t-latest.t>.24+1e-10)) clearHistory('Frame gap. Building a new window.');
    const point=trackedPoint(chosen,frame.xy);
    const present=point!==null && finitePair(frame.xy[point.index]);
    if (activePoint!==null && (!present || activePoint!==point.index)) {
      clearHistory('Building a new window for the visible point.');
    }
    if (present && activePoint!==point.index) {
      text('[data-forecast]','Building a forecast for the '+point.label+'.');
    }
    activePoint=present ? point.index : null;
    if(spatialPanel.open)spatialView?.add(frame,activePoint);
    if(frame.bitmap){
      const picture=frame.displayBitmap??frame.bitmap;
      if(stageImage.width!==picture.width || stageImage.height!==picture.height){stageImage.width=picture.width;stageImage.height=picture.height;}
      frameCtx.drawImage(picture,0,0);
    }
    latest={xy:frame.xy,t:frame.t,id:frame.id,w:frame.w,h:frame.h,photo:!!frame.bitmap};
    if (frame.bitmap) {
      let label=point ? 'the '+point.label : 'the selected point';
      if (chosen==='auto' && !present) label='either wrist';
      const cue=present ? 'Brackets mark '+label+' in the image.' : source.value==='camera'
        ? 'Keep '+label+' and nearby joints in view.'
        : 'Choose another point or use images that show '+label+'.';
      if (pointCue.textContent!==cue) pointCue.textContent=cue;
      selectionKey.hidden=!present;
    }
    if (!present) text('[data-forecast]',(point?.label || 'Selected point')+' obscured. Forecast withheld.');
    rows.push(latest);rows=rows.slice(-5);
    text('[data-frame]',kind+' · frame '+frame.id+' · '+frame.t.toFixed(3)+' s · '+frame.xy.filter(finitePair).length+(frame.bitmap?' tracked points':' simulated points'));
    for (const job of comparisons) {
      observeTarget(job, frame);
      showComparison(job);
    }
    const adapting=Boolean(frame.bitmap) && usingFeedback();
    if (adapting) advanceCameraHistory(adaptiveHistory,frame,observeTarget);
    if (frame.bitmap && methodControl.value==='human_adaptive' && humanFeedback) humanModule.advanceHumanFeedback(humanFeedback,frame,observeTarget);
    const ready=(!adapting || browserPredictor) && (!frame.bitmap || !usingHuman() || humanModule);
    if (present && ready && frame.t>=lastIssue+.12-1e-9) {
      const packet=observation(rows,point.index);
      if(packet) {
        lastIssue=frame.t;
        let direct=null;
        try {
          if(frame.bitmap && methodControl.value!=='model') direct=forecastFromTracking(packet);
        } catch(error) {
          text('[data-forecast]',error.message);
          paint();
          return;
        }
        if (pending) comparisons.delete(pending);
        pending={epoch,packet,direct,label:point.label,tracked:Boolean(frame.bitmap),liveClock:frame.liveClock,closed:false};
        comparisons.add(pending);
        drain();
      }
    }
    paint();
  }
  function showSourceHint() {
    const kind=source.value;
    const follow=embedded ? trackingChoices[followControl.value] : null;
    const cameraHint=follow ? follow.frame+' Keep the point you want to forecast in view.'
      : 'Keep your selected point and enough of your body in view to track it.';
    text('[data-hint]',{camera:cameraHint,clip:'Play, pause or seek using the video controls. The frame clock comes from the clip.',stills:'The tracker reads each image at its stated capture time. At least five closely spaced stills are needed for a forecast.'}[kind]);
  }
  function changeSource() {
    stop();const kind=source.value;
    el('[data-clip-wrap]').hidden=kind!=='clip';el('[data-stills-wrap]').hidden=kind!=='stills';
    text('[data-start]',{camera:'Start camera',clip:'Play selected clip',stills:'Track keyframes'}[kind]);
    showSourceHint();
    text('[data-status]','Images stay on this device. Only numeric movement features reach the local checkpoint.');
  }
  function revealCameraControls(focus=startButton) {
    if (document.activeElement!==focus) return;
    // Allow a longer status to wrap without moving focus from the current control.
    for (const panel of [el('.joint-inputs'),node]) {
      if (!(panel.scrollHeight>panel.clientHeight) || !['auto','scroll'].includes(getComputedStyle(panel).overflowY)) continue;
      const top=panel.getBoundingClientRect().top+panel.clientTop;
      const above=startButton.getBoundingClientRect().top-top;
      const below=el('[data-status]').getBoundingClientRect().bottom-top-panel.clientHeight;
      if (above>=0 && below<=0) continue;
      // If both cannot fit, keep Start and its focus outline visible.
      panel.scrollTop+=Math.min(Math.floor(above-8),Math.max(0,Math.ceil(below+8)));
    }
  }
  function start(event) {
    if (source.value==='camera' && document.hidden) return;
    const keyboard=!embedded && source.value==='camera' && armedKey && !armedKey.defaultPrevented &&
      event?.isTrusted && event.detail===0 && document.activeElement===startButton &&
      document.hasFocus() && node.isConnected ? {} : null;
    stop();const kind=source.value;
    try {
      const clip=el('[data-clip]').files[0],stills=kind==='stills'?readKeyframes([...el('[data-stills]').files],el('[data-times]').value):null;
      if(kind==='clip' && !clip) throw Error('Choose a video first.');
      active=true;stopButton.disabled=false;compact(false);video.hidden=kind!=='clip';video.controls=kind==='clip';
      cameraFollow.hidden=!embedded;
      if (kind==='camera') {
        if (keyboard) {
          stopButton.focus({preventScroll:true});
          if (document.activeElement===stopButton) retryOwner=keyboard;
        }
        // Disabling Start can leave focus on the document while permission is pending.
        if (embedded && document.activeElement===startButton) title.focus({preventScroll:true});
        startButton.disabled=true;
        const message='Waiting for camera permission.';
        text('[data-status]',message);
        cameraMessage(message);
        if (embedded) revealCameraControls(title);
      }
      captureChoice=embedded ? poseChoice() : 'bothArms';
      const capture=keyboard ? options=>captureSource({...options,onError:m=>{
        const restore=retryOwner===keyboard && document.activeElement===stopButton;
        options.onError(m);
        if (restore && node.isConnected && !node.hidden && !document.hidden && document.hasFocus() &&
            (document.activeElement===stopButton || document.activeElement===document.body)) {
          startButton.focus({preventScroll:true});
        }
      }}) : captureSource;
      media=capture({kind,video,clip,stills,capturePresentation:displayFrame.capture,followKnees:embedded,jointPoints:true,getSpatialPoints:()=>spatialPanel.open,
        getLimb:embedded ? () => captureChoice : undefined,captureWrists:canSaveTake,waitForFinalFrame:true,
        getBodyRevision:()=>kind==='clip' && video.paused ? null : bodyRevision,
        getForecastRevision:()=>epoch,
        onFrame:f=>{
          // Forecast and avatar controls track their own source revisions.
          if (f.bodyRevision===bodyRevision && (kind!=='clip' || !video.paused)) {
            let pose=f.pose;
            if (embedded && (kind==='camera' || Object.hasOwn(sideLegs,captureChoice))) {
              lastKneeTime=f.t*1000;
              pose=calibratedPose(kneeState,captureChoice,pose,lastKneeTime);
            }
            const selected = embedded ? poseForFollow(pose, followControl.value) : pose;
            applyCapturePose(selected);
            if (f.handStatus) cameraMessage(handTrackingMessages[f.handStatus] + ' The point forecast can still use visible body positions.');
            else showCameraFollow(selected,f.pose,kind);
            updateTake(f, selected, stills?.[0].t);
          }
          if (f.forecastRevision===epoch) {
            add(f,{camera:'Live camera estimate',clip:'Recorded video estimate',stills:'Still-image estimate'}[kind],pointControl.value);
          }
        },
        onReset:reason=>{
          if (kind==='camera' && lastKneeTime!==null) calibratedPose(kneeState,captureChoice,null,lastKneeTime);
          else resetKnees();
          releaseCapturePose();
          clearTake();
          clearHistory(reason);
          cameraMessage('Waiting for a fresh source image.');
        },onStatus:m=>{
          text('[data-status]',m);
          if (kind==='camera' && media?.cameraAttached) {
            // Leave the controls open if the player has moved to another input.
            const focused=document.activeElement;
            if (focused===title || focused===startButton || focused===node || !node.contains(focused)) compact(true);
          }
          cameraMessage(kind==='camera' ? m : 'Waiting for the first source image.');
        },
        onError:m=>{
          stop();compact(false);text('[data-status]',m);
          if (document.activeElement===title) {
            startButton.focus({preventScroll:true});
            if (embedded && kind==='camera') revealCameraControls();
          }
        },
        onEnd:()=>{
          finishComparisons();
          releaseCapturePose();
          cameraMessage('Source ended. Manual body controls are available.');
          text('[data-status]',kind==='clip'?'Clip ended. Seek or replay to inspect another interval.':'All still images processed.');
          if(kind==='stills'){media?.stop();media=null;active=false;el('[data-stop]').disabled=true;}
        }});
    } catch(e){stop();text('[data-status]',e.message);}
  }
  function runGoal(intent) {
    stop();compact(true);active=true;simSide=intent.side;el('[data-stop]').disabled=false;
    const side=intent.side, wrist=WRIST[side], shoulder=side==='left'?11:12;
    const target=readRig?'5 cm · tolerance 0.5 cm':intent.targetClearancePx+' px · tolerance '+intent.tolerancePx+' px';
    text('[data-language]','Virtual '+intent.effector+' · target clearance '+target+'.');
    text('[data-status]','Virtual movement. Camera and microphone off.');text('[data-goal]','Moving the virtual arm…');
    let i=0, first=null, lastRig=null, extraDegrees=0;
    function tick(){
      if(!active||simSide!==side)return;
      const xy=virtualFrame(side,i/16,extraDegrees);
      const points=xy.map(p=>p&&({x:p[0]/640,y:p[1]/480,visibility:1}));
      const pose=poseForSelection(points,640,480,side+'Arm',()=>true);
      if(readRig) {
        onPose(pose);
        const drawn=readRig();
        if(drawn && drawn.id!==lastRig?.id && drawn.world[shoulder] && drawn.world[wrist]) {
          first??={x:drawn.world[shoulder][0],y:drawn.world[shoulder][1],t:drawn.t};
          // Fixed, isotropic projection of drawn simulator coordinates in metres.
          const projected=drawn.world.map(p=>p&&[320+(p[0]-first.x)*240,170-(p[1]-first.y)*240]);
          add({xy:projected,t:drawn.t-first.t,id:drawn.id,w:640,h:480},'Drawn 3D rig',side);
          lastRig=drawn;
        }
      } else {
        onPose(pose);
        add({xy,t:i*.06,id:i,w:640,h:480},'Virtual arm',side);
      }
      if(i>=19){
        const ready=lastRig && lastRig.t>first.t && drawnFresh(lastRig);
        const clearance=ready?lastRig.world[wrist][1]-lastRig.world[shoulder][1]:null;
        const shortfall=ready?Math.max(0,intent.targetClearanceM-clearance):null;
        if(readRig && i<36 && (!ready || shortfall>intent.toleranceM)) {
          if(ready)extraDegrees=Math.min(42,extraDegrees+3);
        } else {
          let result;
          if(readRig && ready){
            result={frame:lastRig.id,domain:'drawn 3D game rig',unit:'m',clearance,shortfall,passed:shortfall<=intent.toleranceM};
            text('[data-goal]',(result.passed?'Goal reached':'Goal missed')+' on the 3D rig. The '+side+' wrist finished '+(Math.abs(clearance)*100).toFixed(1)+' cm '+(clearance>=0?'above':'below')+' its shoulder. Shortfall '+(shortfall*100).toFixed(1)+' cm.');
          } else if(readRig){
            result={domain:'drawn 3D game rig',passed:null};
            text('[data-goal]','Goal unscored. A current wrist and shoulder could not be read from the drawn 3D rig.');
          } else {
            result={...checkGoal(intent,xy),domain:'two-link simulator',unit:'px'};
            text('[data-goal]',(result.passed?'Goal reached':'Goal missed')+' in the simulator. The '+side+' wrist cleared the shoulder by '+result.clearance.toFixed(1)+' px. Shortfall '+result.shortfall.toFixed(1)+' px.');
          }
          finishComparisons();
          node.dataset.result=JSON.stringify(result);active=false;el('[data-stop]').disabled=true;return;
        }
      }
      i++;schedule=setTimeout(tick,60);
    }
    function drawnFresh(snapshot){return performance.now()/1000-snapshot.t<.35;}
    tick();
  }
  const touch = browserModel ? null : bindTouch(node, forecast);
  async function askTouch(words) {
    node.hidden = false;
    compact(false);
    goalField.value = words;
    const supported = await touch?.run();
    text('[data-language]', supported ? 'Using the invented plate load and earlier nerve activity below.' :
      'Open the Touch study with this game to forecast fingertip spikes.');
  }
  function submit(event) {
    event.preventDefault();
    if (isTouchQuestion(goalField.value)) {askTouch(goalField.value); return;}
    const intent = parseGoal(goalField.value);
    if (intent) runGoal(intent);
    else text('[data-language]', 'Choose one side and a supported goal, for example “Lift my right wrist above my shoulder”.');
  }
  el('form').addEventListener('submit',submit);
  goalField.addEventListener('input',stopDictation);
  source.addEventListener('change',changeSource);
  pointControl.addEventListener('change',()=>clearHistory('Point changed. Building a new window.', {keepImage:true}));
  methodControl.addEventListener('change',changeForecastMethod);
  followControl.addEventListener('change',()=>{
    clearTake();
    showSourceHint();
    if (!media || simSide) return;
    bodyRevision++;
    const next=poseChoice();
    // Keep any active channels that are still selected. Newly selected limbs
    // wait for the next source image. A new geometry needs a fresh pose.
    const selected = next===captureChoice ? poseForFollow(lastBodyPose,followControl.value) : null;
    if (next!==captureChoice) resetKnees();
    captureChoice=next;
    applyCapturePose(selected);
    if (source.value==='clip' && video.paused) {
      cameraMessage((video.ended ? 'Source ended' : 'Video paused')+'. Manual body controls are available.');
    } else showCameraFollow(selected,null,source.value);
  });
  function releaseClipPose() {
    if (!media || source.value!=='clip') return;
    releaseCapturePose();
    cameraMessage((video.ended ? 'Source ended' : 'Video paused')+'. Manual body controls are available.');
  }
  video.addEventListener('pause',releaseClipPose);
  video.addEventListener('ended',releaseClipPose);
  video.addEventListener('timeupdate',advanceVideoTake);
  el('[data-clip]').addEventListener('change',()=>{
    if (source.value==='clip' && (media || latest)) changeSource();
  });
  const stillFiles=el('[data-stills]'), stillTimes=el('[data-times]');
  let hadStillFiles=false;
  function invalidateStillRun() {
    if (source.value==='stills' && !simSide && (media || latest)) changeSource();
  }
  stillFiles.addEventListener('change',()=>{
    // Explicit times belong to positions in the previous file list.
    if (hadStillFiles) stillTimes.value='';
    hadStillFiles=stillFiles.files.length>0;
    invalidateStillRun();
    text('[data-names]',[...stillFiles.files].map(f=>f.name).join(' · '));
  });
  stillTimes.addEventListener('input',invalidateStillRun);
  startButton.onclick=start;
  stopButton.onclick=()=>{
    const restart=simSide ? goalField : startButton;
    const compactCamera=embedded && !simSide && source.value==='camera' && node.classList.contains('joint-compact');
    stop();
    compact(false);
    restart.focus({preventScroll:true});
    if (compactCamera) revealCameraControls();
  };
  const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
  const localSpeech=!!Speech && 'processLocally' in Speech.prototype;
  el('[data-voice]').disabled=!localSpeech;
  if(!localSpeech) el('[data-voice]').title='On-device speech unavailable. Type your goal.';
  el('[data-voice]').onclick=()=>{
    if(recognizer || !localSpeech) return;
    try{
      const r=new Speech();r.processLocally=true;if(!r.processLocally)throw Error('On-device speech unavailable.');
      recognizer=r;r.lang='en-US';r.continuous=false;r.interimResults=false;
      r.onresult=e=>{if(recognizer===r && e.results[0]?.[0]?.transcript){goalField.value=e.results[0][0].transcript;text('[data-language]','Check the transcript, then choose Run virtual goal.');goalField.focus();}};
      r.onend=()=>{if(recognizer===r)recognizer=null;};
      r.onerror=()=>{if(recognizer===r)text('[data-language]','Local speech unavailable. Type your goal.');};
      r.start();
    }catch(e){recognizer=null;text('[data-language]',e.message);}
  };
  const brain=el('[data-brain]');
  brain.onclick=async()=>{
    brain.disabled=true;const g=epoch;
    try{const p=await forecast('rat_next_unit',virtualUnits(),controller.signal);
      if(g!==epoch)return;
      if(p.length!==3 || !p.every(x=>Number.isFinite(x)&&x>=0&&x<=1) || Math.abs(p.reduce((a,b)=>a+b)-1)>1e-4)throw Error('Invalid unit probabilities.');
      text('[data-brain-output]',p.map((x,i)=>'Unit '+(i+1)+' '+(x*100).toFixed(1)+'%').join(' · ')+' (invented inputs).');
    }catch(e){if(e.name!=='AbortError')text('[data-brain-output]',e.message);}finally{brain.disabled=false;}
  };
  function hideTakeMessage() {
    takeStatus.hidden = true;
    takeCommand.hidden = true;
  }
  const close=()=>{touch?.clear();stop();hideTakeMessage();if(embedded){node.hidden=true;onClose();}};
  el('[data-close]').onclick=close;
  function leave(){
    stop();
    hideTakeMessage();
    if (!node.hidden) compact(false);
  }
  function unfocus() {
    if (!embedded) {armedKey=false;retryOwner=null;}
    if (media?.cameraAttached) {
      stop();
      compact(false);
    } else stopDictation();
  }
  function visibility(){if(document.hidden)leave();}
  function closeFocusedMirror(e) {
    // The game shell also handles Escape in capture. Close the focused mirror
    // first, while leaving the browser's native pointer-lock escape available.
    if (e.code !== 'Escape' || node.hidden || document.pointerLockElement || e.defaultPrevented ||
        e.repeat || e.isComposing || e.ctrlKey || e.metaKey || e.altKey || !e.target?.nodeType ||
        !node.contains(e.target) || e.target.closest?.('dialog[open]')) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    close();
  }
  function keys(e){
    if (source.value==='camera' && (e.target===startButton || e.target===stopButton)) {
      // Holding Enter must not activate the button that just received focus.
      if (e.repeat && e.key==='Enter') { e.preventDefault();return; }
      if (!embedded && !e.repeat) armedKey=e.target===startButton && e.isTrusted && !e.defaultPrevented &&
        !e.isComposing && !e.ctrlKey && !e.altKey && !e.metaKey && (e.key==='Enter' || e.key===' ');
    }
    if(node.hidden||e.repeat||e.ctrlKey||e.metaKey||e.altKey || e.isComposing || e.target?.closest?.('input,select,textarea,button,dialog[open]'))return;
    if(e.code==='Escape' && embedded){e.preventDefault();close();}
    if(!embedded && e.code==='KeyF'){e.preventDefault();goalField.focus();goalField.select();}
    if(!embedded && e.code==='KeyC'){e.preventDefault();el('[data-start]').focus();}
  }
  document.addEventListener('visibilitychange',visibility);window.addEventListener('pagehide',leave);window.addEventListener('keydown',keys);
  window.addEventListener('blur',unfocus);
  if (embedded) window.addEventListener('keydown',closeFocusedMirror,true);
  const viewResize=window.ResizeObserver ? new window.ResizeObserver(()=>{if (!node.hidden) paint();}) : null;
  viewResize?.observe(canvas);
  const params=new URLSearchParams(location.search);
  if(params.get('goal')==='above_shoulder' && ['left_hand','right_hand'].includes(params.get('effector')))goalField.value='Raise my '+params.get('effector').split('_')[0]+' hand above my shoulder';
  changeSource();if(embedded)node.hidden=true;
  return {askTouch: browserModel ? null : askTouch,open({spatial=false}={}){node.hidden=false;compact(false);if(spatial)spatialPanel.open=true;el('[data-start]').focus();},run(intent,words){node.hidden=false;goalField.value=words||('Raise my '+intent.side+' hand above my shoulder');runGoal(intent);},stop,close,get active(){return active;},get visible(){return !node.hidden;},
    dispose(){viewResize?.disconnect();spatialView?.dispose?.();touch?.clear();stop();document.removeEventListener('visibilitychange',visibility);window.removeEventListener('pagehide',leave);window.removeEventListener('blur',unfocus);window.removeEventListener('keydown',keys);window.removeEventListener('keydown',closeFocusedMirror,true);node.remove();}};
}
