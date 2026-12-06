import {LIMITS, MOVEMENT_TAKE_PROVENANCE, validatePacket} from './core.f33fabea0ce8db6aea6688bced7c1a1e6f18e2d97ad20dc9eeca31511d615368.mjs';
import {sha256Hex} from './hash.f33fabea0ce8db6aea6688bced7c1a1e6f18e2d97ad20dc9eeca31511d615368.mjs';
import {decodeNamedTake} from './take-file.f33fabea0ce8db6aea6688bced7c1a1e6f18e2d97ad20dc9eeca31511d615368.mjs';

const rigAngles = {
  r_shoulder_abd: 'Right shoulder side lift',
  r_shoulder_flex: 'Right shoulder forward lift',
  r_elbow_flex: 'Right elbow bend',
  hip_flex_L: 'Left hip forward lift',
  hip_flex_R: 'Right hip forward lift',
  hip_abd_L: 'Left hip side lift',
  hip_abd_R: 'Right hip side lift',
  knee_ext_L: 'Left knee rig angle',
  knee_ext_R: 'Right knee rig angle',
  ankle_dorsi_L: 'Left ankle rig angle',
  ankle_dorsi_R: 'Right ankle rig angle',
  r_index_flex: 'Right index rig bend',
  r_middle_flex: 'Right middle finger rig bend',
  r_ring_flex: 'Right ring finger rig bend',
  r_little_flex: 'Right little finger rig bend',
  r_thumb_flex: 'Right thumb rig bend'
};
const digits = {index:'index', middle:'middle finger', ring:'ring finger', little:'little finger', thumb:'thumb'};
const fingerJoints = {mcp:'base', pip:'middle', dip:'tip', ip:'tip'};
const inputLabels = {camera:'Camera tracking', video:'Video tracking', pictures:'Picture tracking'};
const poseFrame = 'NeuroSurge game pose';
const angleMeasurement = 'Estimated game joint angle, in the original sign convention';

function visitFrame(frame, record) {
  const {pose} = frame;
  if (!pose) return;
  for (const [key, label] of Object.entries(rigAngles)) {
    if (Object.hasOwn(pose.joints ?? {}, key)) record(key, label, '°', poseFrame, angleMeasurement, pose.joints[key]);
  }
  if (pose.leftArm) {
    const {elbowDeg, bearing, upper} = pose.leftArm;
    record('left-elbow', 'Left elbow bend', '°', poseFrame, angleMeasurement, elbowDeg);
    for (const [part, direction, description] of [
      ['reach', bearing, 'reach direction'], ['upper', upper, 'upper arm direction']
    ]) {
      for (const [axis, coordinate] of ['X', 'Y', 'Z'].entries()) {
        record(`left-${part}-${coordinate}`, `Left arm ${description} ${coordinate}`, '1', poseFrame,
          'Component of a unit direction in the game pose', direction[axis]);
      }
    }
  }
  for (const side of ['Left', 'Right']) {
    const hand = pose[`${side.toLowerCase()}Hand`];
    for (const [key, value] of Object.entries(hand ?? {})) {
      const [digit, joint] = key.split('_');
      record(`${side.toLowerCase()}-${key}`, `${side} ${digits[digit]} ${fingerJoints[joint]} bend`,
        '°', poseFrame, angleMeasurement, value);
    }
    const wrist = frame.wrists?.[`${side.toLowerCase()}Arm`];
    if (wrist) {
      const frameName = 'Projected shoulder-relative camera view';
      record(`${side.toLowerCase()}-wrist-outward`, `${side} wrist outward offset`, 'frame heights',
        frameName, 'Horizontal offset from the shoulder, positive outward', wrist[0]);
      record(`${side.toLowerCase()}-wrist-up`, `${side} wrist upward offset`, 'frame heights',
        frameName, 'Vertical offset from the shoulder, positive upward', wrist[1]);
    }
  }
}

export function movementTakePacket(text) {
  const {name, take} = decodeNamedTake(text);
  const recordId = `neurosurge-${sha256Hex(text)}`;
  const length = take.frames.length;
  const times = take.frames.map(frame => frame.time / 1000);
  const channels = new Map();
  for (const [index, frame] of take.frames.entries()) {
    visitFrame(frame, (id, label, unit, frame, measurement, value) => {
      if (!channels.has(id)) {
        if ((channels.size + 1) * length > LIMITS.maxRows || channels.size === LIMITS.maxStreams) {
          throw new RangeError('This take has too many samples. Record a shorter take or track fewer limbs.');
        }
        channels.set(id, {id, label, unit, frame, measurement, origin:'inferred', modality:'displacement',
          t:times, values:new Array(length).fill(null)});
      }
      channels.get(id).values[index] = value;
    });
  }
  return validatePacket({
    schemaVersion:1,
    dataset:{
      id:recordId, name, sourceUrl:null, license:'unknown', origin:'inferred', split:'unassigned',
      recordingId:recordId, timebase:`${recordId}-elapsed`, task:`NeuroSurge movement take · ${take.name}`,
      movementTake:{format:MOVEMENT_TAKE_PROVENANCE, source:take.source ?? 'unspecified', durationMilliseconds:take.duration},
      notes:`${inputLabels[take.source] ?? 'Tracking'} estimated the game poses on this take’s own clock.`
    },
    streams:Array.from(channels.values())
  });
}
