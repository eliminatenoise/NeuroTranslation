import {practiceTarget as graspCameraTarget, take as graspLoadTake} from './joint/grasp-load/recording.mjs';
import {archivedHand} from './joint/untimed-hand/recording.mjs';
import {gloveTake,targetForCamera} from './joint/glove/recording.mjs';
import {gripRequest,gripTake} from './joint/grips/recording.mjs';
import {fingerRequest,fingerTake} from './joint/fingers/recording.mjs';
import {bindGraspPanel} from './joint/grasp-panel.mjs';
import {parseGoal} from './joint/landmark.mjs';
import {bindGripPreview, gripCommand} from './grip-preview/panel.mjs';
import {bindWristForecast} from './camera/wrist-forecast/panel.mjs';
import {bindReachStudy} from './camera/reach-study/panel.mjs';
import {sideArmParts, sideLegs, trackingChoices} from './camera/limb-pose.mjs';
import {comparisonNames} from './camera/take-comparison.mjs';
import {bindNamedTakes, namedReplayRequest, namedIntervalRequest, resolveTakeInterval, resolveTakeSequence, takeSeconds} from './camera/named-takes.mjs';
import { actionFor } from './word-motion/inference.mjs';
import { bindWordMotion } from './word-motion/player.mjs';
import { isPanelShortcut } from './ns-controls.mjs';
import { combinedMovementIssue } from './ns-actions.mjs';

// Each phrase addresses one existing movement on the virtual body. Never discard
// negative words, multiple actions or the arm/leg side to force a match.
function normalize(phrase) {
  return phrase.toLowerCase().trim().replace(/[.!?]+$/, '').replace(/^please\s+/, '')
    .replace(/\b(?:my|your|the)\s+(?=left\b|right\b)/g, '').replace(/\s+/g, ' ');
}

const walkingInstructions = new Map([
  ['forecast my usual walk', 4],
  ['forecast usual walking', 4],
  ['forecast walking as usual', 4],
  ['forecast as usual', 4],
  ['forecast fast walking without running', 5],
  ['forecast walking fast but not running', 5],
  ['forecast fast but not running', 5]
]);

const movementPhrases = [
  ['elbow', ['bend', 'flex'], 'elbow_flexion', 'lh_r_elbow_flex', 'flexion'],
  ['elbow', ['straighten', 'extend'], 'elbow_extension', 'lh_r_elbow_extend', 'extension'],
  ['forearm', ['pronate'], 'pronation', 'lh_r_pronate', 'pronation'],
  ['forearm', ['supinate'], 'supination', 'lh_r_supinate', 'supination'],
  ['wrist', ['bend', 'flex'], 'wrist_flexion', 'lh_r_wrist_flex'],
  ['wrist', ['straighten', 'extend'], 'wrist_extension', 'lh_r_wrist_ext'],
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
  ['foot', 'feet'], ['sole', 'soles'], ['hand', 'hands'], ['thumb', 'thumbs'],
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

function sideCompletions(command, bodyMap) {
  const choices = phrasesMissingSide.get(command);
  return choices?.every(phrase => resolveAction(phrase, bodyMap)) ? choices : null;
}

const browsableMovements = {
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
  pulling: 'pull', pointing: 'point', curling: 'curl'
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

// These commands open named recordings from the CMU catalogue. They share the
// input box with avatar commands and go to the recording viewer's own clock.
const recordings = new Map([
  ['bend, scoop and lift', '02_06'], ['bend scoop and lift', '02_06'], ['scoop and lift', '02_06'],
  ['forward jump', '13_11'], ['jump forward', '13_11'],
  ['left-foot hop', '132_23'], ['left foot hop', '132_23'], ['hop on left foot', '132_23']
]);

export function resolveReplay(phrase) {
  if (typeof phrase !== 'string' || phrase.length > 160) return null;
  const match = /^replay (?:a |the )?(.+)$/.exec(normalize(phrase));
  return match ? recordings.get(match[1]) || null : null;
}

const wordForms = new Map([
  ['bends', 'bend'], ['bending', 'bend'], ['bent', 'bend'],
  ['scoops', 'scoop'], ['scooping', 'scoop'], ['scooped', 'scoop'],
  ['lifts', 'lift'], ['lifting', 'lift'], ['lifted', 'lift'],
  ['rises', 'rise'], ['rising', 'rise'], ['rose', 'rise'],
  ['jumps', 'jump'], ['jumping', 'jump'], ['jumped', 'jump'],
  ['hops', 'hop'], ['hopping', 'hop'], ['hopped', 'hop'], ['forwards', 'forward']
]);
const linkingWords = new Set(['a', 'an', 'the', 'my', 'your', 'on', 'and', 'then']);
const movements = new Set(['bend', 'scoop', 'lift', 'rise', 'jump', 'hop']);

function catalogueWords(text) {
  return text.toLowerCase().trim().replace(/[.!?]+$/, '')
    .replace(/([a-z])[-,](?=[a-z ]|$)/g, '$1 ')
    .split(/\s+/).filter(word => word && !linkingWords.has(word))
    .map(word => wordForms.get(word) || word);
}

// Match words against a single catalogue label or description. An unfamiliar
// qualifier (e.g. "right", "backwards" or "not") must survive this comparison.
export function findBodyRecordings(phrase, clips) {
  if (typeof phrase !== 'string' || phrase.length > 500) return [];
  if (!phrase.trim()) return clips;
  const description = phrase.trim().replace(/^please\s+/i, '').replace(/^(?:show me|replay)\s+/i, '');
  const words = catalogueWords(description);
  if (!words.length) return [];
  const actions = words.filter(word => movements.has(word));
  return clips.filter(clip => [clip.label, clip.description].some(text => {
    if (typeof text !== 'string') return false;
    const terms = catalogueWords(text);
    if (!words.every(word => terms.includes(word))) return false;
    let index = 0;
    for (const term of terms) if (term === actions[index]) index++;
    return index === actions.length;
  }));
}

import {cueTake,cueHand} from './joint/cues/rehearsal.mjs';
import {archiveTake, replayRequest} from './joint/movement/bends/recorded-motion.mjs';
import {isTouchQuestion} from './joint/touch.mjs';
import {bindLocalVoice} from './ns-local-voice.mjs';

export function bindActionChat({ dialog, trigger, canvas, canOpen, pause, resume, getBodyMap, hasAvatarRig, getLatestTake, replayTake, replayTakes, canReplayArchive, runJointGoal, askTouch, openMovementForecast, openHandCue, openGlovePractice, openPersonalHand, openPointView, latestPersonalReplay, takeRecorderInstruction = 'Press C to open the recorder.' }) {
  const win = dialog.ownerDocument.defaultView;
  const field = dialog.querySelector('input');
  const message = dialog.querySelector('[role=status]');
  const form = dialog.querySelector('form');
  const sidePicker = form.querySelector('[data-command-sides]');
  const movementPicker = form.querySelector('[data-movement-picker]');
  const results = dialog.querySelector('[data-body-results]');
  const speak = dialog.querySelector('[data-speak]');
  const close = dialog.querySelector('[data-close]');
  const localGoalHelp = 'Open the NeuroTranslate launcher to check a movement goal.';
  const localTouchHelp = 'This forecast uses the local fingertip touch launcher. Open that launcher to run it.';
  for (const tip of dialog.querySelectorAll('[data-checkpoint-required]')) tip.hidden = !runJointGoal;
  const localModelLink = dialog.querySelector('[data-start-local-model]');
  if (localModelLink) localModelLink.hidden = Boolean(askTouch);
  const named = bindNamedTakes(dialog.querySelector('[data-named-takes]'), getLatestTake);
  let lastVirtualSteps = null;
  let manifestRequest;
  let searchVersion = 0;
  const generated = bindWordMotion(dialog.querySelector('[data-word-motion]'), () => dismiss());

  async function playArchive(request, reply) {
    clearSearch();
    stopVoice();
    const version = searchVersion;
    try {
      if (canReplayArchive && !canReplayArchive()) throw new Error('Stop the current camera or replay before playing an archive.');
      if(request.kind==='glove-practice'||request.kind==='grasp-load-practice'){
        if(!openGlovePractice)throw Error('The camera comparison is unavailable in this build.');
        const target=request.kind==='grasp-load-practice'?await graspCameraTarget(request):await targetForCamera(request.id,request.horizon);
        if(!dialog.open||version!==searchVersion)return;
        if(canReplayArchive&&!canReplayArchive())throw Error('Finish the current recording or replay first.');
        dismiss(()=>openGlovePractice(target));return;
      }
      if(request.kind==='cue-practice'){
        if(!openHandCue)throw Error('Hand cue practice is unavailable in this build.');
        const side=await cueHand(request);
        if(!dialog.open || version!==searchVersion)return;
        if(canReplayArchive && !canReplayArchive())throw Error('Finish the current recording or replay first.');
        dismiss(()=>openHandCue(side));return;
      }
      const openTake = {'grasp-load-replay':graspLoadTake,'continuous-hand':archivedHand,'glove-trajectory':gloveTake,'recorded-grip':gripTake,'recorded-fingers':fingerTake,'movement-cue':cueTake,'estimated-movement-cue':cueTake}[request.kind] ?? archiveTake;
      const {take, label} = await openTake(request);
      if (!dialog.open || version !== searchVersion) return;
      if (canReplayArchive && !canReplayArchive()) throw new Error('The recorder is busy. Stop it before playing an archive.');
      dismiss(() => replayTake(take, label));
    } catch (error) {
      if (version !== searchVersion || !dialog.open) return;
      message.textContent = error.message;
      if (reply) reply(error.message);
      else field.focus();
    }
  }
  const graspStudy = bindGraspPanel(dialog, () => dismiss(), playArchive);
  const reachStudy = bindReachStudy(dialog.querySelector('[data-reach-study]'), getLatestTake, () => dismiss(), takeRecorderInstruction);

  const gripPanel = dialog.querySelector('[data-grip-preview]');
  const grip = bindGripPreview(gripPanel, () => dismiss());
  const wristPanel = dialog.querySelector('[data-wrist-forecast]');
  const wristForecast = bindWristForecast(wristPanel, getLatestTake, () => dismiss(), takeRecorderInstruction);

  function clearSearch() {
    searchVersion++;
    if (sidePicker) sidePicker.hidden = true;
    results.replaceChildren();
    results.hidden = true;
  }

  async function findRecordings(browse) {
    clearSearch();
    const version = searchVersion;
    const words = field.value;
    if (!browse && !words.trim()) {
      message.textContent = 'Type a movement, or choose Find body recording to browse the catalogue.';
      return;
    }
    message.textContent = 'Checking the recording catalogue…';
    try {
      manifestRequest ??= import('./activity/spatial-recording.mjs').then(module => module.readManifest())
        .catch(error => { manifestRequest = null; throw error; });
      const manifest = await manifestRequest;
      if (version !== searchVersion || !dialog.open) return;
      const matches = findBodyRecordings(words, manifest.clips);
      if (!matches.length) {
        message.textContent = browse
          ? 'No matching whole-body recording. Clear the words and choose Find body recording to see all the titles.'
          : 'Try one movement with a side, such as “Bend my right knee”. No whole-body recording matches these words. For the printer task, choose Find hand recording.';
        field.focus();
        return;
      }
      for (const clip of matches) {
        const button = dialog.ownerDocument.createElement('button');
        button.type = 'button';
        button.textContent = clip.label;
        button.dataset.clipId = clip.id;
        results.append(button);
      }
      message.textContent = 'Choose a lab recording to see the tracked body markers.';
      results.hidden = false;
      results.firstElementChild.focus();
    } catch {
      if (version === searchVersion && dialog.open)
        message.textContent = 'The recording catalogue could not open. Choose Find body recording to retry.';
    }
  }

  const voice = bindLocalVoice({
    dialog, field, button:speak, help:dialog.querySelector('[data-voice-help]'), status:message,
    onListen:clearSearch,
    onTranscript(transcript) {
      clearSearch();
      field.value = transcript;
    },
  });
  const stopVoice = voice.stop;

  function open() {
    if (dialog.open || !canOpen()) return;
    pause();
    named.reset();
    if (movementPicker) {
      movementPicker.open = false;
      renderMovementChoices();
    }
    dialog.showModal();
    clearSearch();
    field.value = '';
    message.textContent = '';
    voice.open();
    field.focus();
  }

  function dismiss(action = null, returnToGame = true) {
    if (!dialog.open) return;
    voice.close();
    clearSearch();
    dialog.close();
    generated.reset();
    reachStudy.reset();
    graspStudy.reset();
    wristForecast.reset();
    if (!gripPanel.hidden) grip.reset();
    field.value = '';
    message.textContent = '';
    form.hidden = false;
    dialog.setAttribute('aria-labelledby', 'ns-chat-label');
    dialog.setAttribute('aria-describedby', 'ns-chat-help');
    if (returnToGame) {
      canvas.focus({ preventScroll: true });
      resume(action);
    }
  }

  function openPanel(eventType, options) {
    dismiss(() => dialog.ownerDocument.dispatchEvent(new win.CustomEvent(eventType, options)));
  }

  function shortcut(event) {
    if (event.isComposing) return;
    if (dialog.open) {
      if (event.key === 'Escape') {
        event.preventDefault();
        event.stopImmediatePropagation();
        dismiss();
      }
      return;
    }
    if (!isPanelShortcut(event, 'KeyF') || !canOpen()) return;
    event.preventDefault();
    open();
  }

  function submitVirtual(intent) {
    if (!hasAvatarRig()) {
      message.textContent = 'Wait for the avatar to finish loading.';
      field.focus();
      return;
    }
    // Remember only parsed muscle events and their grouping. Step labels can contain the player's words.
    lastVirtualSteps = intent.type === 'muscle'
      ? [[intent]]
      : intent.steps.map(step => step.actions ?? [step.action]);
    dismiss(intent);
  }

  function repeatVirtual() {
    clearSearch();
    if (!lastVirtualSteps) {
      message.textContent = 'Try a movement first, such as “bend my right knee”. Then you can repeat it.';
      field.focus();
      return;
    }
    const bodyMap = getBodyMap();
    const regionFor = id => bodyMap?.regions?.find(region => region.id === id);
    const steps = [];
    for (const movements of lastVirtualSteps) {
      const actions = movements.map(move => regionFor(move.regionId)?.actions?.find(action => action.id === move.actionId));
      if (actions.some(action => !action) || (movements.length > 1 && combinedMovementIssue(movements, regionFor))) {
        message.textContent = 'The current body cannot repeat that movement. Enter another movement.';
        field.focus();
        return;
      }
      const label = actions.map(action => action.plainLabel || action.label).join(' + ');
      steps.push(movements.length === 1 ? {action: movements[0], label} : {actions: movements, label});
    }
    submitVirtual(steps.length === 1 && steps[0].action ? steps[0].action : {type: 'sequence', steps});
  }

  function submit(event) {
    event.preventDefault();
    const direct = !event.submitter || event.submitter === form.querySelector('button[type=submit]');
    const text = direct ? normalize(field.value) : '';
    if (text === 'repeat last virtual command') {
      repeatVirtual();
      return;
    }
    if(event.submitter?.hasAttribute('data-screen-target')||['touch a screen target','press a virtual pad','practise a screen target'].includes(text)){
      if(openPointView)dismiss(()=>openPointView('target'));
      else message.textContent='Point tracking is unavailable in this edition.';
      return;
    }
    if(event.submitter?.hasAttribute('data-pressure-pad')||['compare pad pressure','open the pressure pad study'].includes(text)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('pressurePad');return;
    }
    if(event.submitter?.hasAttribute('data-follow-image-point')||['follow an image point','track a point in the video','replay my point trace'].includes(text)){
      if(openPointView)dismiss(()=>openPointView(text==='replay my point trace'));
      else message.textContent='Point tracking is unavailable in this edition.';
      return;
    }
    if(event.submitter?.hasAttribute('data-camera-contact')||['compare camera and touch','open the camera and touch study'].includes(text)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('cameraContact');return;
    }
    const capture = /^(?:forecast|predict) (?:my )?(left hand|right hand|both hands)(?: movement)?$/.exec(text);
    const returned = /^replay (?:my )?(left|right) (?:finger|hand) (forecast|movement)$/.exec(text);
    if (capture || returned || event.submitter?.hasAttribute('data-forecast-hand')) {
      if (canReplayArchive && !canReplayArchive()) {
        message.textContent='Finish the current recording or replay first.';return;
      }
      if (returned) {
        try {
          const saved=latestPersonalReplay?.(returned[1]+'Hand',returned[2]==='forecast'?'forecast':'measurement');
          if (!saved) throw Error('Complete a hand forecast and stop the recording first.');
          dismiss(()=>replayTake(saved.take,saved.label));
        } catch (error) {message.textContent=error.message;field.focus();}
      } else {
        const side={'left hand':'leftHand','right hand':'rightHand','both hands':'bothHands'}[capture?.[1]??'right hand'];
        if(openPersonalHand)dismiss(()=>openPersonalHand(side));
        else message.textContent='Hand tracking is unavailable in this build.';
      }
      return;
    }
    const graspCases={'compare grasp loads':null,'show the full bottle grasp':'case-1',
      'show the half-full bottle grasp':'case-2','show the soft ellipsoid grasp':'case-4',
      'show left hand grasp':'case-6','show the left hand grasp':'case-6'};
    if(event.submitter?.hasAttribute('data-grasp-load')||Object.hasOwn(graspCases,text)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('graspLoad',graspCases[text]??null);return;
    }
    if (event.submitter?.hasAttribute('data-continuous-hand') || ['compare continuous hand forecasts','compare finger movement and force'].includes(text)) {
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('continuousHand');return;
    }
    if (event.submitter?.hasAttribute('data-find-body')) {
      findRecordings(true);
      return;
    }
    if (event.submitter?.hasAttribute('data-find-hand')) {
      const text = field.value.trim();
      openPanel('ns-open-hand-search', {bubbles:true, detail:{text}});
      return;
    }
    if (!event.submitter || event.submitter === form.querySelector('button[type=submit]')) {
      const words = field.value;
      const command = normalize(words);
      const archive = fingerRequest(command) || gripRequest(command) || replayRequest(command);
      if (archive) {
        playArchive(archive);
        return;
      }
      if (openMovementForecast && /^forecast (?:movement )?in (?:3d|three dimensions)$/u.test(normalize(words))) {
        dismiss(()=>openMovementForecast(true));
        return;
      }
      if (openMovementForecast && /^forecast (?:a )?tracked point$/u.test(normalize(words))) {
        dismiss(openMovementForecast);
        return;
      }
      if (isTouchQuestion(words)) {
        if (askTouch) dismiss(() => askTouch(words));
        else { message.textContent = localTouchHelp; field.focus(); }
        return;
      }
      const goal = parseGoal(words);
      if (goal) {
        if (runJointGoal) dismiss(() => runJointGoal(goal, words));
        else { message.textContent = localGoalHelp; field.focus(); }
        return;
      }
    }
    const fingerCommand=normalize(field.value);
    if(event.submitter?.hasAttribute('data-glove-trajectories')||['compare glove movement','compare hand instructions','compare muscle and glove','show glove forecasts'].includes(fingerCommand)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('glove');return;
    }
    if(event.submitter?.hasAttribute('data-motor-cues') || ['compare movement cues','show movement cues','show scalp signals','show motor cues'].includes(fingerCommand)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('cues');return;
    }
    if(event.submitter?.hasAttribute('data-limb-paths') || ['compare limb paths','show wrist paths','show ankle paths','compare wrist and ankle paths'].includes(fingerCommand)){
      clearSearch();stopVoice();form.hidden=true;graspStudy.open('paths');return;
    }
    const partialFingers=['compare missing fingers','show partial finger forecasts'].includes(fingerCommand);
    const fingerRanges=event.submitter?.hasAttribute('data-finger-ranges') || ['compare hand ranges','compare finger ranges','show hand forecast ranges'].includes(fingerCommand);
    if (fingerRanges || partialFingers || event.submitter?.hasAttribute('data-finger-forecasts') || ['show finger forecasts','compare finger motion'].includes(fingerCommand)) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open(fingerRanges?'fingerRanges':partialFingers?'partialFingers':'fingers');
      return;
    }
    if (event.submitter?.hasAttribute('data-recorded-grips') || ['show recorded grips','compare grip signals'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open('grips');
      return;
    }
    if (event.submitter?.hasAttribute('data-joint-bends') || ['compare joint bends','compare joint angles','show elbow and knee angles'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open('bends');
      return;
    }
    if (['compare knee movement','compare phone movement','phone and optical motion'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open('phone');
      return;
    }
    if (event.submitter?.hasAttribute('data-compare-recordings') || ['compare recordings','show joint model','forecast recorded movement'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open('movement');
      return;
    }
    if (event.submitter?.hasAttribute('data-birdsong') || ['show birdsong','forecast birdsong'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open('birdsong');
      return;
    }
    if (event.submitter?.hasAttribute('data-grasp-signals') || ['show grasp signals','forecast a grasp'].includes(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      graspStudy.open();
      return;
    }
    const gripText = gripCommand(field.value);
    if (gripText !== null || event.submitter?.hasAttribute('data-grip-command')) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      dialog.setAttribute('aria-labelledby', 'ns-grip-title');
      dialog.setAttribute('aria-describedby', 'ns-grip-help');
      grip.open(gripText ?? field.value.trim());
      return;
    }
    if (event.submitter?.hasAttribute('data-wrist-command') ||
        /^(?:forecast|predict) (?:my (?:wrist movement|wrist paths?|wrists)|both wrists)$/.test(normalize(field.value))) {
      clearSearch();
      stopVoice();
      form.hidden = true;
      dialog.setAttribute('aria-labelledby', 'ns-wrist-title');
      dialog.setAttribute('aria-describedby', 'ns-wrist-help');
      wristForecast.open();
      return;
    }
    if (event.submitter?.hasAttribute('data-match-reach') || normalize(field.value) === 'match my arm reach') {
      clearSearch();
      stopVoice();
      form.hidden = true;
      dialog.setAttribute('aria-labelledby', 'ns-study-title');
      dialog.setAttribute('aria-describedby', 'ns-study-help');
      reachStudy.open();
      return;
    }
    const pairNames = comparisonNames(field.value);
    if (pairNames !== null) {
      clearSearch();
      stopVoice();
      message.textContent = named.compare(pairNames);
      if (message.textContent) field.focus();
      return;
    }
    const takeSequence = resolveTakeSequence(field.value, named.lookup);
    if (takeSequence) {
      clearSearch();
      stopVoice();
      if (takeSequence.error) {
        message.textContent = takeSequence.error;
        field.focus();
        return;
      }
      dismiss(() => replayTakes(takeSequence.steps));
      return;
    }
    const wholeName = namedReplayRequest(field.value);
    const selection = wholeName === null ? namedIntervalRequest(field.value) : null;
    const requestedName = wholeName ?? selection?.name ?? null;
    if (requestedName !== null) {
      clearSearch();
      stopVoice();
      const entry = named.lookup(requestedName);
      if (!entry) {
        message.textContent = named.size
          ? 'No saved take has that exact name. Check the list under Named takes.'
          : 'No saved take has that exact name. Return to the game. ' + takeRecorderInstruction +
            ' Save a take in the recorder, then name it under Named takes.';
        field.focus();
        return;
      }
      const interval = selection ? resolveTakeInterval(selection.range, entry.take.duration) : undefined;
      if (interval === null) {
        const limit = takeSeconds(entry.take.duration);
        message.textContent = 'Choose increasing times between 0 and ' + limit + ' s, with up to three decimal places. ' +
          'Try “replay 0 to ' + limit + ' seconds of take named ' + entry.name + '”.';
        field.focus();
        return;
      }
      if (interval && !entry.take.frames.some(frame => frame.time >= interval.start && frame.time < interval.end && frame.pose)) {
        message.textContent = 'No visible pose samples in that interval. Widen the range or choose another part of “' + entry.name + '”.';
        field.focus();
        return;
      }
      dismiss(() => replayTake(entry.take, entry.name, interval));
      return;
    }
    const command = normalize(field.value);
    const transport = command.match(/^(?:move|carry|transport) (?:the |a |an )?(?:cylinder|object) to target (\d+)(?: (?:with|using) (?:the |my )?(left|right) hand)?$/);
    if (transport) {
      const goal = Number(transport[1]);
      if (goal < 1 || goal > 9) {
        message.textContent = 'The experiment has nine destinations. Choose target 1 through 9.';
        return;
      }
      openPanel('ns-open-target-reach', {detail:{goal, hand:transport[2] || 'right'}});
      return;
    }
    const contactPhase = ['forecast brain activity after a push', 'forecast brain activity after a reach cue', 'forecast brain activity during an unbumped reach'].indexOf(command);
    if (contactPhase !== -1) {
      openPanel('ns-open-contact-forecast', {detail:{phase:contactPhase}});
      return;
    }
    if (command === 'forecast a reach and its sensory feedback') {
      openPanel('ns-open-reach-feedback');
      return;
    }
    if (command === 'replay a perturbed reach' || command === 'forecast a cued reach') {
      openPanel('ns-open-cortical-reach', {
        detail:{phase:command === 'forecast a cued reach' ? 1 : 0}
      });
      return;
    }
    if (command === 'replay a muscle stretch' || command === 'forecast sensory spikes') {
      openPanel('ns-open-spindle');
      return;
    }
    const limbForecast = /^forecast (?:my )?(wrist lift|pelvis path)( with scalp)?$/.exec(command);
    if (limbForecast) {
      openPanel('ns-open-limb-forecast', {
        detail:{domain:limbForecast[1] === 'wrist lift' ? 'upper' : 'lower', scalp:!!limbForecast[2]}
      });
      return;
    }
    if (/\bforecast (?:my )?(?:wrist lift|pelvis path)\b/.test(command)) {
      clearSearch();
      message.textContent = 'Enter “forecast my wrist lift” or “forecast my pelvis path” on its own.';
      field.focus();
      return;
    }
    const muscleQuery = /^forecast (?:muscle and movement|leg muscle activity and movement)(?: while (standing|walking))?$/.exec(command);
    if (muscleQuery) {
      openPanel('ns-open-muscle-motion', {
        detail:{posture:muscleQuery[1] === 'walking' ? 1 : 0}
      });
      return;
    }
    if (/\bforecast (?:muscle and movement|leg muscle activity and movement)\b/.test(command)) {
      clearSearch();
      message.textContent = 'Enter “forecast muscle and movement” on its own. You can add “while standing” or “while walking”.';
      field.focus();
      return;
    }
    if (command === 'forecast my balance') {
      openPanel('ns-open-visual-balance');
      return;
    }
    if (/\bforecast my balance\b/.test(command)) {
      clearSearch();
      message.textContent = 'Type “forecast my balance” on its own to open the visual rotation study.';
      field.focus();
      return;
    }
    const instruction = walkingInstructions.get(command);
    if (instruction !== undefined) {
      openPanel('ns-open-walking-instruction', {detail:{instruction}});
      return;
    }
    const bodyMap = getBodyMap();
    const sequence = resolveActionSequence(field.value, bodyMap);
    if (sequence?.steps) {
      submitVirtual({type: 'sequence', steps: sequence.steps});
      return;
    }
    // Keep free catalogue searches such as “scooping then lifting”. A typed
    // limb or device instruction never falls through to a recording request.
    const armOrThighCommand = /\b(?:raise|lift|lower|swing|move|bring|turn|flex|extend)\s+(?:(?:my|your|the|left|right)\s+){0,2}(?:arms?|legs?|thighs?|hips?|shoulders?)\b/.test(command);
    const footCommand = /^(?:point|pull|turn|curl|bend|lift|raise)\b.*\b(?:foot|feet|soles?|ankles?|toes?)\b/.test(command);
    const limbOrControl = armOrThighCommand || footCommand ||
      /\b(?:elbows?|forearms?|palms?|pronat(?:e|ion)|supinat(?:e|ion)|wrists?|knees?|hands?|fingers?|thumbs?|camera|microphone|take|generate|recorded|record)\b/.test(command);
    if (sequence && (limbOrControl || !catalogueWords(command).some(word => movements.has(word)))) {
      clearSearch();
      message.textContent = sequence.error;
      field.focus();
      return;
    }
    if (/^(?:forecast (?:right )?heel movement|show (?:the )?walking forecast)$/.test(command)) {
      openPanel('ns-open-walking-forecast');
      return;
    }
    if (/^(?:show|compare) (?:me )?(?:the )?recorded (?:brain|cortical) activity$/.test(command)) {
      openPanel('ns-open-recorded-cortex');
      return;
    }
    if (/\b(?:brain activity|cortical activity)\b/.test(command)) {
      clearSearch();
      message.textContent = 'To compare the finger cues from the Stanford recording, type “show recorded brain activity”.';
      field.focus();
      return;
    }
    const take = /^replay (?:(?:my|the) )?(?:take(?: of (.+))?|(.+) take)$/.exec(command);
    if (take) {
      clearSearch();
      stopVoice();
      const latest = getLatestTake();
      const name = latest?.name;
      if (!name) {
        message.textContent = 'No finished take in this tab. Return to the game. ' + takeRecorderInstruction +
          ' Use Record take and Finish take for a live camera, Save video take for a video, or Track pictures and Save picture take for timed pictures.';
        field.focus();
        return;
      }
      const requested = take[1] || take[2];
      const selection = /^whole[ -]body$/.test(requested) ? 'both arms and knees' : requested;
      const armOnly = Object.hasOwn(sideArmParts, latest.limb) && !Object.hasOwn(sideLegs, latest.limb);
      const sideArm = armOnly ? trackingChoices[sideArmParts[latest.limb]].name.toLowerCase() : null;
      const sideLeg = Object.hasOwn(sideLegs, latest.limb) ? name.toLowerCase().replace(/ from the side$/, '') : null;
      if (selection && selection !== name.toLowerCase() && selection !== sideArm && selection !== sideLeg) {
        message.textContent = 'The finished take in this tab is “' + name + '”. Choose that take or return to the game. ' +
          takeRecorderInstruction;
        field.focus();
        return;
      }
      dismiss(() => replayTake(latest));
      return;
    }
    if (/^generate(?:\s|$)/.test(command)) {
      clearSearch();
      stopVoice();
      const token = actionFor(command.replace(/^generate\s*(?:a\s+)?/, ''));
      if (!token) {
        message.textContent = 'The model knows two actions. Type “generate walk” or “generate run”.';
        field.focus();
        return;
      }
      form.hidden = true;
      dialog.setAttribute('aria-labelledby', 'ns-word-title');
      dialog.removeAttribute('aria-describedby');
      generated.show(token);
      return;
    }
    const clipId = resolveReplay(field.value);
    if (clipId) {
      openRecording(clipId);
      return;
    }
    const action = resolveAction(field.value, bodyMap);
    if (!action) {
      if (sidePicker && sideCompletions(command, bodyMap)) {
        stopVoice();
        clearSearch();
        sidePicker.hidden = false;
        message.textContent = 'Choose Left or Right, then select Move.';
        field.focus();
        return;
      }
      if (limbOrControl) {
        clearSearch();
        message.textContent = 'Try “bend my right knee” or “bend both knees”. Join steps with “then”.';
        field.focus();
        return;
      }
      findRecordings(false);
      return;
    }
    submitVirtual(action);
  }

  function openRecording(clipId) {
    openPanel('ns-open-spatial-replay', {bubbles:true, detail:{clipId}});
  }

  const listeners = [];
  function on(target, type, fn, capture = false) {
    target.addEventListener(type, fn, capture);
    listeners.push(() => target.removeEventListener(type, fn, capture));
  }
  function renderMovementChoices() {
    const area = movementPicker.querySelector('#ns-movement-area').value;
    const side = movementPicker.querySelector('#ns-movement-side').value;
    const choices = movementPicker.querySelector('[data-movement-choices]');
    const doc = dialog.ownerDocument;
    const bodyMap = getBodyMap();
    const buttons = [];
    for (const [verb, part] of browsableMovements[area]) {
      const phrase = `${verb} my ${side} ${part}`;
      if (!resolveAction(phrase, bodyMap)) continue;
      const button = doc.createElement('button');
      button.type = 'button';
      button.dataset.commandExample = phrase;
      button.textContent = phrase[0].toUpperCase() + phrase.slice(1);
      buttons.push(button);
    }
    choices.replaceChildren(...buttons);
    if (!buttons.length) choices.textContent = 'No movements available for this area and side.';
  }
  on(win, 'keydown', shortcut, true);
  on(trigger, 'click', open);
  on(close, 'click', () => dismiss());
  on(form, 'submit', submit);
  if (sidePicker) on(sidePicker, 'click', event => {
    const button = event.target.closest('button[data-command-side]');
    if (!button || sidePicker.hidden) return;
    const choices = sideCompletions(normalize(field.value), getBodyMap());
    const phrase = choices?.[button.dataset.commandSide];
    if (!phrase) return;
    field.value = phrase;
    clearSearch();
    message.textContent = 'Press Enter or choose Move.';
    field.focus();
  });
  if (movementPicker) on(movementPicker, 'change', renderMovementChoices);
  on(form, 'click', event => {
    const button = event.target.closest('button[data-command-example]');
    if (!button) return;
    stopVoice();
    clearSearch();
    if (movementPicker) movementPicker.open = false;
    field.value = button.dataset.commandExample;
    message.textContent = 'Press Enter or choose Move.';
    field.focus();
    field.setSelectionRange(0, 0);
    field.scrollLeft = 0;
  });
  on(field, 'input', () => {
    // A typed edit owns the draft, even if the browser still has a voice result queued.
    stopVoice();
    clearSearch();
    const steps = resolveActionSequence(field.value, getBodyMap())?.steps;
    message.textContent = steps?.length === 1
      ? steps[0].label
      : steps ? steps.map(({label}, i) => `${i + 1}. ${label}`).join(' → ') : '';
  });
  on(results, 'click', event => {
    const button = event.target.closest('button[data-clip-id]');
    if (button && results.contains(button)) openRecording(button.dataset.clipId);
  });
  on(dialog, 'cancel', e => { e.preventDefault(); dismiss(); });
  // Editing keys keep their ordinary browser behavior and never reach game handlers on window.
  for (const type of ['keydown', 'keyup']) on(dialog, type, e => e.stopPropagation());
  function clearSession() {
    lastVirtualSteps = null;
    stopVoice();
    clearSearch();
    field.value = '';
    message.textContent = '';
    if (dialog.open && (!gripPanel.hidden || !wristPanel.hidden || !dialog.querySelector('[data-reach-study]').hidden)) dismiss(null, false);
    named.clear();
  }
  on(win, 'pagehide', clearSession);
  on(win, 'blur', stopVoice);
  on(dialog.ownerDocument, 'visibilitychange', () => {
    if (dialog.ownerDocument.hidden) stopVoice();
  });
  return () => {
    dismiss(null, false);
    clearSession();
    voice.dispose();
    named.dispose();
    generated.dispose();
    reachStudy.dispose();
    graspStudy.dispose();
    wristForecast.dispose();
    grip.dispose();
    for (const remove of listeners) remove();
  };
}
