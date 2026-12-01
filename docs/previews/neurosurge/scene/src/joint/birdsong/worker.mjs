import {loadBrowserModel,microphoneBands} from './inference.mjs';
const ready=loadBrowserModel();
self.onmessage=async ({data})=>{
  try{const predict=await ready;const value=predict(data.record,data.mode,data.method);
    const pastBands=data.previewBands&&data.record.microphone_samples?microphoneBands(data.record.microphone_samples).map(v=>Array.from(v)):null;
    self.postMessage({id:data.id,value,pastBands});}
  catch(error){self.postMessage({id:data.id,error:error.message});}
};
