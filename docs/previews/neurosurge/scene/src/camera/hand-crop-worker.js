// This worker receives only the cropped image from the active body tracker.
let detector;
let surface;
let draw;

self.onmessage = async ({data}) => {
  try {
    if (data.type==='init') {
      const {openCameraVision}=await import('./pose-assets.mjs');
      const {fileset,HandLandmarker}=await openCameraVision();
      detector=await HandLandmarker.createFromOptions(fileset,{
        baseOptions:{delegate:'CPU',modelAssetBuffer:data.weights},runningMode:'IMAGE',numHands:2,
        minHandDetectionConfidence:.6,minHandPresenceConfidence:.6,minTrackingConfidence:.6
      });
      self.postMessage({type:'ready'});
    } else if (data.type==='crop' && detector) {
      surface ??= new OffscreenCanvas(data.frame.width,data.frame.height);
      draw ??= surface.getContext('2d');
      draw.drawImage(data.frame,0,0);
      self.postMessage({type:'crop',detection:detector.detect(surface)});
    }
  } catch (error) {
    self.postMessage({type:'failed',message:String(error.message||error)});
  } finally {
    data.frame?.close();
  }
};
