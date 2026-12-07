// One crop can be in flight. A failed helper leaves the original detector available.
export function createHandCropChannel(weights) {
  const entry = typeof __NS_HAND_CROP__ === 'string' ? __NS_HAND_CROP__ : './hand-crop-worker.js';
  const worker = new Worker(new URL(entry, import.meta.url));
  let ready=false, closed=false, pending, timer, announce;
  const started=new Promise(resolve=>{announce=resolve;});

  function close() {
    if (closed) return;
    closed=true;
    ready=false;
    clearTimeout(timer);
    worker.terminate();
    announce(false);
    pending?.reject(new Error('The optional hand worker stopped.'));
    pending=undefined;
  }

  worker.onerror=worker.onmessageerror=close;
  worker.onmessage=({data})=>{
    if (closed) return;
    if (data.type==='failed') return close();
    if (data.type==='ready') {
      clearTimeout(timer);
      ready=true;
      announce(true);
    } else if (data.type==='crop' && pending) {
      clearTimeout(timer);
      const request=pending;
      pending=undefined;
      request.resolve(data.detection);
    }
  };
  timer=setTimeout(close,5000);
  Promise.resolve(weights).then(buffer=>{
    if (closed) return;
    const copy=buffer.slice();
    worker.postMessage({type:'init',weights:copy},[copy.buffer]);
  }).catch(close);

  return {get ready(){return ready;}, started, close,
    detect(frame) {
      return new Promise((resolve,reject)=>{
        if (!ready || pending) {
          frame.close();
          reject(new Error('The optional hand worker is unavailable.'));
          return;
        }
        try {
          pending={resolve,reject};
          worker.postMessage({type:'crop',frame},[frame]);
          timer=setTimeout(close,500);
        } catch (error) {
          frame.close();
          close();
        }
      });
    }
  };
}
