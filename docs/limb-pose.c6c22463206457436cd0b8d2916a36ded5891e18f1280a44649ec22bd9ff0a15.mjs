import {handSelections, rightHandTargets} from './hand-pose.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';

// Coordinates come from the raw video bitmap. Only the on-screen preview is mirrored.
// A frontal person's anatomical right lies to the left of the image.
const chains = {
  rightArm: [11, 12, 14, 16],
  leftArm: [12, 11, 13, 15],
  rightLeg: [23, 24, 26, 28],
  leftLeg: [24, 23, 25, 27],
  rightHip: [11, 12, 24, 26],
  leftHip: [12, 11, 23, 25],
  leftAnkle: [25, 27, 29, 31],
  rightAnkle: [26, 28, 30, 32]
};

export const hipJoints = Object.freeze({leftHip: 'hip_flex_L', rightHip: 'hip_flex_R'});
export const hipLimits = Object.freeze([-30, 120]);
export const hipAbductionJoints = Object.freeze({leftHip: 'hip_abd_L', rightHip: 'hip_abd_R'});
export const hipAbductionLimits = Object.freeze([-30, 45]);
export const ankleJoints = Object.freeze({leftAnkle: 'ankle_dorsi_L', rightAnkle: 'ankle_dorsi_R'});
export const ankleLimits = Object.freeze([-50, 20]);
export const ankleNames = Object.freeze({leftAnkle: 'Left ankle', rightAnkle: 'Right ankle'});
const leftSideLeg = Object.freeze(['leftHip', 'leftLeg', 'leftAnkle']);
const rightSideLeg = Object.freeze(['rightHip', 'rightLeg', 'rightAnkle']);
export const sideLegs = Object.freeze({
  leftLegSide: leftSideLeg,
  rightLegSide: rightSideLeg,
  leftArmLegSide: leftSideLeg,
  rightArmLegSide: rightSideLeg
});
export const sideArmParts = Object.freeze({
  leftArmSide: 'leftArm',
  rightArmSide: 'rightArm',
  leftArmLegSide: 'leftArm',
  rightArmLegSide: 'rightArm'
});
export const sideArmFlexLimits = Object.freeze([-60, 180]);
export const bodyTrackingChoice = Object.freeze({
  name: 'Full body',
  frame: 'Face the camera with your shoulders, wrists, hips, heels and toes in view. Bend each knee to begin tracking it.',
  parts: Object.freeze(['leftArm', 'rightArm', 'leftHip', 'rightHip', 'leftLeg', 'rightLeg', ...Object.keys(ankleNames)])
});
export const bodyAndHandsChoice = Object.freeze({
  name: 'Body and fingers',
  frame: 'Face the camera with your hands and feet in view. Keep your hands apart and bend each knee to start tracking it.',
  parts: Object.freeze([...bodyTrackingChoice.parts, ...handSelections.bothHands])
});
export const isBodySelection = choice => choice === 'bodyPose' || choice === 'bodyAndHands';

export function sideArmAngle(forward, down) {
  const degrees = Math.atan2(forward, down) * 180 / Math.PI;
  const [lower, upper] = sideArmFlexLimits;
  // An upper arm close to vertical can cross the angle's wrap point.
  return degrees < -135 ? upper : Math.max(lower, Math.min(upper, degrees)) || 0;
}

export const trackingChoices = {
  rightArm: {name: 'Right arm', frame: 'Face the lens. Show both shoulders, your right elbow and wrist.', motion: 'Right shoulder and elbow', parts: ['rightArm']},
  leftArm: {name: 'Left arm', frame: 'Face the lens. Show both shoulders, your left elbow and wrist.', motion: 'Left arm reach and elbow', parts: ['leftArm']},
  bothArms: {name: 'Both arms', frame: 'Face the lens with both shoulders, elbows and wrists in view.', motion: 'Both arms', parts: ['leftArm', 'rightArm']},
  leftArmSide: {name: 'Left arm from the side', frame: 'Turn sideways with your left arm toward the lens. Keep your face, hips, shoulder, elbow and wrist in view.', motion: 'Left arm forward and back', parts: ['leftArm']},
  rightArmSide: {name: 'Right arm from the side', frame: 'Turn sideways with your right arm toward the lens. Keep your face, hips, shoulder, elbow and wrist in view.', motion: 'Right arm forward and back', parts: ['rightArm']},
  leftLeg: {name: 'Left knee', frame: 'Turn partway sideways. Show shoulders, hips, your left knee and ankle.', motion: 'Left knee', parts: ['leftLeg']},
  rightLeg: {name: 'Right knee', frame: 'Turn partway sideways. Show shoulders, hips, your right knee and ankle.', motion: 'Right knee', parts: ['rightLeg']},
  leftHip: {name: 'Left hip lift', frame: 'Turn sideways. Keep your face, shoulders and left thigh in view.', motion: 'Left hip lift', parts: ['leftHip']},
  rightHip: {name: 'Right hip lift', frame: 'Turn sideways. Keep your face, shoulders and right thigh in view.', motion: 'Right hip lift', parts: ['rightHip']},
  leftLegSide: {name: 'Left leg from the side', frame: 'Turn sideways with your left leg nearer the lens. Keep your face, hips, knee, heel and toes in view.', motion: 'Left hip, knee and ankle', parts: sideLegs.leftLegSide},
  rightLegSide: {name: 'Right leg from the side', frame: 'Turn sideways with your right leg nearer the lens. Keep your face, hips, knee, heel and toes in view.', motion: 'Right hip, knee and ankle', parts: sideLegs.rightLegSide},
  leftArmLegSide: {name: 'Left arm and leg from the side', frame: 'Turn your left side toward the lens. Step back until your face, elbow, wrist, knee and foot fit in the picture.', motion: 'Left arm, hip, knee and ankle', parts: ['leftArm', ...leftSideLeg]},
  rightArmLegSide: {name: 'Right arm and leg from the side', frame: 'Turn your right side toward the lens. Step back until your face, elbow, wrist, knee and foot fit in the picture.', motion: 'Right arm, hip, knee and ankle', parts: ['rightArm', ...rightSideLeg]},
  armsAndKnees: {name: 'Both arms and knees', frame: 'Keep shoulders, elbows, wrists, hips and feet in view. Bend each knee where the lens can see it.', motion: 'Both arms and knees', parts: ['leftArm', 'rightArm', 'leftLeg', 'rightLeg']},
  bothKnees: {name: 'Both knees', frame: 'Turn partway sideways. Keep your shoulders, hips, knees and feet in view. Show a clear bend on each side.', motion: 'Both knees', parts: ['leftLeg', 'rightLeg']},
  leftHand: {name: 'Left fingers', frame: 'Hold your left hand near the lens with your wrist and all five fingertips in view.', motion: 'Left fingers', parts: handSelections.leftHand},
  rightHand: {name: 'Right fingers', frame: 'Hold your right hand near the lens with your wrist and all five fingertips in view.', motion: 'Right fingers', parts: handSelections.rightHand},
  bothHands: {name: 'Fingers on both hands', frame: 'Show both wrists and all ten fingertips. Keep the hands apart so they do not cover each other.', motion: 'Fingers on both hands', parts: handSelections.bothHands}
};

export function trackedLimbs(pose) {
  if (!pose) return [];
  const joints = pose.joints;
  return [
    pose.leftArm && 'leftArm',
    Number.isFinite(joints?.r_elbow_flex) && 'rightArm',
    pose.leftHand && 'leftHand',
    (pose.rightHand || Number.isFinite(joints?.r_index_flex)) && 'rightHand',
    Number.isFinite(joints?.knee_ext_L) && 'leftLeg',
    Number.isFinite(joints?.knee_ext_R) && 'rightLeg',
    Number.isFinite(joints?.[hipJoints.leftHip]) && 'leftHip',
    Number.isFinite(joints?.[hipJoints.rightHip]) && 'rightHip',
    Number.isFinite(joints?.[ankleJoints.leftAnkle]) && 'leftAnkle',
    Number.isFinite(joints?.[ankleJoints.rightAnkle]) && 'rightAnkle'
  ].filter(Boolean);
}

// A short loss releases the knee while retaining its starting calibration.
const BRIEF_KNEE_GAP_MS = 600;
export const kneeJoints = {
  leftLeg: ['knee_ext_L'], rightLeg: ['knee_ext_R'], leftLegSide: ['knee_ext_L'], rightLegSide: ['knee_ext_R'],
  leftArmLegSide: ['knee_ext_L'], rightArmLegSide: ['knee_ext_R'],
  bothKnees: ['knee_ext_L', 'knee_ext_R'], armsAndKnees: ['knee_ext_L', 'knee_ext_R'],
  bodyPose: ['knee_ext_L', 'knee_ext_R'], bodyAndHands: ['knee_ext_L', 'knee_ext_R']
};

export function supportsPartialTake(selection) {
  return isBodySelection(selection) || selection === 'armsAndKnees' || selection === 'bothHands' ||
    Object.hasOwn(sideLegs, selection);
}

// Each knee starts with two consecutive clear bends. After a longer occlusion
// in live full-body tracking, a previously calibrated knee can return straight
// once two consecutive frames support it. Missing frames withhold only that knee.
export function calibratedPose(stored, selection, result, now) {
  const keys = kneeJoints[selection];
  if (!keys) return result;
  // A visible arm can move while the knee waits for its second clear bend.
  const pose = {}, joints = {};
  const full = isBodySelection(selection);
  const frontArms = selection === 'armsAndKnees' || full;
  const sideArm = sideArmParts[selection];
  if ((frontArms || sideArm === 'leftArm') && result?.leftArm) pose.leftArm = result.leftArm;
  if (frontArms || sideArm === 'rightArm') {
    const keys = ['r_shoulder_abd', 'r_shoulder_flex', 'r_elbow_flex'];
    if (keys.every(key => Number.isFinite(result?.joints?.[key]))) {
      for (const key of keys) joints[key] = result.joints[key];
    }
  }
  if (Object.hasOwn(sideLegs, selection)) {
    const [hip, , ankle] = sideLegs[selection];
    for (const key of [hipJoints[hip], ankleJoints[ankle]]) {
      if (Number.isFinite(result?.joints?.[key])) joints[key] = result.joints[key];
    }
  }
  if (full) {
    for (const key of [...Object.values(hipJoints), ...Object.values(hipAbductionJoints), ...Object.values(ankleJoints)]) {
      if (Number.isFinite(result?.joints?.[key])) joints[key] = result.joints[key];
    }
  }
  if (selection === 'bodyAndHands') {
    if (result?.leftHand) pose.leftHand = result.leftHand;
    if (result?.rightHand) {
      pose.rightHand = result.rightHand;
      for (const key of Object.keys(rightHandTargets)) {
        if (Number.isFinite(result.joints?.[key])) joints[key] = result.joints[key];
      }
    }
  }
  for (const key of keys) {
    const state = stored[key] ??= {ready: false, calibrated: false, confirmations: 0, missingSince: null};
    const angle = result?.joints?.[key];
    if (state.missingSince !== null && now - state.missingSince >= BRIEF_KNEE_GAP_MS) state.ready = false;
    if (!Number.isFinite(angle)) {
      state.missingSince ??= now;
      state.confirmations = 0;
      continue;
    }
    state.missingSince = null;
    if (!state.ready) {
      const usable = -angle >= 45 || (full && state.calibrated);
      state.confirmations = usable ? state.confirmations + 1 : 0;
      state.ready = state.confirmations >= 2;
      if (state.ready && full) state.calibrated = true;
    }
    if (state.ready) joints[key] = angle;
  }
  if (Object.keys(joints).length) pose.joints = joints;
  return pose.leftArm || pose.leftHand || pose.rightHand || pose.joints ? pose : null;
}

// The preview draws only the three points used for an accepted limb.
export function observedLimbPaths(points, pose) {
  return Object.fromEntries(trackedLimbs(pose).map(limb => [
    limb, chains[limb].slice(1).map(index => [points[index].x, points[index].y])
  ]));
}

function between(a, b) { return [b[0] - a[0], b[1] - a[1]]; }
function dot(a, b) { return a[0] * b[0] + a[1] * b[1]; }
function signedTurn(a, b, forward) {
  return Math.atan2(forward * (a[1] * b[0] - a[0] * b[1]), dot(a, b)) * 180 / Math.PI;
}
function boundedAngle(angle, [lower, upper]) {
  return Math.max(lower, Math.min(upper, angle)) || 0;
}
function visible(p) {
  return p && Number.isFinite(p.x) && p.x >= 0 && p.x <= 1 &&
    Number.isFinite(p.y) && p.y >= 0 && p.y <= 1 &&
    Number.isFinite(p.visibility) && p.visibility >= 0.65;
}

function sideView(points, width, height, otherShoulder, shoulder, otherHip, hip) {
  const indices = [0, 7, 8, otherShoulder, shoulder, otherHip, hip];
  if (!indices.every(index => visible(points[index]))) return null;
  const xy = index => [points[index].x * width, points[index].y * height];
  const down = between(xy(shoulder), xy(hip));
  const torsoLength = Math.hypot(...down);
  if (torsoLength < Math.min(width, height) * 0.08 || down[1] < 0.7 * torsoLength) return null;

  // Work in the plane of the picture. The nose must project beyond both ears
  // and the torso must also appear narrow, so turning only the head is insufficient.
  const across = [down[1] / torsoLength, -down[0] / torsoLength];
  const noseFromLeftEar = dot(between(xy(7), xy(0)), across);
  const noseFromRightEar = dot(between(xy(8), xy(0)), across);
  const direction = Math.sign(noseFromLeftEar);
  const breadth = Math.max(Math.abs(dot(between(xy(otherShoulder), xy(shoulder)), across)),
    Math.abs(dot(between(xy(otherHip), xy(hip)), across)));
  if (noseFromRightEar * direction < 0.04 * torsoLength || Math.abs(noseFromLeftEar) < 0.04 * torsoLength ||
      Math.max(Math.abs(noseFromLeftEar), Math.abs(noseFromRightEar)) < 0.10 * torsoLength ||
      breadth > 0.62 * torsoLength) return null;
  return {xy, down, across, torsoLength, direction};
}

function projectedHip(points, width, height, limb) {
  const [otherShoulder, shoulder, hip, knee] = chains[limb];
  if (!visible(points[knee])) return null;
  const view = sideView(points, width, height, otherShoulder, shoulder, limb === 'leftHip' ? 24 : 23, hip);
  if (!view) return null;
  const {xy, down, across, torsoLength, direction} = view;
  const thigh = between(xy(hip), xy(knee));
  if (Math.hypot(...thigh) < 0.5 * torsoLength) return null;
  const along = dot(thigh, down) / torsoLength;
  const lift = Math.atan2(direction * dot(thigh, across), along) * 180 / Math.PI;
  return {joints: {[hipJoints[limb]]: boundedAngle(lift, hipLimits)}};
}

function projectedSideLeg(points, width, height, selection, hasDetail) {
  if (!points || !Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
  const [hipPart, kneePart, footPart] = sideLegs[selection];
  const [otherShoulder, shoulder, hip, knee] = chains[hipPart];
  const [, ankle, heel, toe] = chains[footPart];
  const view = sideView(points, width, height, otherShoulder, shoulder, hip === 23 ? 24 : 23, hip);
  if (!view || !visible(points[knee])) return null;
  const {xy, down, torsoLength, direction} = view;
  const thigh = between(xy(hip), xy(knee));
  if (Math.hypot(...thigh) < 0.5 * torsoLength) return null;
  let kneeBend, ankleBend;
  if (visible(points[ankle])) {
    const shin = between(xy(knee), xy(ankle));
    if (Math.hypot(...shin) >= 0.5 * torsoLength) {
      const kneeTurn = signedTurn(thigh, shin, direction);
      if (kneeTurn <= 15 && hasDetail(kneePart)) {
        kneeBend = boundedAngle(kneeTurn, [-135, 0]);
      }
      if (visible(points[heel]) && visible(points[toe])) {
        const foot = between(xy(heel), xy(toe));
        if (Math.hypot(...foot) >= 0.18 * torsoLength && hasDetail(footPart)) {
          // When the shin is vertical, a forward-pointing foot is 90 degrees from it.
          const turn = signedTurn(shin, foot, direction);
          ankleBend = boundedAngle((turn + 450) % 360 - 180, ankleLimits);
        }
      }
    }
  }
  const joints = {};
  // A visible shin supports the knee identity even when the middle of the
  // thigh has no texture. The hip and knee patches must still show detail.
  if (hasDetail(hipPart, kneeBend !== undefined)) {
    joints[hipJoints[hipPart]] = boundedAngle(signedTurn(down, thigh, direction), hipLimits);
  }
  if (kneeBend !== undefined) joints[kneeJoints[kneePart][0]] = kneeBend;
  if (ankleBend !== undefined) joints[ankleJoints[footPart]] = ankleBend;
  return Object.keys(joints).length ? {joints} : null;
}

function projectedSideArm(points, width, height, limb) {
  const left = limb === 'leftArm';
  const [otherShoulder, shoulder, elbow, wrist] = chains[limb];
  if (![elbow, wrist].every(index => visible(points[index]))) return null;
  const view = sideView(points, width, height, otherShoulder, shoulder, left ? 24 : 23, left ? 23 : 24);
  if (!view) return null;
  const {xy, down, across, torsoLength, direction} = view;
  const upper = between(xy(shoulder), xy(elbow));
  const fore = between(xy(elbow), xy(wrist));
  const upperLength = Math.hypot(...upper), foreLength = Math.hypot(...fore);
  if (Math.min(upperLength, foreLength) < 0.25 * torsoLength) return null;
  const cosine = dot(upper, fore) / (upperLength * foreLength);
  const elbowDeg = Math.min(145, Math.acos(Math.min(1, Math.max(-1, cosine))) * 180 / Math.PI);
  if (!left) {
    const forward = sideArmAngle(direction * dot(upper, across), dot(upper, down) / torsoLength);
    return {joints: {r_shoulder_abd: 0, r_shoulder_flex: forward,
      r_elbow_flex: elbowDeg}};
  }
  const reach = between(xy(shoulder), xy(wrist));
  if (Math.hypot(...reach) < 0.025 * Math.min(width, height)) return null;
  const bearing = vector => {
    const length = Math.hypot(...vector);
    return [0, -dot(vector, down) / (length * torsoLength), -direction * dot(vector, across) / length];
  };
  return {leftArm: {bearing: bearing(reach), upper: bearing(upper), elbowDeg}};
}

export function poseForLimb(points, width, height, limb) {
  const sideArm = Object.hasOwn(sideArmParts, limb) ? sideArmParts[limb] : null;
  const chain = chains[sideArm ?? limb];
  if (!points || !Array.isArray(chain) || !Number.isFinite(width) || !Number.isFinite(height) ||
      width <= 0 || height <= 0) return null;
  if (Object.hasOwn(hipJoints, limb)) return projectedHip(points, width, height, limb);
  if (sideArm) return projectedSideArm(points, width, height, sideArm);
  const markers = chain.map(index => points[index]);
  if (!markers.every(visible)) return null;
  const [opposite, root, middle, end] = markers.map(p => [p.x * width, p.y * height]);
  const across = between(opposite, root), upper = between(root, middle), lower = between(middle, end);
  const minLength = Math.min(width, height) * 0.025;
  const left = limb === 'leftArm' || limb === 'leftLeg';
  // Reject reversed or edge-on shoulders/hips and collapsed projected segments.
  if ((left ? across[0] : -across[0]) < minLength ||
      Math.hypot(...upper) < minLength || Math.hypot(...lower) < minLength) return null;
  const cosine = dot(upper, lower) / (Math.hypot(...upper) * Math.hypot(...lower));
  const bend = Math.acos(Math.min(1, Math.max(-1, cosine))) * 180 / Math.PI;
  if (limb === 'leftLeg' || limb === 'rightLeg') {
    if (![points[11], points[12]].every(visible)) return null;
    const shoulderX = (points[11].x + points[12].x) * width / 2;
    const shoulderY = (points[11].y + points[12].y) * height / 2;
    const torso = Math.hypot(shoulderX - (opposite[0] + root[0]) / 2, shoulderY - (opposite[1] + root[1]) / 2);
    // Strong foreshortening or a concealed ankle can collapse the projected
    // thigh or shin. A knee bend needs both links to be readable in the picture.
    if (torso <= Math.hypot(...across) || Math.min(Math.hypot(...upper), Math.hypot(...lower)) < 0.5 * torso) return null;
    // This rig stores flexion as negative knee extension. The hip remains game-controlled.
    return {joints: {[left ? 'knee_ext_L' : 'knee_ext_R']: -Math.min(135, bend) || 0}};
  }
  // Shoulder line defines the sideways axis and its downward perpendicular on each frame.
  const down = left ? [-across[1], across[0]] : [across[1], -across[0]];
  const abduction = Math.atan2(dot(upper, across), dot(upper, down)) * 180 / Math.PI;
  if (abduction < -15 && abduction > -160) return null; // folded across the torso
  if (!left) {
    return {joints: {r_shoulder_abd: Math.max(0, abduction <= -160 ? 180 : abduction),
      r_shoulder_flex: 0, r_elbow_flex: Math.min(145, bend)}};
  }
  // The left arm is the game's separately rigged reaching hand. Supply a wrist
  // bearing and an elbow bend in its chest frame. Zero depth chooses the avatar's
  // lateral plane; it is a drawing convention, never a camera measurement.
  const wrist = between(root, end);
  if (Math.hypot(...wrist) < minLength) return null;
  function chestDirection(v) {
    const scale = Math.hypot(...across) * Math.hypot(...v);
    return [-dot(v, across) / scale, -dot(v, down) / scale, 0];
  }
  return {leftArm: {bearing: chestDirection(wrist), upper: chestDirection(upper), elbowDeg: Math.min(145, bend)}};
}

// When the detector fits both shins to nearly the same line, a visible shoe
// cannot tell which knee it belongs to. Measure separation in image pixels
// relative to the shorter shin, so moving closer to the lens changes neither test.
export function shinsOverlap(points, width, height) {
  const shins = [25, 26, 27, 28].map(index => points?.[index]);
  if (!shins.every(visible)) return false;
  const distance = (a, b) => Math.hypot((a.x - b.x) * width, (a.y - b.y) * height);
  const [leftKnee, rightKnee, leftAnkle, rightAnkle] = shins;
  const separation = Math.min(distance(leftKnee, leftAnkle), distance(rightKnee, rightAnkle)) / 4;
  return distance(leftKnee, rightKnee) < separation && distance(leftAnkle, rightAnkle) < separation;
}

// Build a fresh packet from just the limbs visible in this frame.
export function poseForSelection(points, width, height, selection, hasDetail) {
  function read(limb) {
    const result = poseForLimb(points, width, height, limb);
    return result && hasDetail(Object.hasOwn(sideArmParts, limb) ? sideArmParts[limb] : limb) ? result : null;
  }
  if (Object.hasOwn(sideLegs, selection)) {
    const leg = projectedSideLeg(points, width, height, selection, hasDetail);
    if (!Object.hasOwn(sideArmParts, selection)) return leg;
    const arm = read(selection);
    if (arm && leg) return {...arm, joints: {...arm.joints, ...leg.joints}};
    return arm ?? leg;
  }
  const arms = selection === 'bothArms' || selection === 'armsAndKnees';
  const knees = selection === 'bothKnees' || selection === 'armsAndKnees';
  if (!arms && !knees) return read(selection);
  const leftArm = arms ? read('leftArm')?.leftArm : null;
  const joints = arms ? {...read('rightArm')?.joints} : {};
  if (knees && !shinsOverlap(points, width, height)) {
    Object.assign(joints, read('leftLeg')?.joints, read('rightLeg')?.joints);
  }
  const pose = {};
  if (leftArm) pose.leftArm = leftArm;
  if (Object.keys(joints).length) pose.joints = joints;
  return pose.leftArm || pose.joints ? pose : null;
}

// Keep two coordinates per tracked wrist. The source bitmap is unmirrored.
// A frame-height is isotropic in image pixels even when the video is not square.
export function observedWrists(points, width, height, pose) {
  const tracks = {};
  for (const [side, tracked, shoulder, wrist, sign] of [
    ['leftArm', pose?.leftArm, 11, 15, 1],
    ['rightArm', Number.isFinite(pose?.joints?.r_elbow_flex), 12, 16, -1]
  ]) {
    const a = points?.[shoulder], b = points?.[wrist];
    if (tracked && visible(a) && visible(b) && width > 0 && height > 0) {
      tracks[side] = [sign * (b.x - a.x) * width / height, a.y - b.y];
    }
  }
  return tracks;
}

// Unmirrored image coordinates in units of frame height, with Y increasing down.
// Admit only the selected arms that passed the detector and image-detail gates.
export function observedArmGeometry(points, width, height, pose) {
  if (!(width > 0) || !(height > 0)) return;
  const ratio = width / height;
  if (!(ratio > 0) || !Number.isFinite(ratio) || ![11, 12].every(i => visible(points?.[i]))) return;
  const xy = i => [points[i].x * ratio, points[i].y];
  const geometry = {aspect: ratio, shoulders: {leftArm: xy(11), rightArm: xy(12)}};
  if (pose?.leftArm && [15, 13].every(i => visible(points[i]))) geometry.leftArm = [xy(15), xy(13)];
  if (Number.isFinite(pose?.joints?.r_elbow_flex) && [16, 14].every(i => visible(points[i])))
    geometry.rightArm = [xy(16), xy(14)];
  if (geometry.leftArm || geometry.rightArm) return geometry;
}
