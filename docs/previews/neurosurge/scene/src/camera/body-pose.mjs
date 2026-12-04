// Retarget one person's visible movement to the rig. Depth comes from the monocular
// pose model. Nothing in this packet measures distance from the camera.
import {ankleJoints, ankleLimits, hipAbductionJoints, hipAbductionLimits, hipJoints, hipLimits,
  poseForSelection, shinsOverlap, sideArmFlexLimits} from './limb-pose.mjs';

const torsoSites = [11, 12, 23, 24];

function visibility(image, sites) {
  let least = 1;
  for (const i of sites) {
    const p = image?.[i];
    if (!p || !(p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1) ||
        !Number.isFinite(p.visibility) || p.visibility < 0.65 || p.visibility > 1) return 0;
    least = Math.min(least, p.visibility);
  }
  return least;
}
const diff = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const middle = (a, b) => a.map((n, i) => (n + b[i]) / 2);
const degrees = radians => radians * 180 / Math.PI;
const bounded = (x, low, high) => Math.max(low, Math.min(high, x));
function unit(v, minimum = 0.0001) {
  const length = Math.hypot(...v);
  return Number.isFinite(length) && length > minimum ? v.map(n => n / length) : null;
}
function site(world, index) {
  const p = world?.[index];
  return p && [p.x,p.y,p.z].every(Number.isFinite) ? [p.x,p.y,p.z] : null;
}
function chestFrame(image, world, w, h) {
  if (!visibility(image, torsoSites) || !(w > 0 && h > 0)) return null;
  const [ls, rs, lh, rh] = torsoSites.map(i => site(world,i));
  if (!ls || !rs || !lh || !rh) return null;
  // The source bitmap faces the player. Reject an edge-on, rear or collapsed torso.
  const minBreadth = 0.025 * Math.min(w,h);
  if ((image[11].x-image[12].x)*w < minBreadth || (image[23].x-image[24].x)*w < minBreadth) return null;
  const shoulders = middle(ls,rs), hips = middle(lh,rh);
  const torso = diff(hips,shoulders), length = Math.hypot(...torso);
  const down = unit(torso);
  const across = unit(diff(lh,rh),length*0.15);
  if (!across || !down) return null;
  const front = unit(cross(down,across),0.6);
  if (!front) return null;
  return {down,front,left:cross(front,down),length};
}
function direction(world, from, to, frame, minimum) {
  const a = site(world,from), b = site(world,to);
  if (!a || !b) return null;
  const vector = unit(diff(b,a), minimum*frame.length);
  return vector && [dot(vector,frame.left), dot(vector,frame.down), dot(vector,frame.front)];
}

function imageDistance(image, a, b, w, h) {
  return Math.hypot((image[a].x-image[b].x)*w,(image[a].y-image[b].y)*h);
}

function feetOverlap(image, w, h) {
  if (!visibility(image,[29,30,31,32])) return false;
  const separation = Math.min(imageDistance(image,29,31,w,h),imageDistance(image,30,32,w,h))/4;
  return imageDistance(image,29,30,w,h) < separation && imageDistance(image,31,32,w,h) < separation;
}

function anklePitch(world, frame, knee, ankle, heel, toe) {
  const shin = direction(world,knee,ankle,frame,0.5);
  const foot = direction(world,heel,toe,frame,0.18);
  if (!shin || !foot || Math.min(Math.hypot(shin[1],shin[2]),Math.hypot(foot[1],foot[2])) < 0.5) return null;
  // In the chest's down/forward plane a neutral foot turns 90 degrees from
  // the shin. A turn in the opposite direction cannot establish this axis.
  const signed = shin[1]*foot[2]-shin[2]*foot[1];
  if (signed <= 0) return null;
  const along = shin[1]*foot[1]+shin[2]*foot[2];
  return bounded(degrees(Math.atan2(signed,along))-90,...ankleLimits);
}

// World coordinates set the upper arm's direction and the thigh's direction.
// Elbow and knee evidence still requires the usable projected limb in the source image.
export function bodyPose(image, world, w, h, hasDetail) {
  const result = {}, joints = {}, confidence = {};
  const frame = chestFrame(image,world,w,h);
  if (!frame) return {result:null, confidence};
  const projected = poseForSelection(image,w,h,'armsAndKnees',hasDetail);
  const kneeIsDistinct = !visibility(image,[25,26]) ||
    Math.hypot((image[25].x-image[26].x)*w,(image[25].y-image[26].y)*h) > 0.025*Math.min(w,h);
  const imageTorso = Math.hypot((image[23].x+image[24].x-image[11].x-image[12].x)*w,
    (image[23].y+image[24].y-image[11].y-image[12].y)*h)/2;
  const anklesDistinct = Number.isFinite(imageTorso) && imageTorso >= 0.08*Math.min(w,h) &&
    !shinsOverlap(image,w,h) && !feetOverlap(image,w,h);
  for (const [side,S,offset,sign] of [['left','L',0,1],['right','R',1,-1]]) {
    const arm = side+'Arm', hip = side+'Hip', knee = side+'Leg';
    const shoulder = 11+offset, elbow = 13+offset, wrist = 15+offset, pelvis = 23+offset, thigh = 25+offset;
    const armEvidence = side==='left' ? projected?.leftArm : Number.isFinite(projected?.joints?.r_elbow_flex);
    if (armEvidence) {
      const upper = direction(world,shoulder,elbow,frame,0.18);
      const forearm = direction(world,elbow,wrist,frame,0.15);
      const reach = direction(world,shoulder,wrist,frame,0.08);
      const horizontal = upper && Math.hypot(upper[0],upper[2]);
      const ambiguousOverhead = side === 'right' && upper && upper[1] < 0 && horizontal < 0.08;
      if (upper && forearm && reach && !ambiguousOverhead) {
        const elbowDeg = bounded(degrees(Math.acos(bounded(dot(upper,forearm),-1,1))),0,145);
        if (side==='left') {
          // Left reach rig is -X left, +Y up, -Z forward.
          const rig = v => v.map(n => -n);
          result.leftArm = {bearing:rig(reach),upper:rig(upper),elbowDeg};
        } else {
          // Divide the upper arm's elevation between the rig's outward and
          // forward controls. This avoids a 180-degree flexion switch as the
          // player raises a lateral arm through shoulder height.
          const outward = -upper[0], forward = upper[2];
          const elevation = degrees(Math.atan2(horizontal,upper[1]));
          const scale = horizontal > 0 ? elevation / horizontal : 0;
          joints.r_shoulder_abd = bounded(scale*outward,0,180);
          joints.r_shoulder_flex = bounded(scale*forward,...sideArmFlexLimits);
          joints.r_elbow_flex = elbowDeg;
        }
        confidence[arm] = visibility(image,[...torsoSites,elbow,wrist]);
      }
    }
    const hipEvidence = visibility(image,[...torsoSites,thigh]);
    if (hipEvidence && kneeIsDistinct && hasDetail(hip)) {
      const upper = direction(world,pelvis,thigh,frame,0.28);
      if (upper && Math.hypot(upper[1],upper[2])>0.15) {
        joints[hipJoints[hip]] = bounded(degrees(Math.atan2(upper[2],upper[1])),...hipLimits);
        joints[hipAbductionJoints[hip]] = bounded(degrees(Math.asin(bounded(sign*upper[0],-1,1))),...hipAbductionLimits);
        confidence[hip] = hipEvidence;
      }
    }
    const ext = projected?.joints?.['knee_ext_'+S];
    const kneeEvidence = visibility(image,[...torsoSites,thigh,27+offset,31+offset]);
    if (kneeEvidence && Number.isFinite(ext)) {
      joints['knee_ext_'+S] = ext;
      confidence[knee] = kneeEvidence;
    }
    const lower = 27+offset, heel = 29+offset, toe = 31+offset, foot = side+'Ankle';
    const ankleEvidence = anklesDistinct && visibility(image,[...torsoSites,thigh,lower,heel,toe]);
    if (ankleEvidence && imageDistance(image,thigh,lower,w,h) >= 0.5*imageTorso &&
        imageDistance(image,heel,toe,w,h) >= 0.18*imageTorso) {
      const pitch = anklePitch(world,frame,thigh,lower,heel,toe);
      if (pitch !== null && hasDetail(foot)) {
        joints[ankleJoints[foot]] = pitch;
        confidence[foot] = ankleEvidence;
      }
    }
  }
  if (Object.keys(joints).length) result.joints = joints;
  return {result:result.leftArm || result.joints ? result : null, confidence};
}
