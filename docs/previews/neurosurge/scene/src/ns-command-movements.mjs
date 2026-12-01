import { combinedMovementIssue } from './ns-actions.mjs';

// Each phrase addresses one existing movement on the virtual body. Never discard
// negative words, multiple actions or the arm/leg side to force a match.
export function normalize(phrase) {
  return phrase.toLowerCase().trim().replace(/[.!?]+$/, '').replace(/^please\s+/, '')
    .replace(/\b(?:my|your|the)\s+(?=left\b|right\b)/g, '').replace(/\s+/g, ' ')
    .replace(/\btowards? (?:my |your |the )?(thumb|little finger|pinky)\b/g,
      (_, finger) => 'toward the ' + (finger === 'pinky' ? 'little finger' : finger));
}

const movementPhrases = [
  ['elbow', ['bend', 'flex'], 'elbow_flexion', 'lh_r_elbow_flex', 'flexion'],
  ['elbow', ['straighten', 'extend'], 'elbow_extension', 'lh_r_elbow_extend', 'extension'],
  ['forearm', ['pronate'], 'pronation', 'lh_r_pronate', 'pronation'],
  ['forearm', ['supinate'], 'supination', 'lh_r_supinate', 'supination'],
  ['wrist', ['bend', 'flex'], 'wrist_flexion', 'lh_r_wrist_flex'],
  ['wrist', ['straighten', 'extend'], 'wrist_extension', 'lh_r_wrist_ext'],
  ['wrist toward the thumb', ['bend', 'tilt'], 'wrist_radial_deviation', 'lh_r_wrist_radial'],
  ['wrist toward the little finger', ['bend', 'tilt'], 'wrist_ulnar_deviation', 'lh_r_wrist_ulnar'],
  ['knee', ['bend', 'flex'], 'rh_knee_flex', 'lh_knee_flex'],
  ['knee', ['straighten', 'extend'], 'rh_knee_extend', 'lh_knee_extend'],
  ['foot up', ['pull'], 'rh_ankle_dorsiflex', 'lh_ankle_dorsiflex'],
  ['foot down', ['point'], 'rh_ankle_plantarflex', 'lh_ankle_plantarflex'],
  ['sole inward', ['turn'], 'rh_ankle_invert', 'lh_ankle_invert'],
  ['sole outward', ['turn'], 'rh_ankle_evert', 'lh_ankle_evert'],
  ['big toe', ['curl', 'bend'], 'rh_big_toe_curl', 'lh_big_toe_curl'],
  ['big toe', ['lift', 'raise'], 'rh_big_toe_lift', 'lh_big_toe_lift'],
  ['small toes', ['curl', 'bend'], 'rh_toes_curl', 'lh_toes_curl'],
  ['small toes', ['lift', 'raise'], 'rh_toes_lift', 'lh_toes_lift'],
  ['hand', ['open'], 'open_hand', 'lh_r_open', 'open'],
  ['hand', ['close'], 'grasp_close', 'lh_r_grasp', 'close'],
  ['fist', ['clench'], 'grasp_close', 'lh_r_grasp'],
  ['fingers', ['spread'], 'spread_fingers', 'lh_r_spread'],
  ['index finger', ['bend', 'flex'], 'index_flexion', 'lh_r_index_flex'],
  ['index finger', ['straighten', 'extend'], 'index_extension', 'lh_r_index_extend'],
  ['middle finger', ['bend', 'flex'], 'middle_flexion', 'lh_r_middle_flex'],
  ['middle finger', ['straighten', 'extend'], 'middle_extension', 'lh_r_middle_extend'],
  ['ring finger', ['bend', 'flex'], 'ring_flexion', 'lh_r_ring_flex'],
  ['ring finger', ['straighten', 'extend'], 'ring_extension', 'lh_r_ring_extend'],
  ['little finger', ['bend', 'flex'], 'little_flexion', 'lh_r_little_flex'],
  ['little finger', ['straighten', 'extend'], 'little_extension', 'lh_r_little_extend'],
  ['thumb', ['bend', 'flex'], 'thumb_mcp_flexion', 'lh_r_thumb_flex'],
  ['thumb', ['straighten', 'extend'], 'thumb_mcp_extension', 'lh_r_thumb_extend'],
  ['arm', ['raise', 'lift'], 'shoulder_flexion', 'lh_r_shoulder_flex'],
  ['arm forward', ['raise', 'lift'], 'shoulder_flexion', 'lh_r_shoulder_flex'],
  ['arm', ['lower'], 'shoulder_extension', 'lh_r_shoulder_extend'],
  ['arm down and back', ['swing', 'move'], 'shoulder_extension', 'lh_r_shoulder_extend'],
  ['arm out to the side', ['swing', 'move'], 'shoulder_abduction', 'lh_r_shoulder_abd'],
  ['arm in', ['swing', 'bring'], 'shoulder_adduction', 'lh_r_shoulder_add'],
  ['shoulder', ['flex'], 'shoulder_flexion', 'lh_r_shoulder_flex'],
  ['shoulder', ['extend'], 'shoulder_extension', 'lh_r_shoulder_extend'],
  ['thigh', ['lift', 'raise'], 'rh_hip_flex', 'lh_hip_flex'],
  ['leg forward', ['raise', 'lift'], 'rh_hip_flex', 'lh_hip_flex'],
  ['thigh', ['lower'], 'rh_hip_extend', 'lh_hip_extend'],
  ['thigh down and back', ['swing', 'move'], 'rh_hip_extend', 'lh_hip_extend'],
  ['thigh out', ['swing', 'move'], 'rh_hip_abduct', 'lh_hip_abduct'],
  ['thigh in', ['swing', 'bring'], 'rh_hip_adduct', 'lh_hip_adduct'],
  ['thigh outward', ['turn'], 'rh_hip_turn_out', 'lh_hip_turn_out'],
  ['thigh inward', ['turn'], 'rh_hip_turn_in', 'lh_hip_turn_in'],
  ['hip', ['flex'], 'rh_hip_flex', 'lh_hip_flex'],
  ['hip', ['extend'], 'rh_hip_extend', 'lh_hip_extend'],
];
const pairedParts = [
  ['index finger', 'index fingers'], ['middle finger', 'middle fingers'],
  ['ring finger', 'ring fingers'], ['little finger', 'little fingers'], ['big toe', 'big toes'],
  ['elbow', 'elbows'], ['forearm', 'forearms'], ['wrist', 'wrists'], ['knee', 'knees'],
  ['foot', 'feet'], ['sole', 'soles'], ['hand', 'hands'], ['fist', 'fists'], ['thumb', 'thumbs'],
  ['arm', 'arms'], ['shoulder', 'shoulders'], ['thigh', 'thighs'], ['leg', 'legs'],
  ['hip', 'hips'], ['palm', 'palms'],
];
const phrases = new Map();
const phrasesMissingSide = new Map();
const pairedPhrases = new Map();
function addSidedPhrase(prefix, suffix, left, right) {
  const choices = [`${prefix}left ${suffix}`, `${prefix}right ${suffix}`];
  phrases.set(choices[0], left);
  phrases.set(choices[1], right);
  const pair = pairedParts.find(([part]) => suffix === part || suffix.startsWith(part + ' '));
  for (const determiner of ['', 'my ', 'your ', 'the ']) {
    phrasesMissingSide.set(prefix + determiner + suffix, choices);
    if (pair) {
      const [singular, plural] = pair;
      pairedPhrases.set(prefix + 'both ' + determiner + plural + suffix.slice(singular.length), choices);
    }
  }
}

for (const [part, verbs, left, right, cue] of movementPhrases) {
  if (cue) addSidedPhrase('', part + ' ' + cue, left, right);
  if (part === 'forearm') addSidedPhrase('turn ', 'palm ' + (cue === 'pronation' ? 'down' : 'up'), left, right);
  for (const verb of verbs) addSidedPhrase(verb + ' ', part, left, right);
}
addSidedPhrase('make a fist with ', 'hand', 'grasp_close', 'lh_r_grasp');
phrasesMissingSide.set('make a fist', ['clench left fist', 'clench right fist']);
addSidedPhrase('', 'wrist radial deviation', 'wrist_radial_deviation', 'lh_r_wrist_radial');
addSidedPhrase('', 'wrist ulnar deviation', 'wrist_ulnar_deviation', 'lh_r_wrist_ulnar');

export function resolveAction(phrase, bodyMap) {
  if (typeof phrase !== 'string' || phrase.length > 160) return null;
  const id = phrases.get(normalize(phrase));
  if (!id) return null;
  for (const region of bodyMap?.regions || []) {
    const action = region.actions.find(item => item.id === id);
    if (action) {
      const forearm = region.id === 'rh_forearm' || region.id === 'lh_forearm';
      return { type: 'muscle', regionId: region.id, actionId: id, ...(forearm ? { isolateForearm: true } : {}) };
    }
  }
  return null;
}

export function sideCompletions(command, bodyMap) {
  const choices = phrasesMissingSide.get(command);
  return choices?.every(phrase => resolveAction(phrase, bodyMap)) ? choices : null;
}

export const browsableMovements = {
  arm: [['raise', 'arm'], ['lower', 'arm'], ['swing', 'arm out to the side'], ['bend', 'elbow'], ['straighten', 'elbow']],
  hand: [['bend', 'wrist'], ['straighten', 'wrist'], ['turn', 'palm down'], ['open', 'hand'], ['close', 'hand'], ['spread', 'fingers'], ['bend', 'index finger']],
  leg: [['lift', 'thigh'], ['lower', 'thigh'], ['turn', 'thigh outward'], ['bend', 'knee'], ['straighten', 'knee']],
  foot: [['pull', 'foot up'], ['point', 'foot down'], ['turn', 'sole inward'], ['turn', 'sole outward'], ['curl', 'big toe'], ['lift', 'small toes']]
};

const continuingVerbs = {
  bending: 'bend', flexing: 'flex', straightening: 'straighten', extending: 'extend',
  pronating: 'pronate', supinating: 'supinate', opening: 'open', closing: 'close',
  spreading: 'spread', raising: 'raise', lifting: 'lift', lowering: 'lower',
  swinging: 'swing', moving: 'move', bringing: 'bring', turning: 'turn',
  pulling: 'pull', pointing: 'point', curling: 'curl', clenching: 'clench', tilting: 'tilt', making: 'make'
};

// Resolve every movement before resuming play. A step may contain several movements.
export function resolveActionSequence(phrase, bodyMap) {
  if (typeof phrase !== 'string' || (!/\b(?:then|while)\b/i.test(phrase) && !pairedPhrases.has(normalize(phrase)))) return null;
  if (phrase.length > 500) return {error: 'Shorten the instruction to 500 characters.'};
  const clauses = phrase.split(/\s*,?\s*\b(?:and\s+)?then\b\s*/i);
  if (clauses.length > 4) {
    return {error: 'Use up to four steps, joined by “then”.'};
  }
  const steps = [];
  for (const clause of clauses) {
    const parts = clause.split(/\s*,?\s*\bwhile\b\s*/i);
    const actions = parts.flatMap((part, index) => {
      const command = normalize(part);
      const movement = index === 0 ? command : command.replace(/^[a-z]+\b/, verb =>
        Object.hasOwn(continuingVerbs, verb) ? continuingVerbs[verb] : verb
      );
      return (pairedPhrases.get(movement) ?? [movement]).map(text => resolveAction(text, bodyMap));
    });
    if (actions.some(action => action === null)) {
      const subject = clauses.length === 1 ? 'Each movement' : `Each movement in step ${steps.length + 1}`;
      return {error: `${subject} needs a supported action. Specify left, right or both.`};
    }
    const label = normalize(clause);
    if (actions.length === 1) {
      steps.push({action: actions[0], label});
      continue;
    }
    const issue = combinedMovementIssue(actions, id => bodyMap.regions.find(region => region.id === id));
    if (issue === 'overlap') return {error: 'These movements share a joint control. Use “then” to move in order.'};
    if (issue) return {error: 'Choose a different combination or use “then” to move in order.'};
    steps.push({actions, label});
  }
  return {steps};
}
