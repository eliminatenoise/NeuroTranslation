(function () {
  'use strict';
  const byId = id => document.getElementById(id);
  const panel = byId('failure'), examples = globalThis.HandleDynamicsExamples, runtime = globalThis.HandleDynamics;
  const decimals = (v,n=3) => (Math.abs(v)<.5*10**(-n)?0:v).toFixed(n);
  const signed = (v,n=2) => (Math.abs(v)<.5*10**(-n)?'':v>0?'+':'−')+decimals(Math.abs(v),n);
  const pair = (v,n=3) => '('+decimals(v[0],n)+', '+decimals(v[1],n)+')';
  const distance = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]);
  if(globalThis.HandleDynamicsOffline)document.querySelector('.download').hidden=true;
  try {
    if(!runtime||!Array.isArray(examples)||examples.length!==4)throw Error('The model or fitting excerpts did not load. Extract the entire ZIP and keep its files together.');
    const scene=new HandleScene(byId('scene'),byId('world-scale'));
    const inputs=byId('features'), force=byId('force'), mass=byId('mass'), damping=byId('damping'), drive=byId('drive'), step=byId('step'), chooser=byId('example');
    const family=byId('family'), motion=byId('motion-edit');
    const motionOnly=()=>inputs.value==='motion';
    const forceDelta=()=>motionOnly()?0:Number(force.value);
    const cache=new Map();let baseline,prediction,sim,recorded,changed,timer=0;
    const current=()=>examples[Number(chooser.value)];
    examples.forEach((example,index)=>{
      if(!index)chooser.replaceChildren();
      const option=document.createElement('option');option.value=String(index);
      option.textContent='Trial '+example.trialId+' · '+example.condition.replace(/ trial$/,'');chooser.append(option);
    });
    chooser.disabled=false;step.disabled=false;
    function predict(dx, df){
      const k=[chooser.value,family.value,inputs.value,dx,df].join('/');
      if(!cache.has(k))cache.set(k,runtime.predict(current(),{inputs:inputs.value,lastMotionXDeltaMm:dx,lastForceXDeltaN:df,family:family.value}));
      return cache.get(k);
    }
    function table(headers,rows,caption) {
      const wrap=document.createElement('div');wrap.className='table-scroll';wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label',caption);
      const t=document.createElement('table'),head=t.createTHead(),r=head.insertRow();
      for(const h of headers){const th=document.createElement('th');th.scope='col';th.textContent=h;r.append(th);}
      const body=t.createTBody();for(const values of rows){const row=body.insertRow();for(const value of values)row.insertCell().textContent=String(value);}
      wrap.append(t);return wrap;
    }
    function detail(title,body,text){const h=document.createElement('h3');h.textContent=title;body.append(h);if(text){const p=document.createElement('p');p.textContent=text;body.append(p);}}
    function drawDetails(){
      const root=byId('details'),ex=current(),dx=Number(motion.value),df=forceDelta(),scale=Number(damping.value);root.replaceChildren();
      detail('The ten observations',root,'Clock times are seconds from the start of the recording. Recorded X and Y are offsets from the issue position. The input columns show the values supplied to the selected model.');
      const headers=['Clock (s)','Offset (ms)','Recorded X (mm)','Recorded Y (mm)','Input X (mm)'];
      if(!motionOnly()) headers.push('Measured Fx (N)','Measured Fy (N)','Measured Fz (N)','Input Fx (N)');
      if(inputs.value==='spikes') headers.push('Mean log count','SD of log counts','Fraction active');
      const rows=ex.inputRows.map((r,i)=>{
        const row=[decimals(ex.issueTimeS+ex.historyOffsetsMs[i]/1000,3),ex.historyOffsetsMs[i],decimals(r[0]),decimals(r[1]),decimals(r[0]+(i===9?dx:0))];
        if(!motionOnly()) row.push(decimals(r[2]),decimals(r[3]),decimals(r[4]),decimals(r[2]+(i===9?df:0)));
        if(inputs.value==='spikes') row.push(...r.slice(5).map(v=>decimals(v)));
        return row;
      });
      root.append(table(headers,rows,'Ten observations before the forecast'));
      detail('The simulated commands',root,'The two fitted runs have separate command sequences and damping. The viewer advances each handle separately, then averages the positions. The commands below stay fixed when you change mass, damping or the drive switch. '+(drive.checked?'These commands are applied.':'Applied force is now zero on both axes.')+'');
      root.append(table(['Time (ms)','Run 1 Fx (N)','Run 1 Fy (N)','Run 2 Fx (N)','Run 2 Fy (N)'],ex.futureOffsetsMs.map((ms,i)=>[ms,...prediction.seeds.flatMap(s=>s.commandsN[i].map(v=>decimals(v)))]),'Predicted virtual force commands at five steps'));
      const ds=prediction.seeds.map((s,i)=>['Run '+(i+1)+' · '+s.seed,...s.dampingNsPerM.map(v=>decimals(v,4)),...s.dampingNsPerM.map(v=>decimals(v*scale,4))]);
      root.append(table(['Training seed','Fitted X (N·s/m)','Fitted Y (N·s/m)','Current X (N·s/m)','Current Y (N·s/m)'],ds,'Per-axis damping for the two fitted models'));
      detail('Comparison forecasts',root,(motionOnly()?'The linear path uses the model’s ten X/Y position inputs, including any edit to the final X position. ':'The linear path uses the model’s position and force inputs, including any edits to the final X position or X force. ')+(family.value==='ridge-start'?'Both fitted models start from that linear path. ':'The initial fits start from recent velocity. The linear path is shown for comparison. ')+'The direct model changes positions. The mechanics model predicts commands and advances the virtual handle.');
      root.append(table(['Time (ms)','Linear X (mm)','Linear Y (mm)','Direct X (mm)','Direct Y (mm)'],ex.futureOffsetsMs.map((ms,i)=>[ms,...prediction.ridgePathMm[i].map(v=>decimals(v)),...prediction.directPathMm[i].map(v=>decimals(v))]),'Two comparison paths'));
    }
    function renderStep(){
      const ex=current(),n=Number(step.value),ms=n?ex.futureOffsetsMs[n-1]:0;
      scene.update({history:ex.inputRows.map(r=>r.slice(0,2)),recorded,sim,baseline:[[0,0],...baseline.pathMm],changed},n);
      step.setAttribute('aria-valuetext',n===0?'Issue time':ms+' milliseconds after issue');
      byId('time-label').textContent=n===0?'Issue · 0 ms':'+'+ms+' ms · step '+n+' of 5';
      byId('clock').textContent='Recording clock '+decimals(ex.issueTimeS+ms/1000,3)+' s · issue '+decimals(ex.issueTimeS,3)+' s · playback slowed for inspection.';
      byId('error-title').textContent='Separation at '+ms+' ms';
      byId('distance').textContent=decimals(distance(sim[n],recorded[n]),3)+' mm';
      const tableBody=byId('positions');tableBody.replaceChildren();
      for(let i=0;i<6;i++){
        const m=recorded[i],s=sim[i],row=tableBody.insertRow();
        if(i===n){row.className='is-active';row.setAttribute('aria-current','step');}
        for(const value of [i?('+'+ex.futureOffsetsMs[i-1]+' ms'):'Issue',decimals(m[0]),decimals(m[1]),decimals(s[0]),decimals(s[1]),decimals(distance(m,s))])row.insertCell().textContent=value;
      }
    }
    function update(){
      const ex=current(),delta=forceDelta(),dx=Number(motion.value),kg=Number(mass.value),scale=Number(damping.value);
      baseline=predict(0,0);prediction=predict(dx,delta);
      sim=[[0,0],...runtime.rollout(prediction,{massKg:kg,dampingScale:scale,driveEnabled:drive.checked})];
      recorded=[[0,0],...ex.measuredPathMm];changed=delta!==0||dx!==0||kg!==1||scale!==1||!drive.checked;
      byId('baseline-key').hidden=!changed;
      force.disabled=motionOnly();
      byId('force-out').textContent=motionOnly()?'Unused':signed(delta,1)+' N';
      byId('motion-out').textContent=signed(dx,1)+' mm';byId('mass-out').textContent=decimals(kg,2)+' kg';byId('damping-out').textContent=decimals(scale,2)+' × fitted';
      const f=ex.inputRows[9][2];byId('force-note').textContent=motionOnly()?'Motion only uses no measured force. Switch to a force input to resume the force adjustment.':'At −20 ms the sensor read '+signed(f,3)+' N on X. The model receives '+signed(f+delta,3)+' N.';
      byId('motion-note').textContent='At −20 ms recorded X was '+signed(ex.inputRows[9][0],3)+' mm. The model receives '+signed(ex.inputRows[9][0]+dx,3)+' mm.';
      byId('history-note').textContent=motionOnly()?'Ten recorded X/Y positions relative to the handle at issue.':inputs.value==='force'?'Ten recorded X/Y positions and three load-cell force components per sample.':'Ten recorded X/Y positions, three force components and three summaries of Area 2 spike counts per sample.';
      byId('model-status').textContent=changed?'What-if simulation':'Original fitted model';
      byId('trial-info').textContent='Han · 7 December 2017 · row '+ex.issueRow;
      byId('origin').textContent='Issue XY '+pair(ex.issuePositionMm)+' mm';
      drawDetails();renderStep();
    }
    function stop(){clearInterval(timer);timer=0;byId('play').textContent='Replay';byId('play').setAttribute('aria-pressed','false');}
    function reset(){stop();inputs.value='force';family.value='ridge-start';motion.value=0;force.value=0;mass.value=1;damping.value=1;drive.checked=true;step.value=5;scene.home();setMode('orbit');update();}
    function setMode(mode){scene.mode=mode;['orbit','pan'].forEach(m=>byId(m).setAttribute('aria-pressed',String(m===mode)));}
    for(const id of ['orbit','pan'])byId(id).addEventListener('click',()=>setMode(id));
    byId('home').addEventListener('click',()=>scene.home());byId('zoom-in').addEventListener('click',()=>scene.zoomBy(1.25));byId('zoom-out').addEventListener('click',()=>scene.zoomBy(.8));
    byId('reset').addEventListener('click',reset);
    chooser.addEventListener('change',reset);
    for(const el of [inputs,family,drive])el.addEventListener('change',()=>{stop();update();});
    for(const el of [force,motion,mass,damping])el.addEventListener('input',()=>{stop();update();});
    step.addEventListener('input',()=>{stop();renderStep();});
    byId('scene').addEventListener('handle-step',e=>{stop();step.value=e.detail;renderStep();});
    byId('play').addEventListener('click',()=>{
      if(timer){stop();return;}
      step.value=0;renderStep();byId('play').textContent='Pause';byId('play').setAttribute('aria-pressed','true');
      timer=setInterval(()=>{step.value=Number(step.value)+1;renderStep();if(Number(step.value)===5)stop();},580);
    });
    window.addEventListener('pagehide',stop);
    document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
    reset();
  } catch(error) {panel.hidden=false;panel.textContent=error.message||'The model could not start.';}
})();
