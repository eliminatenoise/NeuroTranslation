/* Choose a renderer before either the mesh loader or the detailed module graph starts. */
(() => {
  'use strict';
  const address = new URL(location.href);
  const option = address.searchParams.get('graphics');
  const interruptedKey = 'neurosurge.detail-start';
  let previousStart = 0;
  try { previousStart = Number(localStorage.getItem(interruptedKey)); } catch { /* Storage can be unavailable. */ }

  const handheld = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent)
    || (navigator.maxTouchPoints > 1 && /Macintosh/i.test(navigator.userAgent))
    || (matchMedia('(pointer:coarse)').matches && Math.min(innerWidth, innerHeight) <= 900);
  const limitedMemory = navigator.deviceMemory > 0 && navigator.deviceMemory <= 4;
  const interrupted = previousStart > 0 && Date.now() - previousStart < 24 * 60 * 60 * 1000;
  const compactURL = new URL('../../mobile/index.html', address);
  compactURL.search = address.search;
  compactURL.searchParams.delete('graphics');
  if (option === 'compact' || (option !== 'detail' && (handheld || limitedMemory || interrupted))) {
    location.replace(compactURL.href);
    return;
  }

  if (option === 'detail') {
    address.searchParams.delete('graphics');
    try { history.replaceState(history.state, '', address.href); } catch { /* Navigation still works. */ }
  }
  try { localStorage.setItem(interruptedKey, String(Date.now())); } catch { /* No storage required. */ }
  const start = () => {
    const app = document.getElementById('ns-app');
    let timer;
    const escapeLink = document.getElementById('ns-compact-recovery');
    if (escapeLink) escapeLink.href=compactURL.href;
    const acknowledge = () => {
      if (app?.dataset.nsPhase !== 'playing') return;
      if (escapeLink) escapeLink.hidden=true;
      clearTimeout(timer);
      timer = setTimeout(() => {
        try { localStorage.removeItem(interruptedKey); } catch { /* Optional storage. */ }
        observer.disconnect();
      }, 2500);
    };
    const observer = new MutationObserver(acknowledge);
    if (app) observer.observe(app, {attributes:true, attributeFilter:['data-ns-phase']});
    for (const sheet of document.querySelectorAll('link[data-ns-style]')) {
      sheet.rel = 'stylesheet';
      sheet.href = sheet.dataset.nsStyle;
    }
    document.getElementById('ns-canvas')?.addEventListener('webglcontextlost',()=>{
      if (escapeLink) escapeLink.hidden=false;
      try {localStorage.setItem(interruptedKey,String(Date.now()));} catch {}
    });
    const recovery = document.getElementById('ns-compact-link');
    if (recovery) recovery.href = compactURL.href;
    function module(src, needed = false) {
      const script = document.createElement('script');
      script.type = 'module';
      script.src = src;
      if (needed) script.dataset.nsNeeded = '';
      script.addEventListener('error', () => {
        if (recovery) {
          recovery.hidden = false;
          recovery.textContent = 'Open the compact game';
        }
      });
      document.body.append(script);
      return script;
    }
    module('../src/ns-load-guard.mjs');
    const early = module('./early-load.mjs');
    const launch = () => module('./eye-view-r558.mjs', true);
    early.addEventListener('load', launch, {once:true});
    early.addEventListener('error', launch, {once:true});
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true});
  else start();
})();
