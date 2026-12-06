import test from 'node:test';
import assert from 'node:assert/strict';
import {anglesAt, digitBends, leftArmDirections, poseTracks} from '../src/take-pose.mjs';

const saved = (id, values, unit='°') => ({
  id, values, frame:'NeuroSurge game pose', modality:'displacement', origin:'inferred', unit
});

test('keeps the recorded pose channels and their original gaps and signed values', () => {
  const packet = {streams:[
    saved('r_elbow_flex',[30,null,75]),
    saved('left-index_mcp_flex',[null,-0,25]),
    saved('hip_flex_R',[7,10,11]),
    saved('left-wrist-up',[0,1,0],'frame heights'),
    saved('left-reach-X',[1,0,0]),
    saved('left-upper-X',[1,0,0],'1'),
    saved('right-ring_pip_flex',[null,null,null]),
    {...saved('right-index_mcp_flex',[10,20,30]),origin:'observed'},
    {...saved('left-elbow',[15,20,25]),frame:'Camera'}
  ]};
  const tracks = poseTracks(packet);
  assert.deepEqual(tracks.legs.map(s=>s.id),['hip_flex_R']);
  assert.deepEqual(tracks.left.map(s=>s.id),['left-index_mcp_flex','left-upper-X']);
  assert.deepEqual(tracks.right.map(s=>s.id),['r_elbow_flex']);
  assert.deepEqual(anglesAt(tracks.right,1),{});
  assert.ok(Object.is(anglesAt(tracks.left,1)['left-index_mcp_flex'],-0));
  assert.deepEqual(anglesAt(tracks.right,2),{r_elbow_flex:75});
});

test('requires two full unit directions for the left arm and checks finger chains', () => {
  const complete = {
    'left-reach-X':0, 'left-reach-Y':-1, 'left-reach-Z':0,
    'left-upper-X':-1, 'left-upper-Y':-0, 'left-upper-Z':0
  };
  assert.deepEqual(leftArmDirections(complete),{bearing:[0,-1,0],upper:[-1,-0,0]});
  assert.equal(leftArmDirections({...complete,'left-upper-Y':0.01}),null);
  const {'left-upper-Z':_unused,...partial} = complete;
  assert.equal(leftArmDirections(partial),null);
  assert.deepEqual(digitBends('index_dp'),['index_mcp_flex','index_pip_flex','index_dip_flex']);
  assert.deepEqual(digitBends('thumb_dp'),['thumb_mcp_flex','thumb_ip_flex']);
  assert.deepEqual(digitBends('thumb_mc'),[]);
});
