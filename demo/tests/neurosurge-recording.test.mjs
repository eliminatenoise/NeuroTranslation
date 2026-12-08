import assert from 'node:assert/strict';
import {mkdtemp, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import test, {after} from 'node:test';
import {build} from '../build.mjs';
import {assessCompatibility, elapsedFrame, examplePacket, isMovementTake, makeSession, movementTakeClock, parseRecordingFile, stringifyRecording} from '../src/core.mjs';
import {encodeNamedTake} from '../../docs/previews/neurosurge/scene/src/camera/take-file.mjs';

const work = await mkdtemp(join(tmpdir(), 'neurotranslator-take-'));
after(() => rm(work, {recursive:true,force:true}));
const outputDir = join(work, 'viewer');
const manifest = await build({sourceDir:new URL('../src/',import.meta.url).pathname,outputDir});
const compiled = manifest.files.find(file => file.source === 'neurosurge-recording.mjs');
const {movementTakePacket} = await import(pathToFileURL(join(outputDir,compiled.output)).href);
const get = (packet,id) => packet.streams.find(stream => stream.id === id);

function kneeTake() {
  return encodeNamedTake('Turn and stand', {limb:'leftLeg',name:'Left knee',source:'video',
    count:2,counts:[2],duration:430,frames:[
      {time:25.5,pose:{joints:{knee_ext_L:-28.5}}},
      {time:110,pose:null,expiry:true},
      {time:311.125,pose:{joints:{knee_ext_L:-0}}}
    ]});
}

test('a legacy take retains its original clock, missing samples and signed angles', () => {
  const raw = kneeTake();
  assert.equal(JSON.parse(raw).version,1);
  assert.throws(() => parseRecordingFile(raw), /schemaVersion/);
  assert.deepEqual(parseRecordingFile(raw,{recognizeMovementTake:true}),{movementTake:true});
  const packet = movementTakePacket(raw);
  const view = get(packet,'knee_ext_L');
  assert.deepEqual(view.t,[25.5 / 1000,.11,311.125 / 1000]);
  assert.deepEqual(view.values,[-28.5,null,-0]);
  assert.equal(view.modality,'displacement');
  assert.equal(view.origin,'inferred');
  assert.equal(view.unit,'°');
  assert.equal(packet.dataset.movementTake.source,'video');
  assert.equal(packet.dataset.subjectId,undefined);
  assert.equal(assessCompatibility([packet]).canAlign,false);
  assert.equal(movementTakePacket(raw).dataset.id,packet.dataset.id);
  assert.notEqual(movementTakePacket(raw.replace('Turn and stand','Turn and sit')).dataset.id,packet.dataset.id);
  const saved = stringifyRecording(makeSession([packet],null,0));
  assert.deepEqual(parseRecordingFile(saved).session.packets,[packet]);
});

test('take playback uses the saved times and restores an original frame in a session', () => {
  const packet = movementTakePacket(kneeTake());
  const clock = movementTakeClock([packet]);
  assert.equal(clock, packet.streams[0].t);
  assert.deepEqual([0,.109,.11,.22,.311125,.40].map(time => elapsedFrame(clock,time)),[0,0,1,1,2,2]);
  const last = parseRecordingFile(stringifyRecording(makeSession([packet],null,2))).session;
  assert.equal(last.cursor,2);
  assert.equal(last.aligned,null);
  assert.deepEqual(last.packets,[packet]);
  const old = makeSession([packet],null,0);
  assert.ok(!Object.hasOwn(old,'takeCursor'));
  assert.equal(parseRecordingFile(stringifyRecording(old)).session.cursor,0);
  assert.equal(parseRecordingFile(stringifyRecording({...old,takeCursor:200})).session.cursor,0);
});

test('time axes that disagree keep independent inspection', () => {
  const packet = movementTakePacket(kneeTake());
  const split = structuredClone(packet);
  split.streams.push({...split.streams[0],id:'other-knee',t:[.0255,.12,.311125]});
  assert.equal(movementTakeClock([split]),null);
  assert.equal(movementTakeClock([packet,examplePacket()]),null);
  assert.equal(parseRecordingFile(stringifyRecording({...makeSession([split],null,0),takeCursor:2})).session.cursor,0);
});

test('version 2 stores independent finger channels without filling a missing side or finger', () => {
  const raw = encodeNamedTake('Hands', {limb:'bothHands',name:'Fingers on both hands',source:'camera',
    count:3,counts:[2,2],duration:500,frames:[
      {time:0,pose:{leftHand:{index_mcp_flex:24},rightHand:{thumb_ip_flex:39}}},
      {time:110,pose:{leftHand:{index_pip_flex:13}}},
      {time:222,pose:{rightHand:{thumb_ip_flex:36},joints:{r_thumb_flex:25}}}
    ]});
  assert.equal(JSON.parse(raw).version,2);
  const packet = movementTakePacket(raw);
  assert.deepEqual(get(packet,'left-index_mcp_flex').values,[24,null,null]);
  assert.deepEqual(get(packet,'left-index_pip_flex').values,[null,13,null]);
  assert.deepEqual(get(packet,'right-thumb_ip_flex').values,[39,null,36]);
  assert.deepEqual(get(packet,'r_thumb_flex').values,[null,null,25]);
});

test('version 3 reads the game direction, knee and hip values on one exact clock', () => {
  const arm = {elbowDeg:35,bearing:[1,-0,0],upper:[0,-1,0]};
  const raw = encodeNamedTake('Whole body', {limb:'bodyPose',name:'Full body',source:'camera',
    count:3,counts:[2,0,0,2,0,2,0,0],duration:283,frames:[
      {time:0,pose:{leftArm:arm,joints:{hip_flex_R:15,hip_abd_R:-2,knee_ext_R:-47}}},
      {time:91.5,pose:{leftArm:arm}},
      {time:181,pose:{joints:{hip_flex_R:9,hip_abd_R:-4,knee_ext_R:-16}}}
    ]});
  assert.equal(JSON.parse(raw).version,3);
  const packet = movementTakePacket(raw);
  assert.deepEqual(get(packet,'left-reach-Y').values,[-0,-0,null]);
  assert.equal(get(packet,'left-reach-Y').unit,'1');
  assert.deepEqual(get(packet,'hip_abd_R').values,[-2,null,-4]);
  assert.deepEqual(get(packet,'knee_ext_R').values,[-47,null,-16]);
  assert.deepEqual(get(packet,'left-elbow').t,[0,.0915,.181]);
});

test('projected wrist offsets keep the file’s own signs and units', () => {
  const pose = {leftArm:{elbowDeg:25,bearing:[1,0,0],upper:[1,0,0]}};
  const raw = encodeNamedTake('Reach', {limb:'leftArm',name:'Left arm',source:'pictures',
    count:2,counts:[2],duration:500,frames:[
      {time:0,pose,wrists:{leftArm:[.2,.1]}},
      {time:300,pose,wrists:{leftArm:[-.125,-.1]}}
    ]});
  const packet = movementTakePacket(raw);
  assert.deepEqual(get(packet,'left-wrist-outward').values,[.2,-.125]);
  assert.deepEqual(get(packet,'left-wrist-up').values,[.1,-.1]);
  assert.equal(get(packet,'left-wrist-up').unit,'frame heights');
});

test('the shipped game validator rejects changed times, fields and versions', () => {
  const data = JSON.parse(kneeTake());
  assert.throws(() => movementTakePacket(JSON.stringify({...data,version:99})), /format or version/);
  data.take.frames[2].time = 20;
  assert.throws(() => movementTakePacket(JSON.stringify(data)), /frame time/);
  data.take.frames[2].time = 120;
  data.take.frames[2].rawVideo = 'unsupported';
  assert.throws(() => movementTakePacket(JSON.stringify(data)), /frame/);
});

test('format metadata on existing packets or sessions does not change their import path', () => {
  const recording = {...examplePacket(), format:'neurosurge.take'};
  const options = {recognizeMovementTake:true};
  assert.equal(parseRecordingFile(stringifyRecording(recording),options).packet.format,'neurosurge.take');
  const saved = {...makeSession([recording],null,0), format:'neurosurge.take'};
  assert.deepEqual(parseRecordingFile(stringifyRecording(saved),options).session.packets,[recording]);
});

test('a reference to a take does not label measured recordings as pose estimates', () => {
  const sample = movementTakePacket(kneeTake());
  assert.equal(isMovementTake(sample),true);
  const related = {schemaVersion:1,dataset:{id:'neurosurge-bench-force',name:'Force platform',
    recordingId:'force-with-pose-reference', timebase:'laboratory-clock', task:'Step', license:'CC BY 4.0',
    sourceUrl:null, subjectId:'fit-a', organism:'human', origin:'measured', split:'train',
    movementTake:{fileName:'turn-and-stand.json'}},
    streams:[{id:'force',label:'Vertical force',modality:'mechanics',unit:'N',origin:'measured',t:[0,1],values:[27,35]}]};
  const imported = parseRecordingFile(stringifyRecording(related),{recognizeMovementTake:true}).packet;
  assert.equal(isMovementTake(imported),false);
  assert.equal(assessCompatibility([imported]).canAlign,true);
  const reopened = parseRecordingFile(stringifyRecording(makeSession([sample],null,0))).session.packets[0];
  assert.equal(isMovementTake(reopened),true);
});
