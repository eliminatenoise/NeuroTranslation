// Only the opener is needed in normal play. The recording and instrument
// panels are mounted on their first visit and reused for later visits.
export function bindActivityMap({dialog, trigger, canvas, canOpen, pause, resume, getBodyMap, getCurrentRegion, keyboardShortcut = true}) {
  const doc = dialog.ownerDocument, win = doc.defaultView;
  const events = new AbortController();
  const on = (node, type, handler, capture = false) =>
    node.addEventListener(type, handler, {capture, signal: events.signal});
  const button = dialog.querySelector('[data-close]');
  let panels, createPanels, loading, requested, notice, retry;
  let attempts = 0, disposed = false;

  function showRequested() {
    if (disposed || !dialog.open || !requested) return;
    panels ??= createPanels({dialog, getBodyMap, getCurrentRegion, close});
    if (notice) notice.hidden = true;
    dialog.removeAttribute('aria-busy');
    const next = requested;
    requested = null;
    panels.show(next.mode, next.selection, next.first);
  }

  function loadPanels() {
    if (createPanels) { showRequested(); return; }
    if (loading) return;
    if (!notice) {
      notice = doc.createElement('div');
      notice.setAttribute('role', 'status');
      retry = doc.createElement('button');
      retry.type = 'button';
      retry.textContent = 'Retry';
      on(retry, 'click', loadPanels);
      button.after(notice);
    }
    notice.hidden = false;
    notice.textContent = 'Opening activity studies…';
    dialog.setAttribute('aria-busy', 'true');

    const url = new URL('./map-panel.mjs', import.meta.url);
    if (attempts) url.searchParams.set('retry', String(attempts));
    attempts++;
    loading = import(url.href).then(module => {
      createPanels = module.createActivityPanels;
      showRequested();
    }).catch(() => {
      if (disposed || !dialog.open) return;
      dialog.removeAttribute('aria-busy');
      notice.textContent = attempts > 1
        ? 'The studies still cannot open. Reload the game to try again. '
        : 'The activity studies could not open. ';
      notice.append(retry);
      retry.focus();
    }).finally(() => { loading = null; });
  }

  function open(mode = 'recording', selection) {
    if (disposed || dialog.open || !canOpen()) return;
    pause();
    dialog.showModal();
    button.focus();
    requested = {mode, selection, first: true};
    if (loading && notice) {
      notice.hidden = false;
      dialog.setAttribute('aria-busy', 'true');
    }
    loadPanels();
  }

  function switchTab(mode, selection) {
    // A tab click during the first fetch still needs the initial region list.
    requested = {mode, selection, first: requested?.first ?? false};
    loadPanels();
  }

  function close(action = null, returnFocus = true) {
    if (!dialog.open) return;
    requested = null;
    panels?.hide();
    dialog.removeAttribute('aria-busy');
    if (notice) notice.hidden = true;
    dialog.close();
    if (returnFocus) {
      resume(action);
      canvas.focus({preventScroll: true});
    }
  }

  on(trigger, 'click', () => open());
  on(doc, 'ns-open-target-reach', event => open('target-reach', event.detail));
  on(doc, 'ns-open-contact-forecast', event => open('contact-forecast', event.detail?.phase));
  on(doc, 'ns-open-reach-feedback', () => open('reach-feedback'));
  on(doc, 'ns-open-cortical-reach', event=>open('cortical-reach',event.detail?.phase===1?1:0));
  on(doc, 'ns-open-spindle', () => open('spindle'));
  on(doc, 'ns-open-limb-forecast', event => {
    const domain = event.detail?.domain;
    if (domain === 'upper' || domain === 'lower') open('limb', {domain, scalp:event.detail?.scalp === true});
  });
  on(doc, 'ns-open-muscle-motion', event => open('muscle', event.detail?.posture === 1 ? 1 : 0));
  on(doc, 'ns-open-visual-balance', () => open('balance'));
  on(doc, 'ns-open-walking-forecast', () => open('gait'));
  on(doc, 'ns-open-walking-instruction', e => {
    const instruction = e.detail?.instruction;
    if (instruction === 4 || instruction === 5) open('pace', instruction);
  });
  on(doc, 'ns-open-recorded-cortex', () => open('cortex'));
  on(doc, 'ns-open-hand-search', e => {
    if (typeof e.detail?.text !== 'string') return;
    if (dialog.open) switchTab('hand',e.detail.text);
    else open('hand',e.detail.text);
  });
  on(doc, 'ns-open-spatial-replay', e => {
    const id = e.detail?.clipId;
    if (typeof id !== 'string') return;
    if (dialog.open) switchTab('spatial',id);
    else open('spatial',id);
  });
  on(win, 'keydown', e => {
    if (e.isComposing || e.ctrlKey || e.altKey || e.metaKey) return;
    if (dialog.open && e.key === 'Escape') {
      e.preventDefault(); e.stopImmediatePropagation(); close();
    } else if (keyboardShortcut && !dialog.open && e.code === 'KeyM' && !e.repeat && canOpen() &&
        !e.target?.isContentEditable && !e.target?.closest?.('input, textarea, select, button, a[href], dialog[open]')) {
      e.preventDefault(); open();
    }
  }, true);
  for (const type of ['keydown', 'keyup']) on(dialog, type, e => e.stopPropagation());
  on(dialog, 'cancel', e => { e.preventDefault(); close(); });
  on(button, 'click', () => close());
  for (const tab of dialog.querySelectorAll('[data-tab]')) on(tab, 'click', () => switchTab(tab.dataset.tab));
  return () => {
    disposed = true;
    close(null, false);
    panels?.dispose();
    notice?.remove();
    events.abort();
  };
}
