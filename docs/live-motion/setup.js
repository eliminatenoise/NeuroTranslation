// The single game window owns permission, tracking, recording and teardown.
(() => {
  const launch = document.querySelector('#launch');
  const fallback = launch.querySelector('a');
  const game = new URL(fallback.href);
  const args = new URL(location.href).searchParams;
  if (args.get('edition') === 'lite') game.searchParams.set('edition', 'lite');
  if (args.get('graphics') === 'software') game.searchParams.set('graphics', 'software');
  fallback.href = game.href;
  if (!window.isSecureContext || game.origin !== location.origin ||
      !['http:', 'https:'].includes(location.protocol) || window.top !== window) {
    document.querySelector('#state').textContent = 'Open the game in its own browser tab over HTTPS to use a camera.';
    return;
  }
  const frame = document.createElement('iframe');
  frame.title = 'NeuroSurge';
  frame.allow = "camera 'self'; microphone 'none'; fullscreen 'self'; gamepad 'self'";
  frame.src = game.href;
  // Keep a real viewport during boot so the game can choose its pixel density.
  frame.style.visibility = 'hidden';

  // Stop watching as soon as the player takes over. Never reopen a dismissed panel.
  let observer;
  function end() {
    observer?.disconnect();
    observer = null;
    frame.removeEventListener('load', loaded);
    document.removeEventListener('visibilitychange', ready);
    window.removeEventListener('pagehide', end);
  }
  // The normal recorder's Dismiss action removes an unnamed take.
  // Make the game's own naming and download controls available before dismissal.
  function keepTake(doc, panel) {
    const box = panel.querySelector('#ns-motion-camera-feedback');
    const chat = doc.getElementById('ns-chat-open');
    const names = doc.querySelector('details[data-named-takes]');
    const name = doc.getElementById('ns-take-name');
    if (!box) return;
    const replay = [...box.querySelectorAll('button')].find(b => b.textContent === 'Replay take');
    if (!replay || !chat || !names || !name) return;
    const save = doc.createElement('button');
    save.textContent = 'Name and download';
    save.type = 'button';
    save.style.minHeight = '44px';
    const note = doc.createElement('p');
    note.textContent = 'Dismiss clears the last take. Download it first to keep a copy.';
    const actions = replay.parentElement.parentElement;
    actions.classList.add('take-controls');
    save.dataset.collect = '';
    let showResult = false;
    const reflect = () => {
      const active = panel.querySelector('video')?.srcObject;
      panel.toggleAttribute('data-compact', doc.getElementById('ns-motion-camera-setup').hidden);
      actions.toggleAttribute('data-empty', !active && replay.disabled && !actions.querySelector('[role=status]')?.textContent);
      const available = !replay.disabled && replay.textContent === 'Replay take' &&
        !replay.closest('[hidden]') && !panel.querySelector('video')?.srcObject;
      save.hidden = note.hidden = !available;
      // The preview disappears on Finish. Keep replay and save together in the visible part
      // of the sheet, without moving keyboard focus or scrolling the game.
      if (available && !showResult) {
        const room = panel.getBoundingClientRect();
        const top = box.getBoundingClientRect().top;
        const result = save.getBoundingClientRect();
        if (top < room.top || result.bottom > room.bottom) {
          const start = result.bottom - top > room.height - 24
            ? replay.getBoundingClientRect().top : top;
          panel.scrollTop += start - room.top - 12;
        }
      }
      showResult = available;
    };
    save.addEventListener('click', () => {
      if (replay.disabled || chat.disabled || save.hidden || panel.hidden) return;
      chat.click();
      if (!names.closest('dialog[open]') || names.hidden) return;
      names.open = true;
      name.focus();
      name.scrollIntoView({block: 'center'});
    });
    replay.after(save);
    replay.parentElement.after(note);
    reflect();
    const watch = new MutationObserver(reflect);
    watch.observe(replay, {attributes: true, attributeFilter: ['disabled'], childList: true});
    watch.observe(actions.querySelector('[role=status]'), {childList: true});
    watch.observe(replay.parentElement.querySelector('button'), {attributes: true, attributeFilter: ['disabled']});
    for (const node of [panel, box, actions, doc.getElementById('ns-motion-camera-setup'), panel.querySelector('video').parentElement]) {
      watch.observe(node, {attributes: true, attributeFilter: ['hidden']});
    }
  }
  function ready() {
    if (document.hidden || !observer) return;
    let doc;
    try { doc = frame.contentDocument; } catch { end(); return; }
    const app = doc?.getElementById('ns-app');
    const control = doc?.getElementById('ns-camera-open');
    if (app?.dataset.nsPhase !== 'playing' || !control || control.disabled) return;
    end();
    if (doc.querySelector('#ns-motion-camera:not([hidden]), dialog[open]')) return;
    // Only open setup. The user must choose Start camera in the game.
    control.click();
    const panel = doc.getElementById('ns-motion-camera');
    if (!panel || panel.hidden) return;
    if (args.get('hands') === '1') {
      const follow = panel.querySelector('option[value="bodyAndHands"]')?.parentElement;
      if (follow?.tagName === 'SELECT') {
        follow.value = 'bodyAndHands';
        follow.dispatchEvent(new frame.contentWindow.Event('change', {bubbles: true}));
      }
    }
    keepTake(doc, panel);
    panel.scrollTop = 0;
    panel.focus({preventScroll: true});
  }
  function loaded() {
    observer?.disconnect();
    const doc = frame.contentDocument;
    if (!doc?.getElementById('ns-app')) {
      end();
      frame.remove();
      launch.hidden = false;
      document.querySelector('#state').textContent = 'NeuroSurge could not open here. Your camera is off.';
      return;
    }
    const sheet = doc.createElement('link');
    sheet.rel = 'stylesheet';
    sheet.href = new URL('./recorder.css', location.href).href;
    doc.head.append(sheet);
    launch.hidden = true;
    frame.style.visibility = 'visible';
    const stop = () => end();
    for (const action of ['keydown', 'pointerdown']) doc.addEventListener(action, stop, {capture: true, once: true});
    observer = new MutationObserver(ready);
    observer.observe(doc.getElementById('ns-app'), {attributes: true, attributeFilter: ['data-ns-phase']});
    const control = doc.getElementById('ns-camera-open');
    if (control) observer.observe(control, {attributes: true, attributeFilter: ['disabled']});
    ready();
  }
  document.addEventListener('visibilitychange', ready);
  window.addEventListener('pagehide', end);
  frame.addEventListener('load', loaded);
  document.body.append(frame);
})();
