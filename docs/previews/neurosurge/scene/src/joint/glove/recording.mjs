import {handPose} from '../fingers/hand.mjs';

const catalogue = new Map();
export function readStudyFile(name) {
  if (!['samples.json', 'measurements.json', 'word-rules.json'].includes(name)) throw Error('Unknown study file.');
  if (!catalogue.has(name)) {
    catalogue.set(name, fetch(new URL(name, import.meta.url)).then(response => {
      if (!response.ok) throw Error('The study data could not be opened.');
      return response.json();
    }).catch(error => {catalogue.delete(name); throw error;}));
  }
  return catalogue.get(name);
}
export const valuesFor = (item, method) => item.physical[method] ?? item.word[method];
export const jointOffsets = [1, 4, 7, 10];
export function mappedHand(angles) {
  if (!Array.isArray(angles) || angles.length !== 12 || !angles.every(Number.isFinite)) throw Error('Expected twelve finite finger angles.');
  return handPose([null, null, null, ...angles], Array(15).fill(0), 'right');
}
export async function selectedCase(id) {
  const data = await readStudyFile('samples.json');
  const row = data.cases.find(c => c.id === id);
  if (!row) throw Error('Choose one of the recorded trials.');
  return row;
}
export function wordForecast(rules, item) {
  const weights = rules.weights[item.cue];
  const output = Array.from({length:3}, () => Array(12).fill(0));
  weights.forEach((w, i) => {
    if (w === 0) return;
    const template = rules.templates[i][item.phase];
    for (let h=0;h<3;h++) for (let j=0;j<12;j++) output[h][j] += w*template[h][j];
  });
  return output;
}
export async function targetForCamera(id, horizon) {
  const row = await selectedCase(id);
  if (![0,1,2].includes(horizon)) throw Error('Choose an available forecast time.');
  const outcome = (await readStudyFile('measurements.json'))[id];
  return {label:row.title, lead:[100,300,600][horizon], target:jointOffsets.map(i => outcome.delta[horizon][i])};
}
export async function gloveTake(request) {
  const row = await selectedCase(request.id);
  const h = request.horizon;
  if (![0,1,2].includes(h)) throw Error('Choose an available forecast time.');
  const lead = [100,300,600][h];
  const issued = row.past.at(-1);
  let frames;
  if (request.method === 'recording') {
    const data = (await readStudyFile('measurements.json'))[row.id];
    frames = data.frames.slice(0, lead/50+1).map((angle,i) => ({time:50*i, pose:mappedHand(angle)}));
  } else {
    const motion = valuesFor(row,request.method)?.[h];
    if (!Array.isArray(motion) || !motion.every(Number.isFinite)) throw Error('Choose a listed forecast.');
    // Only the predicted endpoint is measured against the target. Intermediate frames are display interpolation.
    frames = Array.from({length:lead/50+1},(_,i) => ({
      time:50*i, pose:mappedHand(issued.map((v,j) => v+motion[j]*50*i/lead))
    }));
  }
  const method = request.method === 'recording' ? 'glove replay' : 'forecast animation';
  const name = row.title+' · '+method+' · '+lead+' ms';
  return {label:name, take:{source:'archive', kind:'glove-trajectory', name, limb:'rightHand', frames,
    count:frames.length, counts:[frames.length], duration:lead+50}};
}
