import assert from 'node:assert/strict';
import {test} from 'node:test';
import {clearInspectionAddress, inspectionTarget, inspectionToken, openTakeInspector, receiveTake} from '../../docs/previews/neurosurge/scene/src/camera/take-handoff.mjs';

function tabs() {
  const live = new Map();
  const messages = [];
  class Channel {
    constructor(name) {
      this.name = name;
      if (!live.has(name)) live.set(name, new Set());
      live.get(name).add(this);
    }
    postMessage(data) {
      messages.push(data);
      for (const target of live.get(this.name)) {
        if (target !== this) queueMicrotask(() => {
          if (live.get(this.name).has(target)) target.onmessage?.({data});
        });
      }
    }
    close() { live.get(this.name).delete(this); }
  }
  function tab(url) {
    const win=Object.assign(new EventTarget(), {
      isSecureContext:true, location:new URL(url), performance, crypto, BroadcastChannel:Channel, setTimeout, clearTimeout,
      open(href, target, options) { win.opened = {href, target, options}; },
    });
    win.history = {state:{retained:true}, replaceState(state, _unused, next) {
      assert.deepEqual(state, {retained:true});
      win.location = new URL(next);
    }};
    return win;
  }
  return {tab, live, messages};
}

test('opens the matching viewer without a take in the address and waits until it asks', async () => {
  const {tab, live, messages} = tabs();
  const game = tab('https://example.test/NeuroTranslation/previews/neurosurge/scene/example/preview.html?renderer=canvas');
  const privateText = '{"kind":"numeric pose fixture"}';
  let gameAck;
  try {
    openTakeInspector(game, privateText, success => { gameAck = success; });
    assert.deepEqual(messages, []);
    assert.equal(game.opened.target, '_blank');
    assert.equal(game.opened.options, 'noopener,noreferrer');
    assert.ok(!game.opened.href.includes('numeric'));
    const viewer = tab(game.opened.href);
    const code = inspectionToken(viewer.location.hash);
    assert.match(code, /^[0-9a-f]{32}$/);
    clearInspectionAddress(viewer);
    assert.equal(viewer.location.href, 'https://example.test/NeuroTranslation/');
    const result = await receiveTake(viewer, code, (text, active) => {
      assert.equal(text, privateText);
      assert.equal(active(), true);
      return true;
    });
    assert.equal(result, true);
    assert.equal(gameAck, true);
    assert.deepEqual(messages, ['read', {kind:'movement-take', text:privateText}, 'opened']);
    assert.ok([...live.values()].every(channel => channel.size === 0));
  } finally {
    game.dispatchEvent(new Event('pagehide'));
  }
});

test('keeps local launch and failed imports on the existing file route', async () => {
  const {tab, live} = tabs();
  const game = tab('http://localhost:4109/scene/example/preview.html');
  assert.equal(inspectionTarget(game), null);
  assert.equal(inspectionToken('#take-inspection=not-a-code'), null);
  game.location = new URL('https://example.test/previews/neurosurge/');
  let ack;
  try {
    openTakeInspector(game, 'incorrect take', ok => { ack = ok; });
    const viewer = tab(game.opened.href);
    const result = await receiveTake(viewer, inspectionToken(viewer.location.hash), () => false);
    assert.equal(result, false);
    assert.equal(ack, false);
    assert.ok([...live.values()].every(channel => channel.size === 0));
  } finally {
    game.dispatchEvent(new Event('pagehide'));
  }
});

test('a throttled timer cannot admit an older message after the deadline', async () => {
  const {tab, live, messages} = tabs();
  const game = tab('https://example.test/NeuroTranslation/previews/neurosurge/');
  let time = 0;
  let loaded = false;
  const cancel = openTakeInspector(game, '{"take":"fixture"}', () => {});
  try {
    const viewer = tab(game.opened.href);
    viewer.performance = {now:() => time};
    const response = receiveTake(viewer, inspectionToken(viewer.location.hash), () => {
      loaded = true;
      return true;
    });
    await Promise.resolve();
    time = 21_001;
    assert.equal(await response, false);
    assert.equal(loaded, false);
    assert.ok(messages.some(message => message?.kind === 'movement-take'));
    assert.ok(!messages.includes('opened'));
  } finally {
    cancel();
  }
  assert.ok([...live.values()].every(channel => channel.size === 0));
});
