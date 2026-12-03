// Each standalone download includes this module so its controls work offline.
export function bindMovementView(
  canvas,
  { orbit, draw, home, resetButton, enabled = () => true, signal, selectPoint, pointName }
) {
  const doc = canvas.ownerDocument;
  const state = { zoom: 1, panX: 0, panY: 0 };
  const pointers = new Map();
  let panMode = false;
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
  const pan = action('Pan', () => {
    panMode = !panMode;
    pan.setAttribute('aria-pressed', String(panMode));
  });
  pan.className = 'movement-pan';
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
    state.zoom = 1;
    state.panX = 0;
    state.panY = 0;
    panMode = false;
    pan.setAttribute('aria-pressed', 'false');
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
    'Press Tab to reach Pan, then press Space to turn it on. Keep focus on Pan and use the arrow keys to move the view. Press Space again to turn it off. When the model view has focus, arrows rotate with Pan off and move the view with Pan on. Shift + arrow moves the view in either mode. Use + or − to zoom and Home to reset. Point to a marker to see its name and position. Click or tap to select it, or use the marker menu with a keyboard. Click a word in the page text to underline it. Escape clears the underline. Drag to rotate with Pan off. Turn Pan on or hold Shift while dragging to move the view. On a touchscreen, use two fingers to pan or pinch. Scroll to zoom.';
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
    const touch = e.pointerType === 'touch';
    const other = pointers.values().next().value;
    const joinsTouch = touch && other?.touch === true;
    // A contact used for a pinch may move while the reader lifts their fingers.
    if (joinsTouch) other.singlePointerDrag = false;
    pointers.set(e.pointerId, {
      x: e.clientX,
      y: e.clientY,
      pan: e.button !== 0 || e.shiftKey || panMode,
      touch,
      singlePointerDrag: !joinsTouch
    });
  });
  listen(canvas, 'pointermove', (e) => {
    const old = pointers.get(e.pointerId);
    if (!old) return;
    if (!enabled()) {
      pointers.clear();
      return;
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
    } else if (old.singlePointerDrag) {
      if (old.pan || e.shiftKey) {
        state.panX += dx;
        state.panY += dy;
        draw();
      } else orbit(dx * 0.5, dy * 0.35);
    }
    pointers.set(e.pointerId, next);
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'])
    listen(canvas, type, (e) => pointers.delete(e.pointerId));
  listen(canvas, 'contextmenu', (e) => e.preventDefault());
  const arrows = {
    ArrowLeft: [-1, 0],
    ArrowRight: [1, 0],
    ArrowUp: [0, 1],
    ArrowDown: [0, -1]
  };
  function cameraKey(e) {
    if (!enabled() || e.ctrlKey || e.altKey || e.metaKey) return;
    const direction = Object.hasOwn(arrows, e.key) ? arrows[e.key] : null;
    if (e.currentTarget === pan && (!panMode || !direction)) return;
    if (direction) {
      e.preventDefault();
      const [x, y] = direction;
      if (panMode || e.shiftKey) {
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
  }
  listen(canvas, 'keydown', cameraKey);
  listen(pan, 'keydown', cameraKey);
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
  const showPoints = bindLandmarkInspection(canvas, group, {selectPoint, pointName, signal});
  return { state, showPoints, resetOffsets, cancel: () => pointers.clear() };
}

// Screen positions come from the same camera and visible layers used by the renderer.
function bindLandmarkInspection(canvas, group, {selectPoint, pointName, signal}) {
  const doc = canvas.ownerDocument;
  const win = doc.defaultView;
  bindReadingMark(doc, signal);
  const viewport = doc.createElement('div');
  viewport.className = 'landmark-window';
  canvas.before(viewport);
  viewport.append(canvas);
  const overlay = doc.createElement('div');
  overlay.className = 'landmark-overlay';
  overlay.setAttribute('aria-hidden', 'true');
  const ring = doc.createElement('i'), caption = doc.createElement('span');
  ring.className = 'landmark-ring';
  caption.className = 'landmark-caption';
  overlay.append(ring, caption);
  viewport.append(overlay);
  const style = doc.createElement('style');
  style.textContent = `
    .landmark-window {position:relative; min-width:0}
    .landmark-overlay {position:absolute; inset:0; overflow:hidden; pointer-events:none}
    .landmark-ring {position:absolute;width:20px;height:20px;border:1px solid #f1e0a6;border-radius:50%;transform:translate(-50%,-50%);box-shadow:0 0 4px #181d25}
    .landmark-ring::after {content:'';position:absolute;inset:-3px;border-radius:50%;box-shadow:0 0 7px 2px #eed28e88;animation:landmark-breathe 4.8s ease-in-out infinite}
    @keyframes landmark-breathe {0%,100%{opacity:.2;transform:scale(.85)} 50%{opacity:.85;transform:scale(1.15)}}
    .landmark-window[data-glow="off"] .landmark-ring::after {display:none}
    .landmark-caption {position:absolute;box-sizing:border-box;padding:.3rem .48rem;background:#111c23;color:#f1f5ef;border:1px solid #a4b3ab;border-radius:.3rem;font:500 12px/1.35 system-ui,sans-serif;white-space:normal;text-align:left;max-width:min(20rem,calc(100% - 8px))}
    .landmark-overlay [hidden] {display:none}
    @media(prefers-reduced-motion:reduce){.landmark-ring::after{animation:none;opacity:.35}}
    @media(any-pointer:fine){.landmark-window canvas[data-over-landmark]{cursor:crosshair}
      :where(a,button,summary,label[for]):hover{text-decoration:underline;text-underline-offset:.18em}}
  `;
  viewport.prepend(style);
  const glow = doc.createElement('button');
  glow.type = 'button';
  glow.textContent = 'Marker glow';
  glow.setAttribute('aria-pressed','true');
  if (win.matchMedia('(any-pointer:coarse)').matches) glow.style.minHeight = '44px';
  group.append(glow);
  const on = (node,type,fn) => node.addEventListener(type,fn,{signal});
  on(glow,'click',() => {
    const active = glow.getAttribute('aria-pressed') !== 'true';
    glow.setAttribute('aria-pressed',String(active));
    viewport.dataset.glow = active ? 'on' : 'off';
    paint();
  });
  let points = [], selected = -1, hover = null, pinned = null, drag = null;
  const markerTapDistance = 5;
  const key = p => p.index+'|'+p.layer;
  function nearest(e) {
    const box=canvas.getBoundingClientRect(), x=e.clientX-box.left, y=e.clientY-box.top;
    const radius=e.pointerType==='touch'?22:11;
    let pick=null, best=radius*radius;
    for(const p of points) {
      const [px,py,pz]=p.screen;
      const distance=(px-x)**2+(py-y)**2;
      if(distance<best || (distance===best && pz>(pick?.screen[2] ?? -Infinity))) {
        pick=p; best=distance;
      }
    }
    return pick;
  }
  function paint() {
    const p=points.find(v=>key(v)===hover) ?? points.find(v=>key(v)===pinned)
      ?? (selected>=0 ? points.find(v=>v.index===selected) : points[0]);
    const inspect=p && (key(p)===hover || key(p)===pinned);
    ring.hidden=!p || (!inspect && viewport.dataset.glow==='off');
    caption.hidden=!inspect;
    if(!p) return;
    const [x,y]=p.screen;
    ring.style.left=x+'px'; ring.style.top=y+'px';
    if(!inspect) return;
    const name=pointName(p.index);
    const label=name+' · '+p.layer+' · '+p.xyz.map((v,i)=>'XYZ'[i]+' '+v.toFixed(1)).join(' / ')+' mm';
    if(caption.textContent!==label) caption.textContent=label;
    const w=viewport.clientWidth, h=viewport.clientHeight;
    caption.style.left=Math.max(4,Math.min(w-caption.offsetWidth-4,x+14))+'px';
    caption.style.top=Math.max(4,Math.min(h-caption.offsetHeight-4,y>caption.offsetHeight+14?y-caption.offsetHeight-10:y+14))+'px';
  }
  ring.hidden=caption.hidden=true;
  on(canvas,'pointerdown',e=>{
    if(drag){drag.cancelled=true;return;}
    if(e.isPrimary && e.button===0) drag={id:e.pointerId,x:e.clientX,y:e.clientY,cancelled:e.shiftKey};
  });
  on(canvas,'pointermove',e=>{
    if(drag) {
      if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>markerTapDistance) drag.cancelled=true;
      return;
    }
    if(e.pointerType==='touch' || e.buttons) return;
    const p=nearest(e);
    hover=p?key(p):null;canvas.toggleAttribute('data-over-landmark',!!p);paint();
  });
  // A canvas drag can otherwise leave the browser suppressing the next button click.
  canvas.addEventListener('touchmove', event => {
    if (!event.cancelable || event.targetTouches.length !== 1 || !drag) return;
    const finger = event.targetTouches[0];
    if (Math.hypot(finger.clientX - drag.x, finger.clientY - drag.y) > markerTapDistance) {
      event.preventDefault();
    }
  }, { passive: false, signal });
  on(canvas,'pointerleave',()=>{hover=null;canvas.removeAttribute('data-over-landmark');paint();});
  on(canvas,'pointerup',e=>{
    const tap=drag && e.pointerId===drag.id && !drag.cancelled && Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<=markerTapDistance;
    if(drag?.id===e.pointerId) drag=null;
    if(!tap) return;
    const p=nearest(e);
    pinned=p?key(p):null; hover=null;
    if(p) selectPoint(p.index);
    paint();
  });
  for(const type of ['pointercancel','lostpointercapture']) on(canvas,type,()=>{drag=null;});
  signal?.addEventListener('abort',()=>{viewport.before(canvas);viewport.remove();},{once:true});
  return (next,index)=>{
    points=next; selected=index;
    if(pinned && !points.some(p=>p.index===selected && key(p)===pinned)) pinned=null;
    if(!points.some(p=>key(p)===hover)) hover=null;
    paint();
  };
}

// Underline the word under the pointer without wrapping or changing the document text.
function bindReadingMark(doc, signal) {
  const win=doc.defaultView;
  const mark=doc.createElement('i');
  mark.setAttribute('aria-hidden','true');
  mark.className='movement-reading-mark';
  mark.style.cssText='position:fixed;pointer-events:none;z-index:1000;height:2px;background:#dcb176;box-shadow:0 0 2px #493819;border-radius:2px';
  mark.hidden=true;
  doc.body.append(mark);
  let pinned=null, preview=null;
  const on=(node,type,fn,options={})=>node.addEventListener(type,fn,{...options,signal});
  function wordAt(e) {
    if(!e.target.closest?.('body') ||
       e.target.closest('canvas,input,textarea,select,[contenteditable="true"],.landmark-overlay')) return null;
    const pos=doc.caretPositionFromPoint?.(e.clientX,e.clientY);
    const caret=pos?null:doc.caretRangeFromPoint?.(e.clientX,e.clientY);
    const node=pos?.offsetNode ?? caret?.startContainer;
    if(node?.nodeType!==3 || !e.target.contains(node)) return null;
    const offset=pos?.offset ?? caret.startOffset;
    const text=node.textContent;
    for(const result of text.matchAll(/[^\s]+/gu)) {
      if(offset<result.index || offset>result.index+result[0].length) continue;
      const range=doc.createRange();range.setStart(node,result.index);range.setEnd(node,result.index+result[0].length);
      if([...range.getClientRects()].some(r=>e.clientX>=r.left-1 && e.clientX<=r.right+1 && e.clientY>=r.top && e.clientY<=r.bottom)) return range;
    }
    return null;
  }
  function draw() {
    const range=preview??pinned;
    if(!range?.startContainer.isConnected || !doc.getSelection()?.isCollapsed){mark.hidden=true;return;}
    const r=range.getBoundingClientRect();
    if(!r.width || !r.height){mark.hidden=true;return;}
    mark.hidden=false;
    mark.dataset.mode=preview?'hover':'pinned';
    mark.style.left=r.left+'px';mark.style.top=(r.bottom-1)+'px';mark.style.width=r.width+'px';
  }
  on(doc,'pointermove',e=>{
    if(e.buttons || e.pointerType==='touch'){preview=null;draw();return;}
    preview=wordAt(e);draw();
  },{passive:true});
  on(doc,'pointerout',e=>{if(!e.relatedTarget){preview=null;draw();}});
  on(doc,'click',e=>{
    if(e.target.closest?.('a,button,input,textarea,select,label,summary,[contenteditable="true"]')) return;
    const next=wordAt(e);
    const same=next && pinned && next.startContainer===pinned.startContainer && next.startOffset===pinned.startOffset;
    pinned=same?null:next;preview=null;draw();
  });
  on(doc,'keydown',e=>{if(e.key==='Escape'){pinned=preview=null;draw();}});
  on(doc,'scroll',()=>{preview=null;draw();},{capture:true,passive:true});
  on(win,'resize',()=>{preview=null;draw();});
  on(doc,'selectionchange',draw);
  signal?.addEventListener('abort',()=>mark.remove(),{once:true});
}
