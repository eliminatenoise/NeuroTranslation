import {cameraDisplaySnapshot,prepareObservation} from '../observation-display.mjs';
import {targetControls} from './target.mjs';
import {fromCanvas,followPoint,profiles} from './point-track.mjs';

/** An optional image measurement. It shares an already authorized video element. */
export function createPointView(doc,video) {
  const win=doc.defaultView,box=doc.createElement('details'),summary=doc.createElement('summary');
  box.dataset.pointTracker='';box.style.cssText='min-width:0;margin:.6rem 0';
  summary.textContent='Follow an image point';box.append(summary);
  const help=doc.createElement('p');help.textContent='Start the camera or play a video. Select a visible spot with a clear edge. You can also move the cross with the arrow keys and press Enter.';
  const canvas=doc.createElement('canvas');canvas.width=320;canvas.height=180;canvas.tabIndex=0;
  canvas.setAttribute('aria-label','Select a spot in the video to track its movement');
  canvas.style.cssText='display:block;width:100%;height:auto;max-width:520px;background:#111e25;touch-action:manipulation;cursor:crosshair';
  const output=doc.createElement('output');output.style.display='block';output.setAttribute('aria-live','off');
  const status=doc.createElement('p');status.setAttribute('role','status');
  const replayButton=doc.createElement('button'),clearButton=doc.createElement('button');
  replayButton.type=clearButton.type='button';replayButton.textContent='Replay point trace';clearButton.textContent='Clear trace';
  const target=targetControls(doc,()=>draw());
  box.append(help,canvas,output,status,replayButton,clearButton,target.element);
  const work=doc.createElement('canvas'),paint=work.getContext('2d',{willReadFrequently:true}),screen=canvas.getContext('2d');
  work.width=320;work.height=180;
  const displayFrame=cameraDisplaySnapshot(canvas);
  let picture=null;
  let kind=null,running=false,callback=null,raf=null,playback=null,previous=null,latestTime=null,previousTime=null;
  let selected=null,seed=null,trace=[],cursor=[.5,.5],aiming=false,mirror=false,traceMirror=false,lastStatus='';
  function message(s){if(s!==lastStatus){status.textContent=s;lastStatus=s;}}
  function readyControls(){replayButton.disabled=running||trace.length<2;clearButton.disabled=!trace.length;}
  function cancel(){
    if(callback!==null)video.cancelVideoFrameCallback?.(callback);
    if(raf!==null)win.cancelAnimationFrame(raf);
    callback=raf=null;
  }
  function stopReplay(){if(playback!==null)win.cancelAnimationFrame(playback);playback=null;}
  let replayThrough=-1;
  function blank(){if(screen && prepareObservation(canvas,screen,work.width,work.height)){screen.fillStyle='#111e25';screen.fillRect(0,0,work.width,work.height);}}
  function crosshair(x,y,color){
    const w=work.width,h=work.height;screen.strokeStyle=color;screen.lineWidth=Math.max(1.4,w/210);
    screen.beginPath();screen.arc(x*w,y*h,4,0,2*Math.PI);screen.moveTo(x*w-7,y*h);screen.lineTo(x*w+7,y*h);
    screen.moveTo(x*w,y*h-7);screen.lineTo(x*w,y*h+7);screen.stroke();
  }
  function path(entries,mirrored){
    screen.strokeStyle='#79edf0';screen.lineWidth=Math.max(1.7,work.width/180);screen.beginPath();
    entries.forEach((p,i)=>{const x=(mirrored?1-p.x:p.x)*work.width,y=p.y*work.height;if(i)screen.lineTo(x,y);else screen.moveTo(x,y);});screen.stroke();
  }
  function draw(){
    if(!screen||!previous||!prepareObservation(canvas,screen,work.width,work.height))return;
    screen.save();if(mirror){screen.translate(work.width,0);screen.scale(-1,1);}
    screen.drawImage(picture??work,0,0,work.width,work.height);screen.restore();target.draw(screen,work);
    if(selected&&trace.length){
      path(trace.slice(-40),mirror);const p=trace.at(-1);crosshair(mirror?1-p.x:p.x,p.y,'#ffce6a');
      if(aiming)crosshair(cursor[0],cursor[1],'#fff');
    }else crosshair(cursor[0],cursor[1],'#ffce6a');
  }
  function offset(p,s){
    const dx=100*(p.x-s.x)*(traceMirror?-1:1),dy=100*(p.y-s.y);
    const show=x=>(x>=0?'+':'')+x.toFixed(1)+'%';
    output.textContent='From the starting point, horizontal '+show(dx)+' of image width, vertical '+show(dy)+' of image height. Positive vertical is down.';
  }
  function reset(reason='Choose a point again on a fresh frame.'){
    displayFrame.clear();picture=null;target.interrupt();const hadPoint=!!selected;previous=null;previousTime=null;latestTime=null;selected=null;seed=null;
    if(hadPoint){output.textContent='';message(reason);}
    if(paint)paint.clearRect(0,0,work.width,work.height);
    blank();readyControls();
  }
  function schedule(){
    if(!box.open||!running||doc.hidden||callback!==null||raf!==null||!paint||!screen)return;
    if(typeof video.requestVideoFrameCallback==='function'){
      callback=video.requestVideoFrameCallback((_now,meta)=>{callback=null;frame(meta.mediaTime*1000);});
    }else{
      raf=win.requestAnimationFrame(()=>{raf=null;frame(video.currentTime*1000);});
    }
  }
  function frame(t){
    if(!box.open||!running||doc.hidden)return;
    if(!Number.isFinite(t)||video.readyState<2||video.seeking||video.paused){schedule();return;}
    if(latestTime!==null&&t>=latestTime&&t-latestTime<56){schedule();return;}
    const ratio=Math.min(1,320/Math.max(video.videoWidth,video.videoHeight));
    const w=Math.round(video.videoWidth*ratio),h=Math.round(video.videoHeight*ratio);
    if(!w||!h){schedule();return;}
    if(w!==work.width||h!==work.height||latestTime!==null&&(t<=latestTime||t-latestTime>160)){
      reset('The video changed or paused. Select the point again.');
    }
    if(work.width!==w||work.height!==h){work.width=w;work.height=h;}
    latestTime=t;
    try{
      paint.drawImage(video,0,0,w,h);
      picture=displayFrame.capture(video,video.videoWidth,video.videoHeight,w,h);
      const current=fromCanvas(paint.getImageData(0,0,w,h).data,w,h);
      if(selected&&previous){
        const next=followPoint(previous,current,selected,profiles.wide);
        if(!next){target.interrupt();selected=null;seed=null;output.textContent='';message('Tracking lost. Select the spot again when it is visible.');}
        else{
          selected=next;const point={x:(next.x+.5)/w,y:(next.y+.5)/h,time:t};
          trace.push(point);target.observe(mirror?1-point.x:point.x,point.y,t);offset(point,seed);message('Following the selected image point.');
        }
      }else if(!trace.length)message('Select a point on the video or place it with the keyboard.');
      previous=current;previousTime=t;draw();readyControls();
    }catch{reset('This frame could not be read. Choose a local video or camera.');}
    schedule();
  }
  function pick(){
    if(!running||!previous||video.paused||video.seeking||doc.hidden){message('Start the camera or play the video before selecting a point.');return;}
    const x=mirror?1-cursor[0]:cursor[0],y=cursor[1],w=work.width,h=work.height;
    if(x*w<6||x*w>=w-6||y*h<6||y*h>=h-6){message('Choose a spot farther inside the image.');return;}
    stopReplay();aiming=false;traceMirror=mirror;selected={x:x*w-.5,y:y*h-.5};seed={x,y,time:previousTime};
    target.interrupt();trace=[seed];offset(seed,seed);draw();readyControls();message('Point selected. Following the next frame.');
  }
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;const r=canvas.getBoundingClientRect();
    if(!r.width||!r.height)return;
    cursor=[Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))];pick();
  });
  canvas.addEventListener('keydown',e=>{
    const step=e.shiftKey?8:1;const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(d){e.preventDefault();e.stopPropagation();aiming=true;cursor=[Math.max(0,Math.min(1,cursor[0]+d[0]*step/work.width)),Math.max(0,Math.min(1,cursor[1]+d[1]*step/work.height))];draw();}
    if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();pick();}
  });
  function replay(){
    if(running||trace.length<2){message('Track a point across two or more frames, then stop the video to replay its trace.');return false;}
    stopReplay();replayThrough=-1;box.open=true;const began=win.performance.now(),t0=trace[0].time;let i=0;
    const step=clock=>{
      if(!box.open||doc.hidden){stopReplay();return;}
      const upto=t0+clock-began;while(i+1<trace.length&&trace[i+1].time<=upto)i++;
      const stride=Math.max(1,Math.ceil((i+1)/500)),line=[];for(let j=0;j<i;j+=stride)line.push(trace[j]);line.push(trace[i]);
      replayThrough=i;blank();path(line,traceMirror);const p=trace[i];crosshair(traceMirror?1-p.x:p.x,p.y,'#ffce6a');offset(p,trace[0]);
      if(i+1<trace.length)playback=win.requestAnimationFrame(step);
      else{playback=null;message('Point replay complete. The line shows observed positions in the image.');}
    };
    message('Replaying the recorded point positions.');playback=win.requestAnimationFrame(step);return true;
  }
  function clear(){
    replayThrough=-1;target.clear();stopReplay();trace=[];seed=null;selected=null;output.textContent='';readyControls();blank();
    message(running?'Select a new point.':'Start a camera or local video to follow an image point.');
    if(previous)draw();
  }
  const resize=win.ResizeObserver ? new win.ResizeObserver(()=>{
    if (!box.open) return;
    if (previous) draw();
    else if (replayThrough>=0 && trace[replayThrough]) {
      blank();path(trace.slice(0,replayThrough+1),traceMirror);
      const p=trace[replayThrough];crosshair(traceMirror?1-p.x:p.x,p.y,'#ffce6a');
    } else blank();
  }) : null;
  resize?.observe(canvas);
  replayButton.onclick=replay;clearButton.onclick=clear;
  box.addEventListener('toggle',()=>{if(box.open)schedule();else{cancel();stopReplay();reset();}});
  const interrupt=()=>{cancel();reset('The video paused or changed. Select a fresh point when it resumes.');schedule();};
  const visibility=()=>{if(doc.hidden){cancel();stopReplay();reset();}else schedule();};
  doc.addEventListener('visibilitychange',visibility);
  for(const type of ['seeking','pause','emptied'])video.addEventListener(type,interrupt);
  const resume=()=>schedule();video.addEventListener('playing',resume);
  message('Start a camera or local video to follow an image point.');readyControls();
  return {element:box,source(next,active){
    const allowed=next==='clip'||next==='camera';box.hidden=!allowed;const value=allowed&&Boolean(active);
    if(kind!==next||running!==value){
      cancel();stopReplay();const changed=kind!==null&&(kind!==next||value&&!running);
      running=value;mirror=next==='camera';kind=next;
      if(changed)clear();reset();
      if(!running&&trace.length>1)message('Video stopped. Replay the point trace or clear it.');
      if(!running&&paint)paint.clearRect(0,0,work.width,work.height);
    }
    readyControls();schedule();
  },open(wantReplay=false){box.open=true;summary.focus({preventScroll:true});if(wantReplay===true)return replay();if(wantReplay==='target')target.open();schedule();return true;},
    reset:interrupt,clear,dispose(){resize?.disconnect();displayFrame.clear();picture=null;cancel();stopReplay();previous=null;trace=[];blank();if(paint)paint.clearRect(0,0,work.width,work.height);
      for(const type of ['seeking','pause','emptied'])video.removeEventListener(type,interrupt);
      doc.removeEventListener('visibilitychange',visibility);video.removeEventListener('playing',resume);}};
}
