const DEAD_ZONE = 0.2;
const LOOK_PIXELS_PER_SECOND = 480;
const DIRECTIONS = {
  forward: [0, 1], back: [0, -1], left: [-1, 0], right: [1, 0],
};
const BUTTON = {
  activate: 0, back: 1, command: 2, view: 3, previousLimb: 4, nextLimb: 5,
  grip: 7, camera: 8, pause: 9, map: 10, up: 12, down: 13, previous: 14, next: 15,
};
const REST = Object.freeze({x: 0, z: 0});
const limit = value => Math.max(-1, Math.min(1, value));

export function stick(horizontal, vertical) {
  const x = Number.isFinite(horizontal) ? limit(horizontal) : 0;
  const y = Number.isFinite(vertical) ? limit(vertical) : 0;
  const magnitude = Math.hypot(x, y);
  if (magnitude <= DEAD_ZONE) return [0, 0];
  const gain = (Math.min(magnitude, 1) - DEAD_ZONE) / ((1 - DEAD_ZONE) * magnitude);
  return [x * gain, y * gain];
}

/** Device input feeds the same control reducer as the keyboard and mouse. */
export function bindDeviceControls({view, panel, toggle, scope, perform}) {
  const listeners = [];
  const listen = (target, type, fn) => {
    target.addEventListener(type, fn);
    listeners.push(() => target.removeEventListener(type, fn));
  };
  const coarse = view.matchMedia?.('(pointer: coarse)');
  let touchShown = coarse?.matches === true;
  let previousMode = null;
  const pointers = new Map();
  let lookContact = null;
  let touchAxes = REST, padAxes = REST, padGrip = false, grip = false;
  let activePad = null, armed = false, previous = [], previousTime = null, padUsedGrip = false;
  let getPads = typeof view.navigator?.getGamepads === 'function' ? () => view.navigator.getGamepads() : null;
  const gripButton = panel?.querySelector('[data-hold="grip"]');

  function updateTouch(mode) {
    const visible = mode === 'game' && touchShown;
    if (panel && panel.hidden === visible) panel.hidden = !visible;
    if (toggle && toggle.getAttribute('aria-expanded') !== String(visible)) toggle.setAttribute('aria-expanded', String(visible));
  }

  function syncGrip() {
    const next = padGrip || Array.from(pointers.values()).includes('grip');
    if (next === grip) return;
    grip = next;
    gripButton?.setAttribute('aria-pressed', String(grip));
    perform('grip', grip);
  }

  function updateTouchAxes() {
    let x = 0, z = 0;
    for (const direction of pointers.values()) {
      const vector = DIRECTIONS[direction];
      if (vector) { x += vector[0]; z += vector[1]; }
    }
    touchAxes = x || z ? {x: limit(x), z: limit(z)} : REST;
  }

  function resetPad() {
    armed = false;
    previous = [];
    previousTime = null;
    padAxes = REST;
    padGrip = false;
    padUsedGrip = false;
  }

  function matchesPad(pad) {
    return Boolean(pad && activePad && activePad.index === pad.index && activePad.id === pad.id);
  }

  function forgetPad() {
    if (padUsedGrip) perform('cancel');
    resetPad();
    activePad = null;
  }

  if (getPads) {
    listen(view, 'gamepaddisconnected', event => {
      if (matchesPad(event.gamepad)) forgetPad();
    });
  }

  function cancel() {
    pointers.clear();
    lookContact = null;
    touchAxes = REST;
    grip = false;
    gripButton?.setAttribute('aria-pressed', 'false');
    resetPad();
  }

  if (panel && toggle) {
    listen(toggle, 'click', () => {
      touchShown = !touchShown;
      if (!touchShown && (pointers.size || lookContact)) perform('cancel');
      updateTouch(scope());
    });
    listen(panel, 'pointerdown', event => {
      const key = event.target.closest('button[data-hold], button[data-look-pad]');
      if (!key || (event.pointerType === 'mouse' && event.button !== 0) || scope() !== 'game') return;
      const looking = key.hasAttribute('data-look-pad');
      if (looking && lookContact) return;
      event.preventDefault();
      key.setPointerCapture?.(event.pointerId);
      if (looking) {
        lookContact = {id: event.pointerId, x: event.clientX, y: event.clientY};
        return;
      }
      pointers.set(event.pointerId, key.dataset.hold);
      perform('intent');
      updateTouchAxes();
      syncGrip();
    });
    listen(view, 'pointermove', event => {
      if (lookContact?.id !== event.pointerId || scope() !== 'game') return;
      const dx = event.clientX - lookContact.x, dy = event.clientY - lookContact.y;
      lookContact.x = event.clientX;
      lookContact.y = event.clientY;
      if (dx || dy) perform('look', [dx, dy]);
    });
    listen(view, 'pointerup', event => {
      if (lookContact?.id === event.pointerId) lookContact = null;
      if (!pointers.delete(event.pointerId)) return;
      updateTouchAxes();
      syncGrip();
    });
    const cancelPointer = event => {
      if (lookContact?.id === event.pointerId) lookContact = null;
      if (!pointers.has(event.pointerId)) return;
      if (pointers.get(event.pointerId) === 'grip') perform('cancel');
      else {
        pointers.delete(event.pointerId);
        updateTouchAxes();
      }
    };
    listen(view, 'pointercancel', cancelPointer);
    listen(panel, 'lostpointercapture', cancelPointer);
    listen(panel, 'click', event => {
      if (scope() !== 'game') return;
      const key = event.target.closest('button[data-control]');
      if (key) perform(key.dataset.control);
    });
  }

  function poll(now) {
    const mode = scope();
    const changedMode = mode !== previousMode;
    if (changedMode) {
      if (grip) perform('cancel');
      cancel();
      previousMode = mode;
    }
    updateTouch(mode);
    if (!getPads || mode === 'inactive') return;

    let pad;
    try { pad = Array.from(getPads()).find(device => device?.connected && device.mapping === 'standard'); }
    catch { getPads = null; }
    const changedPad = pad ? !matchesPad(pad) : activePad !== null;
    if (changedPad) {
      forgetPad();
      if (pad) activePad = {index: pad.index, id: pad.id};
    }
    if (!pad) return;
    const buttons = pad.buttons.map(button => button.pressed || button.value >= 0.55);
    if (changedMode || changedPad) previous = buttons;
    const pressed = name => buttons[BUTTON[name]] && !previous[BUTTON[name]];
    if (mode !== 'game') {
      if (mode === 'panel' && (pressed('back') || pressed('pause'))) perform('back');
      if (mode === 'menu' && (pressed('activate') || pressed('back') || pressed('pause'))) perform('pause');
      previous = buttons;
      return;
    }
    const [x, y] = stick(pad.axes[0], pad.axes[1]);
    const [lookX, lookY] = stick(pad.axes[2], pad.axes[3]);
    const seconds = previousTime === null ? 0 : Math.max(0, Math.min(0.05, (now - previousTime) / 1000));
    previousTime = now;
    if (!armed) {
      armed = !(buttons.some(Boolean) || x || y || lookX || lookY);
      previous = buttons;
      return;
    }
    const changePanel = ['back', 'pause', 'command', 'camera'].find(pressed);
    if (changePanel) perform(changePanel);
    else {
      padAxes = x || y ? {x, z: -y} : REST;
      if (padAxes !== REST) perform('intent');
      if (lookX || lookY) perform('look', [lookX * seconds * LOOK_PIXELS_PER_SECOND, lookY * seconds * LOOK_PIXELS_PER_SECOND]);
      for (const action of ['previousLimb','nextLimb','previous','next','up','down','activate','view','map']) {
        if (pressed(action)) perform(action);
      }
      padGrip = buttons[BUTTON.grip] === true;
      if (padGrip) padUsedGrip = true;
      syncGrip();
    }
    previous = buttons;
  }

  return {
    poll,
    cancel,
    readback() {
      return {mode: previousMode, controllerConnected: activePad !== null, controllerReady: armed, touchShown: Boolean(panel && !panel.hidden)};
    },
    axes(keys) {
      if (touchAxes === REST && padAxes === REST) return keys;
      return {x: limit(keys.x + touchAxes.x + padAxes.x), z: limit(keys.z + touchAxes.z + padAxes.z)};
    },
    dispose() {
      cancel();
      if (panel) panel.hidden = true;
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
      for (const remove of listeners.splice(0)) remove();
    }
  };
}
