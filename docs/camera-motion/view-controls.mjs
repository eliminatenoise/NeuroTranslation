// Each standalone download includes this module so its controls work offline.
export function bindMovementView(
  canvas,
  { orbit, draw, home, resetButton, pick, enabled = () => true, signal }
) {
  const doc = canvas.ownerDocument;
  const state = { zoom: 1, panX: 0, panY: 0 };
  const pointers = new Map();
  let panMode = false;
  let tap = null;
  const oldTouchAction = canvas.style.touchAction;
  const oldTabIndex = canvas.getAttribute('tabindex');
  canvas.tabIndex = 0;
  canvas.style.touchAction = 'none';
  const coarsePointer = doc.defaultView.matchMedia('(any-pointer: coarse)').matches;
  const resetSize = resetButton && [resetButton.style.minHeight, resetButton.style.minWidth];
  function sizeTouchButton(button) {
    if (coarsePointer) {
      button.style.minHeight = '44px';
      button.style.minWidth = '44px';
    }
  }
  if (resetButton) sizeTouchButton(resetButton);
  const group = doc.createElement('div');
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', '3D view controls');
  group.style.cssText =
    'display:flex;align-items:center;gap:.4rem;flex-wrap:wrap;margin:.35rem 0';
  canvas.after(group);
  const listen = (node, type, fn, options = {}) =>
    node.addEventListener(type, fn, { ...options, signal });
  function action(text, fn) {
    const button = doc.createElement('button');
    button.type = 'button';
    sizeTouchButton(button);
    button.textContent = text;
    listen(button, 'click', () => {
      if (enabled()) fn();
    });
    group.append(button);
    return button;
  }
  const pan = action('Pan', () => setPan(!panMode));
  function setPan(active) {
    panMode = active;
    pan.setAttribute('aria-pressed', String(panMode));
  }
  pan.setAttribute('aria-pressed', 'false');
  const out = doc.createElement('output');
  out.setAttribute('aria-label', 'View magnification');
  out.textContent = '100%';
  function magnify(amount, anchor) {
    const next = Math.max(0.4, Math.min(6, state.zoom * amount));
    const ratio = next / state.zoom;
    if (anchor) {
      const box = canvas.getBoundingClientRect();
      const x = anchor.x - box.left - box.width / 2,
        y = anchor.y - box.top - box.height / 2;
      state.panX = x - ratio * (x - state.panX);
      state.panY = y - ratio * (y - state.panY);
    }
    state.zoom = next;
    out.textContent = Math.round(next * 100) + '%';
  }
  action('Zoom out', () => {
    magnify(1 / 1.25);
    draw();
  });
  group.append(out);
  action('Zoom in', () => {
    magnify(1.25);
    draw();
  });
  function resetOffsets() {
    tap = null;
    state.zoom = 1;
    state.panX = 0;
    state.panY = 0;
    setPan(false);
    out.textContent = '100%';
    pointers.clear();
  }
  function reset() {
    resetOffsets();
    home();
  }
  if (resetButton) listen(resetButton, 'click', reset);
  else action('Reset view', reset);
  const help = doc.createElement('details'),
    summary = doc.createElement('summary'),
    description = doc.createElement('div');
  summary.textContent = 'View controls';
  description.textContent =
    'Drag to rotate. To move the view, select Pan or hold Shift while dragging. Touchscreens also support two-finger pan and pinch. Scroll to zoom. On the keyboard, focus the view and use arrows to rotate, Shift + arrows to pan, + or − to zoom, and Home to reset.';
  help.append(summary, description);
  group.append(help);
  listen(
    canvas,
    'wheel',
    (e) => {
      if (!enabled() || e.metaKey || e.ctrlKey || e.deltaY === 0) return;
      e.preventDefault();
      const unit =
        e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1;
      magnify(
        Math.exp(Math.max(-0.9, Math.min(0.9, -e.deltaY * unit * 0.002))),
        { x: e.clientX, y: e.clientY }
      );
      draw();
    },
    { passive: false }
  );
  // The canvas handles movement through pointer events. Without this guard a fast
  // touch drag can suppress the next tap on a control in mobile Chromium.
  listen(canvas, 'touchstart', (e) => {
    if (enabled() && e.cancelable) e.preventDefault();
  }, { passive: false });
  listen(canvas, 'pointerdown', (e) => {
    if (
      !enabled() ||
      (e.button !== 0 && e.button !== 1 && e.button !== 2) ||
      pointers.size >= 2
    )
      return;
    e.preventDefault();
    canvas.focus({ preventScroll: true });
    canvas.setPointerCapture(e.pointerId);
    // A small finger wobble must not change the camera when picking a point.
    tap = pick && e.button === 0 && !e.shiftKey && !pointers.size
      ? {id:e.pointerId, x:e.clientX, y:e.clientY, slop:e.pointerType === 'touch' ? 7 : 3}
      : null;
    // A finger remaining after a pinch still moves the view without changing the projection.
    if (pointers.size) for (const p of pointers.values()) p.pan = true;
    pointers.set(e.pointerId, {
      x: e.clientX,
      y: e.clientY,
      pan: pointers.size > 0 || e.button !== 0 || e.shiftKey || panMode
    });
  });
  listen(canvas, 'pointermove', (e) => {
    const old = pointers.get(e.pointerId);
    if (!old) return;
    if (!enabled()) {
      pointers.clear();
      return;
    }
    if (tap && tap.id === e.pointerId) {
      if (Math.hypot(e.clientX-tap.x, e.clientY-tap.y) <= tap.slop) return;
      tap = null;
    }
    const next = { ...old, x: e.clientX, y: e.clientY };
    const dx = next.x - old.x,
      dy = next.y - old.y;
    if (!dx && !dy) return;
    if (pointers.size === 2) {
      const other = [...pointers.entries()].find(
        ([id]) => id !== e.pointerId
      )[1];
      const before = Math.hypot(old.x - other.x, old.y - other.y),
        after = Math.hypot(next.x - other.x, next.y - other.y);
      if (before > 1 && after > 1)
        magnify(after / before, {
          x: (old.x + other.x) / 2,
          y: (old.y + other.y) / 2
        });
      state.panX += dx / 2;
      state.panY += dy / 2;
      draw();
    } else if (old.pan || e.shiftKey) {
      state.panX += dx;
      state.panY += dy;
      draw();
    } else orbit(dx * 0.5, dy * 0.35);
    pointers.set(e.pointerId, next);
  });
  listen(canvas, 'pointerup', (e) => {
    if (!tap || e.pointerId !== tap.id || !pointers.has(e.pointerId)) return;
    if (enabled() && Math.hypot(e.clientX-tap.x, e.clientY-tap.y) <= tap.slop) pick(e);
    tap = null;
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'])
    listen(canvas, type, (e) => pointers.delete(e.pointerId));
  listen(canvas, 'contextmenu', (e) => e.preventDefault());
  listen(canvas, 'keydown', (e) => {
    if (!enabled() || e.ctrlKey || e.altKey || e.metaKey) return;
    const arrows = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, 1],
      ArrowDown: [0, -1]
    };
    if (arrows[e.key]) {
      e.preventDefault();
      const [x, y] = arrows[e.key];
      if (e.shiftKey) {
        state.panX += 24 * x;
        state.panY -= 24 * y;
        draw();
      } else orbit(x * 6, y * 6);
    } else if (['+', '=', '-', '_'].includes(e.key)) {
      e.preventDefault();
      magnify(e.key === '+' || e.key === '=' ? 1.25 : 0.8);
      draw();
    } else if (e.key === 'Home') {
      e.preventDefault();
      reset();
    }
  });
  signal?.addEventListener(
    'abort',
    () => {
      pointers.clear();
      group.remove();
      if (resetButton && coarsePointer) [resetButton.style.minHeight, resetButton.style.minWidth] = resetSize;
      canvas.style.touchAction = oldTouchAction;
      if (oldTabIndex === null) canvas.removeAttribute('tabindex');
      else canvas.setAttribute('tabindex', oldTabIndex);
    },
    { once: true }
  );
  function frameImage(zoom, panX, panY, panActive = false) {
    resetOffsets();
    magnify(zoom);
    state.panX = panX;
    state.panY = panY;
    setPan(panActive);
    draw();
  }
  return { state, get panMode() { return panMode; }, resetOffsets, frameImage, cancel: () => pointers.clear() };
}
