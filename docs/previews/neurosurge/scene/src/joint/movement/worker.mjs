import {bands,createForecaster,pooled,recordingFormat} from './inference.mjs';
const ready=(async()=>{
  const [meta,weights]=await Promise.all([fetch(new URL('weights.json',import.meta.url)),fetch(new URL('weights.bin',import.meta.url))]);
  if(!meta.ok||!weights.ok)throw Error('Open the viewer using its launcher so the model files can load.');
  return createForecaster(await meta.json(),await weights.arrayBuffer());
})();
self.onmessage=async ({data})=>{
  try{
    const predict=await ready;
    if(data.validate){
      const r=recordingFormat(data.recording,data.mode);
      const previews=r.windows.map(row=>{
        predict(r.source,row,data.mode,'linear');
        const extra={};
        if(data.mode!=='neural'&&row.microphone_samples)extra.heardBands=bands(row.microphone_samples,row.sample_rate_hz).map(a=>Array.from(a));
        if(data.mode!=='body'&&r.source==='HVC'&&row.event_counts)extra.localPopulation=row.event_counts.map(a=>Array.from(pooled(a)));
        return extra;
      });
      self.postMessage({id:data.id,valid:true,previews});return;
    }
    const value=predict(data.source,data.row,data.mode,data.method);
    self.postMessage({id:data.id,value:value.values});
  }catch(e){self.postMessage({id:data.id,error:e.message});}
};
