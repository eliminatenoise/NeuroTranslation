import {handSelections,readHand} from './hand-pose.mjs';
import {cropAtWrist} from './hand-recovery.mjs';

const cropPixels=224;

export function createBodyHands(canvasFor=(width,height)=>new OffscreenCanvas(width,height)) {
  let canvas, paint;

  function image(frame,crop) {
    canvas ??= canvasFor(cropPixels,cropPixels);
    paint ??= canvas.getContext('2d');
    if (!paint) return null;
    paint.drawImage(frame,crop.left,crop.top,crop.size,crop.size,0,0,cropPixels,cropPixels);
    return canvas;
  }

  return async (frame,bodyPoints,detector,measureFingers=false,helper=null) => {
    const pose={},paths={},fingerAngles={},fingerSources={};
    let usedHelper=false;
    const sides=handSelections.bothHands.map(part=>({part,crop:cropAtWrist(frame,bodyPoints,part)}));
    const [left,right]=sides;
    let rightDetection;
    if (helper?.ready && left.crop && right.crop) {
      const rightImage=image(frame,right.crop);
      if (rightImage?.transferToImageBitmap) {
        let bitmap;
        try {
          bitmap=rightImage.transferToImageBitmap();
          rightDetection=helper.detect(bitmap).catch(()=>null);
        } catch (error) {
          bitmap?.close();
          helper.close();
        }
      }
    }
    for (const {part,crop} of sides) {
      if (!crop) continue;
      const {left,top,size,hand:bodyWrist,other,tolerance}=crop;
      let observed=part==='rightHand' && rightDetection ? await rightDetection : null;
      if (observed) usedHelper=true;
      if (!observed) {
        const bitmap=image(frame,crop);
        if (!bitmap) break;
        observed=detector.detect(bitmap);
      }
      const matches=observed.landmarks.flatMap((image,index)=>{
        const wrist=image?.[0];
        if (!wrist || wrist.x<0 || wrist.x>1 || wrist.y<0 || wrist.y>1) return [];
        const x=left+wrist.x*size,y=top+wrist.y*size;
        const distance=Math.hypot(x-bodyWrist[0],y-bodyWrist[1]);
        if (!(distance<=tolerance) || (other && distance+6>=Math.hypot(x-other[0],y-other[1]))) return [];
        return [index];
      });
      if (matches.length!==1) continue;
      const index=matches[0];
      const hand=readHand(observed.landmarks[index],observed.worldLandmarks?.[index],part,measureFingers);
      if (!hand) continue;
      Object.assign(pose,hand.pose);
      paths[part]=hand.path.map(chain=>chain.map(([x,y])=>[(left+x*size)/frame.width,(top+y*size)/frame.height]));
      if (hand.angles) {
        fingerAngles[part]=hand.angles;
        fingerSources[part]='wristCrop';
      }
    }
    if (!Object.keys(paths).length) return {pose:null,paths:null,usedHelper};
    return measureFingers ? {pose,paths,fingerAngles,fingerSources,usedHelper} : {pose,paths,usedHelper};
  };
}
