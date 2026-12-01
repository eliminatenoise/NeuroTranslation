/** Derive the lightweight game's kinematic inputs from this release's existing body rig. */
import {readFile, writeFile} from 'node:fs/promises';
import {poseBodySegments} from '../docs/previews/neurosurge/scene/src/ns-body.mjs';

const game = new URL('../docs/previews/neurosurge/', import.meta.url);
const full = JSON.parse(await readFile(new URL('packs/BODY-RIG.json', game))).rig;
const compact = {
  kind: full.kind,
  version: full.version,
  frame: full.frame,
  limits: full.limits,
  pivots: full.pivots,
  segments: Object.fromEntries(Object.entries(full.segments).map(([id, segment]) => {
    const {boneIds, muscleIds, ...joint} = segment;
    return [id, joint];
  })),
};
for (const mix of [0, .25, .5, .75, 1]) {
  const pose = Object.fromEntries(Object.entries(full.limits).map(([key,[low,high]]) => [key,low+(high-low)*mix]));
  const baseline=poseBodySegments(full,pose), result=poseBodySegments(compact,pose);
  for (const [id,matrix] of Object.entries(baseline)) {
    if (!result[id]?.every((value,i)=>value===matrix[i])) throw Error('Compact rig differs for '+id);
  }
}
await writeFile(new URL('mobile/joints.json',game),JSON.stringify(compact)+'\n');
