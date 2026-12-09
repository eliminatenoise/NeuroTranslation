import * as THREE from './take-three.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {fitHandAt, ELBOW_MAX_DEG} from './ns-arm.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {boneInputs, compartmentDirections, SEGMENT_OF} from './ns-assets.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {bulkArmAssets} from './ns-body.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {bodyToWorldMatrix, identity, reject, transformPoint} from './ns-math.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {deriveRig, forwardKinematics, segmentBoxes} from './ns-rig.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {leftHandTargets} from './hand-pose.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {anatomyMesh, fetchAnatomy, fetchAnatomyPack} from './take-pose-assets.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {digitBends, DIGIT_ANGLES, leftArmDirections} from './take-pose.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';

export async function leftArmAssets(signal) {
  const [manifest,pack] = await Promise.all([
    fetchAnatomy(new URL('./take-arm-manifest.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomyPack(new URL('./take-arm.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.nspack', import.meta.url), signal)
  ]);
  const entries = new Map(manifest.assets.filter(asset => Object.hasOwn(SEGMENT_OF,asset.element_id))
    .map(asset => [asset.element_id,{entry:asset,mesh:anatomyMesh(pack,asset)}]));
  const {arm} = bulkArmAssets(entries,id => SEGMENT_OF[id]);
  const {boneMeshes,metacarpals} = boneInputs(arm);
  const {palmar,anteriorUpper} = compartmentDirections(arm);
  const rig = deriveRig(boneMeshes,{metacarpals,palmar,anteriorUpper,palmarSource:'palm_plane'});
  const boxes = segmentBoxes(rig,boneMeshes);
  const base = bodyToWorldMatrix([0,0,0]);
  const inverse = new THREE.Matrix4().fromArray(base).invert();
  const shoulderCam = transformPoint(base,rig.pivots.shoulder);
  const bodyToCamera = identity();
  const bones = Array.from(arm, ([id,{mesh}]) => ({...SEGMENT_OF[id],mesh})).filter(bone => bone.kind === 'bone');
  const rad = Math.PI / 180;

  return {
    bones, focus:rig.pivots.shoulder,
    frame(angles) {
      const notes = [], limits = [], joints = {};
      for (const joint of DIGIT_ANGLES) {
        const id = 'left-'+joint, value = angles[id];
        if (!Number.isFinite(value)) continue;
        const [lo,hi] = leftHandTargets[joint];
        const applied = Math.max(lo,Math.min(hi,value));
        joints[joint] = applied;
        if (applied !== value) limits.push({id,applied});
      }
      const directions = leftArmDirections(angles);
      const elbow = angles['left-elbow'];
      const hasElbow = Number.isFinite(elbow);
      const hasArm = hasElbow && Boolean(directions);
      const hasFingers = Object.keys(joints).length > 0;
      if (!hasElbow && !hasFingers) return {limits,notes};
      let matrices, appliedElbow;
      if (hasArm) {
        const {bearing,upper} = directions;
        // Only directions were saved. Use the reference rig and the game's reach solver to place the arm.
        const reach = bearing.map(value => value * (rig.upperLength + rig.foreLength) / 1000);
        const side = reject(upper,bearing), length = Math.hypot(...side);
        const fit = fitHandAt(rig,boxes, {
          handBodyM:reach, elbowFlexDeg:elbow, joints,
          elbowSideBodyM:length > 0.12 ? side.map(value => value/length) : null
        }, {aspect:1,fovYDeg:50}, {bodyToCamera,shoulderCam});
        matrices = fit.solution.matrices;
        appliedElbow = fit.solution.elbowFlexRad / rad;
        if (fit.clamped.shoulder || !fit.solution.reachable) {
          notes.push('The reference rig limits this reach.');
        }
      } else {
        appliedElbow = hasElbow ? Math.max(0,Math.min(ELBOW_MAX_DEG,elbow)) : 0;
        matrices = forwardKinematics(rig,{shoulderMatrix:base,elbowFlexRad:appliedElbow*rad,joints});
        notes.push('The shoulder is shown in a reference position.');
      }
      if (hasElbow && Math.abs(elbow-appliedElbow) >= 0.005) limits.push({id:'left-elbow',applied:appliedElbow});
      const matrix = new THREE.Matrix4();
      return {
        limits,notes,
        matrixFor(segment) { return matrix.fromArray(matrices.get(segment)).premultiply(inverse).elements; },
        posed(segment) {
          if (segment === 'upperarm') return hasArm;
          if (segment === 'forearm' || segment === 'ulna') return hasElbow;
          const bends = digitBends(segment);
          return bends.length > 0 && bends.every(id => Object.hasOwn(joints,id));
        }
      };
    }
  };
}
