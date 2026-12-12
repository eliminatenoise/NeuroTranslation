import { DRAG_CLICK_SLOP_PX } from './ns-controls.mjs';

const DEAD_ZONE = 0.2;
const ACTIVATE = 'button[data-control="activate"]';
const ACTIVATE_CLICK_GRACE_MS = 80;
const RECENT_ACTIVATE_RELEASES = 8;
const LOOK_PIXELS_PER_SECOND = 480;
const DIRECTIONS = {
  forward: [0, 1], back: [0, -1], left: [-1, 0], right: [1, 0],
};
const BUTTON = {
  activate: 0, back: 1, command: 2, view: 3, previousLimb: 4, nextLimb: 5,
  grip: 7, camera: 8, pause: 9, up: 12, down: 13, previous: 14, next: 15,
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
export function bindDeviceControls({view, panel, toggle, scope, perform, onGamepadInput}) {
  const listeners = [];
  const listen = (target, type, fn, capture = false) => {
    target.addEventListener(type, fn, capture);
    listeners.push(() => target.removeEventListener(type, fn, capture));
  };
  const coarse = view.matchMedia?.('(pointer: coarse)');
  let touchShown = coarse?.matches === true;
  let previousMode = null;
  const pointers = new Map();
  const activeTouchIds = new Set();
  let lookContact = null;
  // A second input ends the solo gesture, even if it lifts between frames.
  // Keep the actual directions and releases in their original owners.
  let soloDirection = null;
  function endSolo() { soloDirection = null; }
  let activateContact = null;
  const deliveredTouches = new Map();
  let legacyRelease = null;
  let touchAxes = REST, padAxes = REST, padGrip = false, grip = false;
  let activePad = null, armed = false, previous = [], previousTime = null;
  let getPads = typeof view.navigator?.getGamepads === 'function' ? () => view.navigator.getGamepads() : null;
  const gripButton = panel?.querySelector('[data-hold="grip"]');

  if (gripButton) {
    const gripKeys = ['Space', 'Enter', 'NumpadEnter'];
    listen(gripButton, 'keydown', event => {
      if (scope() !== 'game' || !gripKeys.includes(event.code) ||
          event.altKey || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      if (event.repeat || pointers.has(event.code)) return;
      // Pointer ids are numbers. Each held key owns its grip independently.
      pointers.set(event.code, { action: 'grip', source: event.code });
      perform('intent');
      syncGrip();
    });
    listen(gripButton, 'keyup', event => {
      if (!pointers.delete(event.code)) return;
      event.preventDefault();
      syncGrip();
    });
    listen(gripButton, 'blur', () => {
      for (const code of gripKeys) pointers.delete(code);
      syncGrip();
    });
  }

  function updateTouch(mode) {
    const visible = mode === 'game' && touchShown;
    if (panel && panel.hidden === visible) {
      panel.hidden = !visible;
      syncReadingColumn(view, panel.closest?.('.ns-app'));
    }
    if (toggle && toggle.getAttribute('aria-expanded') !== String(visible)) toggle.setAttribute('aria-expanded', String(visible));
  }

  function syncGrip() {
    const next = padGrip || Array.from(pointers.values()).some(hold => hold.action === 'grip');
    if (next === grip) return;
    grip = next;
    gripButton?.setAttribute('aria-pressed', String(grip));
    perform('grip', grip);
  }

  function updateTouchAxes() {
    let x = 0, z = 0;
    for (const {action} of pointers.values()) {
      const vector = DIRECTIONS[action];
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
  }

  function matchesPad(pad) {
    return Boolean(pad && activePad && activePad.index === pad.index && activePad.id === pad.id);
  }

  function forgetPad() {
    resetPad();
    activePad = null;
    // Release only the controller's share of grip. A touch contact may still own it.
    syncGrip();
  }

  if (getPads) {
    listen(view, 'gamepaddisconnected', event => {
      if (matchesPad(event.gamepad)) forgetPad();
    });
  }

  function clearTouchContacts() {
    endSolo();
    pointers.clear();
    activeTouchIds.clear();
    lookContact = null;
    activateContact = null;
    deliveredTouches.clear();
    legacyRelease = null;
    touchAxes = REST;
  }

  function cancel() {
    clearTouchContacts();
    grip = false;
    gripButton?.setAttribute('aria-pressed', 'false');
    resetPad();
  }

  if (panel && toggle) {
    listen(view, 'pointerdown', endSolo, true);
    listen(view, 'keydown', endSolo, true);
    // A key held before the touch can lift before the next simulation step.
    listen(view, 'keyup', event => {
      if (soloDirection && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'Space'].includes(event.code)) endSolo();
    }, true);
    listen(toggle, 'click', () => {
      touchShown = !touchShown;
      if (!touchShown) {
        clearTouchContacts();
        syncGrip();
      }
      updateTouch(scope());
    });
    listen(panel, 'pointerdown', event => {
      if (scope() !== 'game') return;
      const activate = event.target.closest(ACTIVATE);
      const touch = event.pointerType === 'touch';
      const trustedTouch = touch && event.isTrusted;
      if (trustedTouch) activeTouchIds.add(event.pointerId);
      const overlap = trustedTouch && activeTouchIds.size > 1;
      if (overlap && activateContact?.trusted && activateContact.releasedAt === null) activateContact.overlap = true;
      if (activate) {
        if (event.isTrusted) {
          deliveredTouches.delete(event.pointerId);
          legacyRelease = null;
        }
        const tracksTap = touch && (event.isPrimary !== false || overlap);
        if (!activateContact || activateContact.releasedAt !== null || event.isPrimary !== false) {
          activateContact = tracksTap ? {
            button: activate, id: event.pointerId, releasedAt: null, trusted: event.isTrusted,
            x: event.clientX, y: event.clientY, overlap, dragged: false,
          } : null;
        }
      }
      const key = event.target.closest('button[data-hold], button[data-look-pad]');
      if (!key || (event.pointerType === 'mouse' && event.button !== 0)) return;
      const looking = key.hasAttribute('data-look-pad');
      if (looking && lookContact) return;
      event.preventDefault();
      key.setPointerCapture?.(event.pointerId);
      if (looking) {
        lookContact = {
          id: event.pointerId, x: event.clientX, y: event.clientY,
          landscape: view.innerWidth > view.innerHeight, angle: view.screen?.orientation?.angle ?? view.orientation,
        };
        return;
      }
      if (trustedTouch && event.isPrimary && !overlap && !lookContact && !pointers.size &&
          !grip && padAxes === REST && DIRECTIONS[key.dataset.hold]) {
        soloDirection = { id: event.pointerId, axis: DIRECTIONS[key.dataset.hold][0] ? 'x' : 'z' };
      }
      pointers.set(event.pointerId, { action: key.dataset.hold, source: event.pointerType || 'pointer' });
      perform('intent');
      updateTouchAxes();
      syncGrip();
    });
    listen(view, 'pointermove', event => {
      if (activateContact?.id === event.pointerId &&
          Math.hypot(event.clientX - activateContact.x, event.clientY - activateContact.y) >= DRAG_CLICK_SLOP_PX) {
        activateContact.dragged = true;
      }
      moveLook(event);
    });
    function moveLook(event) {
      if (lookContact?.id !== event.pointerId || scope() !== 'game') return;
      if (!Number.isFinite(event.clientX) || !Number.isFinite(event.clientY)) return;
      const landscape = view.innerWidth > view.innerHeight;
      const angle = view.screen?.orientation?.angle ?? view.orientation;
      const rotated = event.pointerType === 'touch' && (landscape !== lookContact.landscape || angle !== lookContact.angle);
      const dx = event.clientX - lookContact.x, dy = event.clientY - lookContact.y;
      lookContact.x = event.clientX;
      lookContact.y = event.clientY;
      lookContact.landscape = landscape;
      lookContact.angle = angle;
      // A retained touch is reported in the new screen axes after rotation.
      // Its first position re-anchors the drag. The next movement aims normally.
      if (!rotated && (dx || dy)) perform('look', [dx, dy]);
    }
    const releasePointer = event => {
      activeTouchIds.delete(event.pointerId);
      if (event.type === 'pointercancel') {
        deliveredTouches.delete(event.pointerId);
        if (legacyRelease?.id === event.pointerId) legacyRelease = null;
      }
      if (soloDirection?.id === event.pointerId) endSolo();
      const contact = activateContact;
      if (contact?.id === event.pointerId) {
        if (event.type === 'pointercancel' || (event.type === 'lostpointercapture' && contact.releasedAt === null)) {
          activateContact = null;
        } else if (event.type === 'pointerup') {
          if (event.target.closest?.(ACTIVATE) !== contact.button) activateContact = null;
          else {
            contact.releasedAt = event.timeStamp;
            const nearby = Math.hypot(event.clientX - contact.x, event.clientY - contact.y) < DRAG_CLICK_SLOP_PX;
            if (contact.overlap && !contact.dragged && nearby && event.isTrusted && event.pointerType === 'touch' &&
                scope() === 'game' && !panel.hidden && !contact.button.disabled &&
                panel.ownerDocument.elementFromPoint?.(event.clientX, event.clientY)?.closest(ACTIVATE) === contact.button) {
              // The browser can omit Click after a second touch, even when this finger completes a tap.
              const release = { button: contact.button, id: contact.id, at: event.timeStamp,
                x: event.clientX, y: event.clientY };
              deliveredTouches.set(contact.id, release);
              if (deliveredTouches.size > RECENT_ACTIVATE_RELEASES)
                deliveredTouches.delete(deliveredTouches.keys().next().value);
              legacyRelease = release;
              activateContact = null;
              perform('activate', { touchControl: true });
            }
          }
        }
      }
      if (lookContact?.id === event.pointerId) {
        // As on the canvas, a touch may deliver its last movement on release.
        if (event.type === 'pointerup' && event.pointerType === 'touch') moveLook(event);
        lookContact = null;
      }
      if (!pointers.delete(event.pointerId)) return;
      updateTouchAxes();
      syncGrip();
    };
    listen(view, 'pointerup', releasePointer);
    listen(view, 'pointercancel', releasePointer);
    listen(panel, 'lostpointercapture', releasePointer);
    listen(panel, 'click', event => {
      if (scope() !== 'game') return;
      const key = event.target.closest('button[data-control]');
      if (!key) return;
      if (!key.matches(ACTIVATE) || event.detail === 0) {
        perform(key.dataset.control);
        return;
      }
      // Ignore the echo before examining any newer contact on this button.
      if (event.isTrusted) {
        const sent = event.pointerType === 'touch' ? deliveredTouches.get(event.pointerId) : null;
        if (sent?.button === key && event.timeStamp >= sent.at) return;
        if (legacyRelease?.button === key && (!event.pointerType || event.pointerType === 'mouse') &&
            event.sourceCapabilities?.firesTouchEvents === true &&
            event.timeStamp >= legacyRelease.at && event.timeStamp - legacyRelease.at < ACTIVATE_CLICK_GRACE_MS &&
            Math.hypot(event.clientX - legacyRelease.x, event.clientY - legacyRelease.y) <= 1) return;
      }
      // Some browsers follow a single touch release with a MouseEvent.
      const contact = activateContact;
      const releasedHere = contact?.button === key && contact.releasedAt !== null;
      const recentRelease = releasedHere && event.timeStamp >= contact.releasedAt &&
        event.timeStamp - contact.releasedAt < 1000;
      const matchingTouch = event.pointerType === 'touch' &&
        (event.pointerId === undefined || event.pointerId === contact?.id);
      if (releasedHere && (matchingTouch || (!event.pointerType && recentRelease))) {
        activateContact = null;
        perform('activate', { touchControl: true });
      } else perform('activate');
    });
  }

  function performFromGamepad(action, value) {
    endSolo();
    onGamepadInput?.();
    perform(action, value);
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
      if (mode === 'panel' && (pressed('back') || pressed('pause'))) performFromGamepad('back');
      if (mode === 'menu' && (pressed('activate') || pressed('back') || pressed('pause'))) performFromGamepad('pause');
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
    if (changePanel) performFromGamepad(changePanel);
    else {
      padAxes = x || y ? {x, z: -y} : REST;
      if (padAxes !== REST) performFromGamepad('intent');
      if (lookX || lookY) performFromGamepad('look', [lookX * seconds * LOOK_PIXELS_PER_SECOND, lookY * seconds * LOOK_PIXELS_PER_SECOND]);
      for (const action of ['previousLimb','nextLimb','previous','next','up','down','activate','view']) {
        if (pressed(action)) performFromGamepad(action);
      }
      if (pressed('grip')) onGamepadInput?.();
      padGrip = buttons[BUTTON.grip] === true;
      syncGrip();
    }
    previous = buttons;
  }

  return {
    poll,
    cancel,
    soloDirection() { return soloDirection; },
    gripControls(canvasSpace) {
      if (!grip) return null;
      const held = [];
      for (const {action, source} of pointers.values()) {
        if (action === 'grip') held.push(source);
      }
      if (padGrip) held.push('gamepad');
      if (canvasSpace) held.push('Space');
      return held;
    },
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

// A scrollable status strip owns its navigation keys just like the area card.
export function syncReadingColumn(view, root) {
  const column = root?.querySelector?.('.ns-hud-col');
  if (!column) return;
  const active = root.getAttribute('data-ns-read') === 'more' && (
    (root.hasAttribute('data-ns-compact-touch') &&
     view.matchMedia?.('(orientation: portrait) and (min-height: 540px) and (max-width: 440px)')?.matches) ||
    (root.querySelector?.('#ns-device-touch:not([hidden])') &&
     view.matchMedia?.('(orientation: landscape) and (min-width: 540px) and (max-width: 700px) and (min-height: 310px) and (max-height: 380px), (orientation: landscape) and (min-width: 700px) and (max-width: 960px) and (min-height: 360px) and (max-height: 460px)')?.matches));
  if (active) {
    column.setAttribute('data-ns-info', '');
    column.setAttribute('role', 'region');
    column.setAttribute('aria-label', 'Game status, area colours and sources');
    column.setAttribute('tabindex', '0');
  } else {
    for (const k of ['tabindex','role','aria-label','data-ns-info']) column.removeAttribute(k);
  }
}

/** Keep the five primary controls in place while short portrait phones show more actions. */
export function bindCompactTouchLayout(view, panel, listen) {
  const more = panel?.querySelector('#ns-touch-more');
  const options = panel?.querySelector('#ns-touch-options');
  const size = view.matchMedia?.('(min-width: 312px) and (max-width: 440px) and (orientation: portrait)');
  if (!more || !options || !size) return null;

  const primary = '[data-look-pad], [data-hold="forward"], [data-hold="back"], [data-control="activate"], [data-hold="grip"]';
  const secondary = [...panel.querySelectorAll('.ns-device-motion button, .ns-device-actions button')].filter(button => !button.matches(primary));
  const homes = secondary.map(button => {
    const spot = panel.ownerDocument.createComment('touch control');
    button.before(spot);
    return spot;
  });
  const held = new Map();
  const moreTouches = new Map();
  let moreTouchRelease = null;
  let compact = false;
  let deferredClose = false;
  let disposed = false;

  function expand(open) {
    if (!open && [...held.values()].some(button => options.contains(button))) {
      deferredClose = true;
      return;
    }
    deferredClose = false;
    options.hidden = !open;
    more.setAttribute('aria-expanded', String(open));
  }
  function arrange() {
    if (disposed || held.size || compact === size.matches) return;
    const focused = panel.ownerDocument.activeElement;
    compact = size.matches;
    panel.toggleAttribute('data-compact-tray', compact);
    panel.closest('.ns-app')?.toggleAttribute('data-ns-compact-touch', compact);
    syncReadingColumn(view, panel.closest('.ns-app'));
    panel.ownerDocument.documentElement.toggleAttribute('data-ns-short-tray', compact);
    more.hidden = !compact;
    expand(false);
    secondary.forEach((button, i) => compact ? options.append(button) : homes[i].after(button));
    if (secondary.includes(focused)) (compact ? more : focused).focus({ preventScroll: true });
    else if (!compact && focused === more) panel.querySelector('[data-look-pad]')?.focus({ preventScroll: true });
  }
  function released(key) {
    if (!held.delete(key)) return;
    if (deferredClose) expand(false);
    arrange();
  }
  listen(panel, 'pointerdown', event => {
    const button = event.target.closest?.('button');
    if (button) held.set(event.pointerId, button);
  }, true);
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    listen(view, type, event => released(event.pointerId), true);
  }
  listen(panel, 'keydown', event => {
    const button = event.target.closest?.('button');
    if (button && (event.code === 'Space' || event.code === 'Enter' || event.code === 'NumpadEnter')) held.set(event.code, button);
  });
  listen(view, 'keyup', event => released(event.code), true);
  // A hidden page can lose the release event without first losing window focus.
  function cancelContacts() {
    held.clear();
    moreTouches.clear();
    moreTouchRelease = null;
    expand(false);
    arrange();
  }
  listen(view, 'blur', cancelContacts);
  listen(view, 'pagehide', cancelContacts);
  listen(panel.ownerDocument, 'visibilitychange', () => { if (panel.ownerDocument.hidden) cancelContacts(); });
  // A second finger can finish a tap without producing a compatibility click.
  // Keep ordinary single-touch, mouse and keyboard activation on the native button.
  listen(more, 'pointerdown', event => {
    if (event.sourceCapabilities?.firesTouchEvents !== true) moreTouchRelease = null;
  });
  listen(panel, 'touchstart', event => {
    if (!compact || panel.hidden) return;
    for (const touch of event.changedTouches) {
      if (more.contains(touch.target)) {
        moreTouches.set(touch.identifier, { x: touch.clientX, y: touch.clientY, chord: false, dragged: false });
      }
    }
    if (event.touches.length > 1) {
      for (const contact of moreTouches.values()) contact.chord = true;
    }
  }, { passive: true });
  listen(more, 'touchmove', event => {
    for (const touch of event.changedTouches) {
      const contact = moreTouches.get(touch.identifier);
      if (contact && Math.hypot(touch.clientX - contact.x, touch.clientY - contact.y) >= DRAG_CLICK_SLOP_PX) {
        contact.dragged = true;
      }
    }
  }, { passive: true });
  listen(more, 'pointercancel', () => moreTouches.clear());
  listen(more, 'touchcancel', event => {
    for (const touch of event.changedTouches) moreTouches.delete(touch.identifier);
  });
  listen(more, 'touchend', event => {
    for (const touch of event.changedTouches) {
      const contact = moreTouches.get(touch.identifier);
      moreTouches.delete(touch.identifier);
      if (!contact?.chord || !event.cancelable) continue;
      // Prevent the native click on browsers that also synthesize one for this touch.
      event.preventDefault();
      moreTouchRelease = { at: view.performance.now(), x: touch.clientX, y: touch.clientY };
      const distance = Math.hypot(touch.clientX - contact.x, touch.clientY - contact.y);
      if (!contact.dragged && distance < DRAG_CLICK_SLOP_PX && compact && !panel.hidden &&
          more.contains(panel.ownerDocument.elementFromPoint(touch.clientX, touch.clientY))) {
        expand(options.hidden);
      }
    }
  }, { passive: false });
  listen(more, 'click', event => {
    // WebKit can still deliver a mouse click when the primary finger of a chord lifts last.
    // A new pointer press clears the release record. Keyboard and accessibility clicks have detail 0.
    const last = moreTouchRelease;
    if (last && event.isTrusted && event.detail > 0 && view.performance.now() - last.at < 1000 &&
        Math.abs(event.clientX - last.x) <= 1 && Math.abs(event.clientY - last.y) <= 1) {
      moreTouchRelease = null;
      return;
    }
    expand(options.hidden);
  });
  listen(view, 'keydown', event => {
    if (event.key === 'Escape' && !panel.hidden && !options.hidden && !panel.ownerDocument.querySelector('dialog[open]')) {
      event.preventDefault();
      event.stopImmediatePropagation();
      expand(false);
      more.focus({ preventScroll: true });
    }
  }, true);
  listen(view, 'resize', () => syncReadingColumn(view, panel.closest('.ns-app')));
  listen(size, 'change', arrange);
  arrange();
  return () => {
    if (disposed) return;
    disposed = true;
    held.clear();
    moreTouches.clear();
    expand(false);
    secondary.forEach((button, i) => { homes[i].after(button); homes[i].remove(); });
    more.hidden = true;
    panel.removeAttribute('data-compact-tray');
    panel.closest('.ns-app')?.removeAttribute('data-ns-compact-touch');
    syncReadingColumn(view, panel.closest('.ns-app'));
    panel.ownerDocument.documentElement.removeAttribute('data-ns-short-tray');
  };
}
