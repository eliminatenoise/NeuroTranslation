import {validate as validGraspLoad} from './grasp-load/recording.mjs';
import {validSelection} from './untimed-hand/recording.mjs';
/** Keep the game paused while the player examines an archived recording. */
export function bindGraspPanel(dialog, close, replay) {
  const doc=dialog.ownerDocument, win=doc.defaultView, section=doc.createElement('section');
  section.hidden=true;
  section.setAttribute('data-grasp-study','');
  const heading=doc.createElement('h2');
  heading.id='ns-grasp-title';heading.textContent='Grasp forecasts';
  const back=doc.createElement('button');
  back.type='button';back.textContent='Return to game';back.addEventListener('click',close);
  const top=doc.createElement('div');top.append(heading,back);
  section.append(top);dialog.append(section);
  const style=doc.createElement('style');
  style.textContent='dialog.ns-grasp-open{box-sizing:border-box;width:min(96vw,1140px);max-width:96vw;max-height:93vh;padding:12px;overflow:auto} [data-grasp-study]>div{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px}[data-grasp-study] h2{margin:0;font:600 1rem system-ui,sans-serif}[data-grasp-study] iframe{display:block;width:100%;height:73vh;border:0;border-radius:6px}';
  doc.head.append(style);
  let iframe=null,motorCueView=null,gloveView=null,continuousView=null,graspLoadView=null;
  const gloveMethods=new Set(['combined','no_muscle','personal','still','motion','earlier_trial','words','overlap','family','mismatch']);
  function rememberGlove(id,horizon,method){
    if(typeof id==='string'&&/^trial-0[1-8]$/.test(id)&&[0,1,2].includes(horizon)&&gloveMethods.has(method)){
      gloveView={id,horizon,method};return true;
    }
    return false;
  }
  function reset() {
    section.hidden=true;dialog.classList.remove('ns-grasp-open');iframe?.remove();iframe=null;
  }
  const studies={
    pressurePad:{label:'Pressure under a bare hand',title:'Recorded bare-hand movement and measured pad pressure',page:'./pressure-pad/index.html'},
    cameraContact:{label:'Camera movement and touch',title:'Camera movement, recorded touch and held-out forecasts',page:'./camera-contact/index.html'},
    graspLoad:{label:'Finger movement and grip force',title:'Measured finger movement and grip force',page:'./grasp-load/index.html'},
    continuousHand:{label:'Finger movement and pressing force',title:'Finger movement and pressing force',page:'./untimed-hand/index.html'},
    glove:{label:'Hand instructions and finger bends',title:'Glove measurements and hand forecasts',page:'./glove/index.html'},
    cues:{label:'Scalp signals and movement cues',title:'Scalp signals and movement cues',page:'./cues/index.html'},
    paths:{label:'Wrist and ankle paths',title:'Measured movement and three-step forecasts',page:'./paths/index.html'},
    fingers:{label:'Finger movement',title:'Finger bends and forearm recordings',page:'./fingers/index.html'},
    fingerRanges:{label:'Finger forecast ranges',title:'Check a forecast against a later finger angle',page:'./fingers/range.html'},
    partialFingers:{label:'Partly visible hands',title:'Finger forecasts with part of the hand out of view',page:'./fingers/partial.html'},
    grips:{label:'Recorded hand grips',title:'Recorded scalp and muscle signals during three grips',page:'./grips/index.html'},
    grasp:{label:'Grasp forecasts',title:'Recorded grasp signals and forecasts',page:'./grasp/index.html'},
    birdsong:{label:'Birdsong forecasts',title:'Recorded birdsong and forecasts',page:'./birdsong/index.html'},
    bends:{label:'Elbow and knee movement',title:'Recorded elbow and knee movement',page:'./movement/bends/index.html'},
    phone:{label:'Knee movement',title:'Phone and optical motion',page:'./movement/phone/index.html'},
    movement:{label:'Movement forecasts',title:'Movement forecasts across recordings',page:'./movement/index.html'}
  };
  function open(study='grasp', caseId=null) {
    const model=studies[study];
    if(!model)return;
    reset();
    heading.textContent=model.label;
    iframe=doc.createElement('iframe');
    iframe.title=model.title;
    iframe.allow="camera 'none'; microphone 'none'; geolocation 'none'";
    iframe.referrerPolicy='no-referrer';
    const target=new URL(model.page,import.meta.url);
    if(study==='graspLoad'){
      if(graspLoadView && (!caseId || caseId===graspLoadView.id))
        for(const [key,value] of Object.entries(graspLoadView))target.searchParams.set(key,String(value));
      if(caseId && /^case-[1-6]$/.test(caseId))target.searchParams.set('id',caseId);
    }
    if(study==='continuousHand'&&continuousView){
      for(const key of ['id','mode','method','bin','horizon'])target.searchParams.set(key,String(continuousView[key]));
    }
    if(study==='glove'&&gloveView){
      target.searchParams.set('case',gloveView.id);target.searchParams.set('lead',String(gloveView.horizon));target.searchParams.set('method',gloveView.method);
    }
    if(study==='cues'&&motorCueView){target.searchParams.set('case',motorCueView.id);target.searchParams.set('lead',String(motorCueView.lead));}
    iframe.src=target.href;
    section.append(iframe);section.hidden=false;dialog.classList.add('ns-grasp-open');
    dialog.setAttribute('aria-labelledby',heading.id);dialog.removeAttribute('aria-describedby');
    back.focus({preventScroll:true});
  }
  function message(event) {
    if(!iframe || event.source!==iframe.contentWindow || event.origin!==win.location.origin)return;
    if(event.data==='ns-close-grasp-study'){close();return;}
    if(!replay)return;
    let page;
    try {page=new URL(event.source.location.href);} catch {return;}
    const samePage=path=>{
      const target=new URL(path,import.meta.url);
      return page.origin===target.origin && [target.pathname,new URL('.',target).pathname].includes(page.pathname);
    };
    const send=data=>event.source.postMessage(data,win.location.origin);
    if(samePage(studies.fingers.page)){
      if(event.data==='ns-finger-player-ready')send('ns-finger-game');
      if(event.data?.type==='ns-finger-replay'){
        const {person,side,method,mode}=event.data;
        replay({kind:'recorded-fingers',person,side,method,mode},message=>send({type:'ns-finger-error',message}));
      }
    } else if(samePage(studies.graspLoad.page)){
      if(event.data==='ns-grasp-load-ready')send('ns-grasp-load-game');
      const selection=event.data?.selection;
      if(validGraspLoad(selection) && ['ns-grasp-load-selection','ns-grasp-load-play'].includes(event.data.type)){
        const {id,bin,context,lead,method,mode}=selection;
        graspLoadView={id,bin,context,lead,method,mode};
        const play=event.data.play;
        if(event.data.type==='ns-grasp-load-play' && ['forecast','measured','practice'].includes(play)){
          replay({...graspLoadView,kind:play==='practice'?'grasp-load-practice':'grasp-load-replay',play},
            message=>send({type:'ns-grasp-load-error',message}));
        }
      }
    } else if(samePage(studies.continuousHand.page)){
      if(event.data==='ns-continuous-ready')send('ns-continuous-game');
      const selected=event.data?.selection;
      if(validSelection(selected)){
        if(event.data.type==='ns-continuous-selection'||event.data.type==='ns-continuous-play')continuousView=selected;
        if(event.data.type==='ns-continuous-play'&&['forecast','measurement'].includes(event.data.play)){
          replay({...selected,kind:'continuous-hand',play:event.data.play},message=>send({type:'ns-continuous-error',message}));
        }
      }
    } else if(samePage(studies.glove.page)){
      if(event.data==='ns-glove-ready')send('ns-glove-game');
      if(event.data?.type==='ns-glove-selection'){
        rememberGlove(event.data.id,event.data.horizon,event.data.method);
      }
      if(event.data?.type==='ns-glove-trajectory'){
        const {id,horizon,method}=event.data;
        if(rememberGlove(id,horizon,event.data.forecastMethod) && (gloveMethods.has(method)||['recording','camera'].includes(method)))
          replay({kind:method==='camera'?'glove-practice':'glove-trajectory',id,horizon,method},message=>send({type:'ns-glove-error',message}));
      }
    } else if(samePage(studies.cues.page)){
      if(event.data==='ns-motor-cue-ready')send('ns-motor-cue-game');
      if(event.data?.type==='ns-estimated-motor-cue'){
        const {id,lead,probability}=event.data;
        if(typeof id==='string'&&/^excerpt-\d{2}$/.test(id)&&[1,2,3].includes(lead)){
          motorCueView={id,lead};
          replay({kind:'estimated-movement-cue',id,lead,probability},message=>send({type:'ns-motor-cue-error',message}));
        }
      }
      if(event.data?.type==='ns-practice-motor-cue')replay({kind:'cue-practice',id:event.data.id},message=>send({type:'ns-motor-cue-error',message}));
      if(event.data?.type==='ns-rehearse-motor-cue')
        replay({kind:'movement-cue',id:event.data.id},message=>send({type:'ns-motor-cue-error',message}));
    } else if(samePage(studies.bends.page)){
      if(event.data==='ns-bend-player-ready')send('ns-bend-game');
      if(event.data?.type==='ns-bend-replay')replay(event.data,message=>send({type:'ns-bend-error',message}));
    } else if(samePage(studies.grips.page)){
      if(event.data==='ns-grip-player-ready')send('ns-grip-game');
      if(event.data?.type==='ns-grip-replay' && event.data.kind==='recorded-grip')
        replay({kind:'recorded-grip',code:event.data.code,side:event.data.side,channel:event.data.channel},message=>send({type:'ns-grip-error',message}));
    }
  }
  win.addEventListener('message',message);
  return {open,reset,dispose(){reset();win.removeEventListener('message',message);style.remove();section.remove();}};
}
