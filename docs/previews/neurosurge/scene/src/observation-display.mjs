import {mobileDisplay, nativePixelRatio} from './ns-mobile-display.mjs';

// Paint measured positions in their original image coordinates. The displayed
// canvas includes the same centred letterbox as its source video or image.
export function prepareObservation(canvas, ctx, width, height, box=canvas) {
  const win=canvas.ownerDocument.defaultView;
  let pixelsX=width, pixelsY=height;
  if (mobileDisplay(win)) {
    if (box===canvas) {
      const aspect=width+' / '+height;
      if (canvas.style.aspectRatio!==aspect) canvas.style.aspectRatio=aspect;
    }
    const rect=box.getBoundingClientRect();
    if (!(rect.width>0 && rect.height>0)) return false;
    const density=nativePixelRatio(win);
    pixelsX=Math.max(1,Math.round(rect.width*density));
    pixelsY=Math.max(1,Math.round(rect.height*density));
  }
  if (canvas.width!==pixelsX || canvas.height!==pixelsY) {
    canvas.width=pixelsX;
    canvas.height=pixelsY;
  }
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,pixelsX,pixelsY);
  const scale=Math.min(pixelsX/width,pixelsY/height);
  ctx.setTransform(scale,0,0,scale,(pixelsX-width*scale)/2,(pixelsY-height*scale)/2);
  return true;
}

// Snapshot the same decoded frame as inference. Resampling the presentation
// never changes the model buffer, measurement units or the issued forecast.
export function cameraDisplaySnapshot(screen) {
  const win=screen.ownerDocument.defaultView;
  if (!mobileDisplay(win)) return {capture:()=>null,clear(){}};
  const picture=screen.ownerDocument.createElement('canvas');
  const ctx=picture.getContext('2d',{alpha:false});
  function capture(source,width,height,logicalWidth,logicalHeight) {
    const aspect=logicalWidth+' / '+logicalHeight;
    if (screen.style.aspectRatio!==aspect) screen.style.aspectRatio=aspect;
    const rect=screen.getBoundingClientRect();
    if (!ctx || !(rect.width>0 && rect.height>0)) return null;
    const ratio=Math.min(1, nativePixelRatio(win)*Math.min(rect.width/width,rect.height/height));
    const w=Math.max(1,Math.round(width*ratio)),h=Math.max(1,Math.round(height*ratio));
    if (picture.width!==w || picture.height!==h) {picture.width=w;picture.height=h;}
    ctx.drawImage(source,0,0,w,h);
    return picture;
  }
  return {capture,clear(){picture.width=picture.height=1;}};
}
