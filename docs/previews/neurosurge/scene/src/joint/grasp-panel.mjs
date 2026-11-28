/** Keep the game paused while the player examines an archived recording. */
export function bindGraspPanel(dialog, close) {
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
  let iframe=null;
  function reset() {
    section.hidden=true;dialog.classList.remove('ns-grasp-open');iframe?.remove();iframe=null;
  }
  const studies={
    grasp:{label:'Grasp forecasts',title:'Recorded grasp signals and forecasts',page:'./grasp/index.html'},
    birdsong:{label:'Birdsong forecasts',title:'Recorded birdsong and forecasts',page:'./birdsong/index.html'},
    phone:{label:'Knee movement',title:'Phone and optical motion',page:'./movement/phone/index.html'},
    movement:{label:'Movement forecasts',title:'Movement forecasts across recordings',page:'./movement/index.html'}
  };
  function open(study='grasp') {
    const model=studies[study];
    if(!model)return;
    reset();
    heading.textContent=model.label;
    iframe=doc.createElement('iframe');
    iframe.title=model.title;
    iframe.allow="camera 'none'; microphone 'none'; geolocation 'none'";
    iframe.referrerPolicy='no-referrer';
    iframe.src=new URL(model.page,import.meta.url).href;
    section.append(iframe);section.hidden=false;dialog.classList.add('ns-grasp-open');
    dialog.setAttribute('aria-labelledby',heading.id);dialog.removeAttribute('aria-describedby');
    back.focus({preventScroll:true});
  }
  function message(event) {
    if(iframe && event.source===iframe.contentWindow && event.origin===win.location.origin && event.data==='ns-close-grasp-study')close();
  }
  win.addEventListener('message',message);
  return {open,reset,dispose(){reset();win.removeEventListener('message',message);style.remove();section.remove();}};
}
