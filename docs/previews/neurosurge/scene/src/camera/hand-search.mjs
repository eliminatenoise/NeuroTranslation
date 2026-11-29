import {addCroppedHand, followHands, handSelections} from './hand-pose.mjs';

const sides = ['leftHand', 'rightHand'];
const maxGap = 150.001;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function region(cx, cy, size, width, height) {
  const side = Math.min(width, height, size);
  return {left:clamp(cx - side/2, 0, width-side), top:clamp(cy - side/2, 0, height-side), side};
}

function searchGrid(width, height) {
  const side = .62 * Math.min(width, height);
  const count = span => Math.max(2, 1 + Math.ceil((span - side) / (.73 * side)));
  const nx=count(width), ny=count(height), out=[];
  for (let y=ny-1; y>=0; y--) {
    for (let x=0; x<nx; x++) out.push({left:x*(width-side)/(nx-1), top:y*(height-side)/(ny-1), side});
  }
  return out;
}

function describe(path, width, height) {
  const points=path.flat();
  const xs=points.map(p=>p[0]*width), ys=points.map(p=>p[1]*height);
  const left=Math.min(...xs), right=Math.max(...xs), top=Math.min(...ys), bottom=Math.max(...ys);
  return {x:xs[0], y:ys[0], cx:(left+right)/2, cy:(top+bottom)/2, span:Math.max(right-left,bottom-top)};
}

export function createHandSearch() {
  let activeKey, lastTime, grid=[], cursor=0, scratch, paint;
  const recent=new Map();
  function reset() {
    recent.clear();activeKey=undefined;lastTime=undefined;cursor=0;
  }
  function search(current, frame, limb, selection, time, detector, measureFingers) {
    if (!detector || !Number.isFinite(time) || !handSelections[limb]) {reset();return current;}
    const {width,height}=frame, key=[width,height,limb,selection].join('/');
    if (key!==activeKey || time<=lastTime || time-lastTime>maxGap) {
      reset();grid=searchGrid(width,height);activeKey=key;
    }
    lastTime=time;
    const wanted=handSelections[limb].filter(side=>!current?.paths?.[side]);
    for (const side of sides) {
      if (!wanted.includes(side) || time-recent.get(side)?.time>maxGap) recent.delete(side);
    }
    if (!wanted.length) return current;
    let result=current??{};
    try {
      scratch??=new OffscreenCanvas(256,256);
      paint??=scratch.getContext('2d');
      if (!paint) return current;
      const crops=[];
      for (const side of wanted) {
        const last=recent.get(side);
        if (last) crops.push({area:region(last.cx,last.cy,clamp(last.span*2.5,64,.85*Math.min(width,height)),width,height),side});
      }
      if (wanted.some(side=>!recent.has(side)) && crops.length<2) {
        crops.push({area:grid[cursor++%grid.length]});
      }
      const found=new Map();
      for (const {area,side:expected} of crops) {
        paint.drawImage(frame,area.left,area.top,area.side,area.side,0,0,256,256);
        const observation=detector.detect(scratch);
        const labels=observation.handedness??observation.handednesses??[];
        for (const side of wanted) {
          if ((expected && side!==expected) || found.has(side)) continue;
          const name=side==='leftHand'?'Left':'Right';
          const items=labels.filter(item=>item[0]?.categoryName===name);
          if (items.length!==1 || items[0][0].score<.93) continue;
          const hand=followHands(observation,side,measureFingers);
          const path=hand.paths?.[side];
          if (!path || path.flat().length<10) continue;
          const global=path.map(chain=>chain.map(([x,y])=>[(area.left+x*area.side)/width,(area.top+y*area.side)/height]));
          const next=describe(global,width,height);
          const opposite=side==='leftHand'?'rightHand':'leftHand';
          const other=current?.paths?.[opposite];
          if (other) {
            const known=describe(other,width,height);
            if (Math.hypot(known.x-next.x,known.y-next.y)<Math.max(12,.46*Math.max(known.span,next.span))) continue;
          }
          found.set(side,{hand,global,next});
        }
      }
      const left=found.get('leftHand')?.next, right=found.get('rightHand')?.next;
      if (left && right && Math.hypot(left.x-right.x,left.y-right.y)<Math.max(12,.46*Math.max(left.span,right.span))) {
        recent.clear();return result;
      }
      for (const side of wanted) {
        const value=found.get(side), last=recent.get(side);
        if (!value) {recent.delete(side);continue;}
        const {hand,global,next}=value;
        if (last && time>last.time && time-last.time<=maxGap &&
            Math.hypot(next.x-last.x,next.y-last.y)<=Math.max(12,.50*Math.max(next.span,last.span))) {
          result=addCroppedHand(result,hand,side,global,'imageSearch');
        }
        recent.set(side,{...next,time});
      }
    } catch {
      reset();
      return current;
    }
    return result;
  }
  return {search,reset};
}
