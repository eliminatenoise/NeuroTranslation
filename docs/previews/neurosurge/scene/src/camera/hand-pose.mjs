import {cameraFacingSurface} from './hand-facing.mjs';
import {visibleFingerBends} from '../joint/fingers/hand.mjs';

const digits = [['index', 5], ['middle', 9], ['ring', 13], ['little', 17]];
const palmChains = [[0, 1, 2, 3, 4], ...digits.map(([, start]) => [0, start, start + 1, start + 2, start + 3])];
const leftLimits = [[-10, 90], [0, 105], [0, 75]];
const ends = ['mcp', 'pip', 'dip'];

export const handSelections = Object.freeze({
  leftHand: ['leftHand'], rightHand: ['rightHand'], bothHands: ['leftHand', 'rightHand']
});
export const handTrackingMessages = Object.freeze({
  loading: 'Loading finger tracking on this device.',
  unavailable: 'Finger tracking is unavailable. Choose an arm or leg to keep tracking.'
});
export const leftHandTargets = Object.freeze({
  ...Object.fromEntries(digits.flatMap(([digit]) => ends.map((end, index) => [`${digit}_${end}_flex`, leftLimits[index]]))),
  thumb_mcp_flex: [-10, 55], thumb_ip_flex: [-20, 70]
});
export const rightHandTargets = Object.freeze({
  ...Object.fromEntries(digits.map(([digit]) => [`r_${digit}_flex`, [-30, 90]])),
  r_thumb_flex: [-20, 90], r_grasp: [0, 0], r_open: [0, 0]
});

const isPoint = p => p && [p.x, p.y, p.z].every(Number.isFinite);
const difference = (a, b) => [a.x - b.x, a.y - b.y, a.z - b.z];
const unit = v => {
  const length = Math.hypot(...v);
  return length > 1e-5 ? v.map(x => x / length) : null;
};
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const degrees = angle => angle * 180 / Math.PI;
const bend = (a, b) => degrees(Math.atan2(Math.hypot(...cross(a, b)), dot(a, b)));
const range = (value, [low, high]) => Math.max(low, Math.min(high, value));

// The normal right-hand game controls still receive one bend per digit.
function combinedBend(values, shares) {
  return values.reduce((sum, value, index) => sum + value * shares[index], 0) /
    shares.reduce((sum, share) => sum + share ** 2, 0);
}

function handJoints(points, usable, side) {
  const link = (a, b) => usable[a] && usable[b] ? unit(difference(points[b], points[a])) : null;
  const across = link(17, 5), ahead = link(0, 9);
  const perpendicular = across && ahead && unit(cross(across, ahead));
  const palm = perpendicular && (side === 'rightHand' ? perpendicular : perpendicular.map(v => -v));
  const individual = {}, coarse = {};
  for (const [digit, start] of digits) {
    const [base, middle, tip] = [0, 1, 2].map(i => link(start+i, start+i+1));
    const angles = [base && palm && degrees(Math.asin(range(dot(base, palm), [-1, 1]))),
      base && middle && bend(base, middle), middle && tip && bend(middle, tip)];
    angles.forEach((value, i) => {
      const id = digit+'_'+ends[i]+'_flex';
      if (Number.isFinite(value)) individual[id] = range(value, leftHandTargets[id]);
    });
    if (side === 'rightHand' && angles.every(Number.isFinite)) {
      const id = 'r_'+digit+'_flex';
      coarse[id] = range(combinedBend(angles, [1, 1.16, .95]), rightHandTargets[id]);
    }
  }
  const thumb = [1, 2, 3].map(i => link(i, i+1));
  const thumbAngles = [thumb[0] && thumb[1] && bend(thumb[0], thumb[1]), thumb[1] && thumb[2] && bend(thumb[1], thumb[2])];
  thumbAngles.forEach((value, i) => {
    const id = i === 0 ? 'thumb_mcp_flex' : 'thumb_ip_flex';
    if (Number.isFinite(value)) individual[id] = range(value, leftHandTargets[id]);
  });
  if (!Object.keys(individual).length) return null;
  if (side === 'leftHand') return {leftHand: individual};
  if (thumbAngles.every(Number.isFinite)) coarse.r_thumb_flex = range(combinedBend(thumbAngles, [.56,.9]), rightHandTargets.r_thumb_flex);
  if (Object.keys(individual).length === 14) Object.assign(coarse, {r_grasp: 0, r_open: 0});
  return Object.keys(coarse).length ? {rightHand: individual, joints: coarse} : {rightHand: individual};
}

function visiblePaths(image, usable) {
  const paths = [];
  for (const chain of palmChains) {
    let segment = [];
    for (const i of chain) {
      if (usable[i]) segment.push([image[i].x, image[i].y]);
      else {
        if (segment.length > 1) paths.push(segment);
        segment = [];
      }
    }
    if (segment.length > 1) paths.push(segment);
  }
  // The crop tracker uses the first point as its wrist anchor.
  if (!paths.length || paths[0][0][0] !== image[0].x || paths[0][0][1] !== image[0].y) paths.unshift([[image[0].x, image[0].y]]);
  return paths;
}

export function readHand(image, points, part, measureFingers = false) {
  if (!Array.isArray(image) || image.length !== 21 || !Array.isArray(points) || points.length !== 21) return null;
  const usable = Array.from({length:21}, (_, i) => isPoint(image[i]) && isPoint(points[i]) &&
    image[i].x >= 0 && image[i].x <= 1 && image[i].y >= 0 && image[i].y <= 1);
  if (!usable[0]) return null;
  const pose = handJoints(points, usable, part);
  if (!pose) return null;
  return {pose, path:visiblePaths(image, usable),
    ...(measureFingers && {angles:visibleFingerBends(points, usable)})};
}

export function addCroppedHand(current, found, part, path, source) {
  const result = {...current, pose: {...current.pose, ...found.pose}, paths: {...current.paths, [part]: path}};
  if (current.fingerAngles || found.fingerAngles) {
    result.fingerAngles = {...current.fingerAngles, ...found.fingerAngles};
    result.fingerSources = {...current.fingerSources, [part]: source};
  }
  return result;
}

export function followHands(result, selection, measureFingers = false, frame = null) {
  if (!Object.hasOwn(handSelections, selection)) return {pose: null, paths: null};
  const side = label => label === 'Left' ? 'leftHand' : label === 'Right' ? 'rightHand' : null;
  const candidates = (result.handedness ?? result.handednesses ?? []).map((items, index) => ({
    part: side(items[0]?.categoryName), confidence: items[0]?.score, index
  }));
  const pose = {}, paths = {}, fingerAngles = {}, fingerSources = {}, handFacing = {};
  for (const part of handSelections[selection]) {
    // Withhold ambiguous images. A second estimate of that side can come from
    // another person, and the application cannot safely choose between them.
    const matching = candidates.filter(row => row.part === part);
    if (matching.length !== 1 || !(matching[0].confidence >= .85)) continue;
    const index = matching[0].index;
    const hand = readHand(result.landmarks?.[index], result.worldLandmarks?.[index], part, measureFingers);
    if (!hand) continue;
    Object.assign(pose, hand.pose);
    if (frame) {
      const surface = cameraFacingSurface(result.landmarks[index], part, frame.width, frame.height);
      if (surface) handFacing[part] = surface;
    }
    if (measureFingers) {
      fingerSources[part] = 'fullFrame';
      if (hand.angles) fingerAngles[part] = hand.angles;
    }
    paths[part] = hand.path;
  }
  if (!Object.keys(paths).length) return {pose: null, paths: null};
  const observation = {pose, paths};
  if (Object.keys(handFacing).length) observation.handFacing = handFacing;
  if (measureFingers) Object.assign(observation, {fingerAngles, fingerSources});
  return observation;
}
