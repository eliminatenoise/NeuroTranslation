import {mobileDisplay} from '../src/ns-mobile-display.mjs';
import {editionOf} from './edition.mjs';

export function installGraphicsRoute(startModules) {
  const address = new URL(location.href);
  const requested = address.searchParams.get('graphics');
  const edition = editionOf(address.searchParams);
  const liteDownload = document.documentElement.dataset.neurosurgeDownload === 'lite';
  const appleHandheld = /iPhone|iPad|iPod/i.test(navigator.userAgent)
    || (navigator.maxTouchPoints > 1 && /Macintosh/i.test(navigator.userAgent));
  const handheld = mobileDisplay(window);
  const lowMemory = navigator.deviceMemory > 0 && navigator.deviceMemory <= 4;
  const prefersCompact = requested === 'software' || requested === 'compact' || requested === 'lightweight' || edition === 'lite' || handheld || lowMemory;
  const compactByDefault = handheld || liteDownload || (requested !== 'detail' && prefersCompact);
  const softwareByDefault = requested === 'software' || ((requested === null || requested === 'lightweight') && (appleHandheld || lowMemory));
  const marker = 'neurosurge.shared-start.v1';
  const options = document.getElementById('ns-start-options');
  const switcher = document.getElementById('ns-compact-link');
  const recovery = document.getElementById('ns-compact-recovery');
  const detailedButton = document.getElementById('ns-start-detailed');
  const onlineFull = 'https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html?edition=full&graphics=detail';
  let started = false;
  let ownedStart = null;
  let lostWebGL = false;

  function interruptedStart() {
    try {
      const record = JSON.parse(sessionStorage.getItem(marker));
      return record && Date.now() >= record.at && Date.now() - record.at < 86400000 ? record : null;
    } catch { return false; }
  }

  function clearMarker() {
    try { sessionStorage.removeItem(marker); } catch { /* Private browsing may disable storage. */ }
  }

  function finishOwnStart() {
    try {
      if (ownedStart !== null && sessionStorage.getItem(marker) === ownedStart) clearMarker();
    } catch { /* The game also runs with session storage disabled. */ }
  }

  function urlFor(profile) {
    if (liteDownload && profile === 'standard') return new URL(onlineFull);
    const url = new URL(location.href);
    for (const key of [...url.searchParams.keys()]) {
      if (key.toLowerCase() === 'edition') url.searchParams.delete(key);
    }
    url.searchParams.set('edition', profile === 'standard' ? 'full' : edition === 'lite' ? 'lite' : 'full');
    url.searchParams.set('graphics', profile === 'standard' ? 'detail' : profile);
    return url;
  }

  function showOptions(message, preferSoftware = false) {
    options.hidden = false;
    document.getElementById('ns-start-message').textContent = message;
    if (!started) document.body.dataset.nsRecovery = 'true';
    document.getElementById(preferSoftware ? 'ns-start-software' : 'ns-start-compact').focus();
  }

  const retryButton = document.getElementById('ns-retry-download');
  async function loadForPlay() {
    retryButton.hidden = true;
    options.hidden = true;
    delete document.body.dataset.nsRecovery;
    try {
      await startModules();
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Loading did not finish.';
      showOptions(message);
      retryButton.hidden = !error?.retryable;
      document.body.dataset.nsRecovery = 'true';
      if (error?.retryable) retryButton.focus();
    }
  }
  retryButton.onclick = loadForPlay;

  function start(profile, explicit = false) {
    if (started || (liteDownload && profile === 'standard')) {
      clearMarker();
      location.assign(urlFor(profile));
      return;
    }
    started = true;
    options.hidden = true;
    delete document.body.dataset.nsRecovery;
    window.__nsGraphicsProfile = !handheld && profile === 'standard' ? 'standard' : 'compact';
    window.__nsDrawingBackend = profile === 'software' ? 'canvas' : 'auto';
    if (explicit || requested !== null) {
      const visible = explicit ? urlFor(profile) : address;
      visible.searchParams.delete('graphics');
      history.replaceState(history.state, '', visible.href);
    }
    ownedStart = JSON.stringify({at:Date.now(), profile, navigation:performance.timeOrigin});
    try { sessionStorage.setItem(marker, ownedStart); } catch {}
    window.addEventListener('neurosurge-stable-play', finishOwnStart, {once:true});
    // A normal navigation may occur while the large game program is still downloading.
    // An abruptly terminated WebContent process cannot run this clean-departure handler.
    window.addEventListener('pagehide', finishOwnStart, {once:true});
    for (const link of document.querySelectorAll('link[data-ns-style]')) {
      link.rel = 'stylesheet';
      link.href = link.dataset.nsStyle;
    }
    const app = document.getElementById('ns-app');
    const observer = new MutationObserver(() => {
      if (app.dataset.nsPhase === 'playing') recovery.hidden = true;
      if (app.dataset.nsPhase === 'error') recovery.hidden = false;
    });
    observer.observe(app, {attributes:true, attributeFilter:['data-ns-phase']});
    const other = profile === 'standard' ? 'compact' : 'standard';
    switcher.href = urlFor(other).href;
    switcher.textContent = other === 'compact' ? 'Lightweight graphics'
      : liteDownload ? 'Play Full online with detailed graphics' : 'Detailed graphics';
    const drawingLink = document.getElementById('ns-software-link');
    const software = profile === 'software';
    drawingLink.href = urlFor(software ? 'compact' : 'software').href;
    drawingLink.textContent = software ? 'Lightweight WebGL' : 'Software drawing';
    drawingLink.addEventListener('click', clearMarker);
    recovery.href = urlFor('compact').href;
    recovery.addEventListener('click', event => {
      event.preventDefault();
      showOptions('Choose the graphics for your next game start.', lostWebGL);
    });
    switcher.addEventListener('click', clearMarker);
    const canvas = document.getElementById('ns-canvas');
    canvas?.addEventListener('webglcontextlost', () => {
      lostWebGL = true;
      recovery.hidden = false;
      recovery.href = urlFor('software').href;
    });
    canvas?.addEventListener('neurosurge-webgl-drawn-after-restore', () => {
      lostWebGL = false;
      recovery.href = urlFor('compact').href;
      if (app.dataset.nsPhase === 'playing') recovery.hidden = true;
    });
    void loadForPlay();
  }

  if (handheld) { switcher.hidden = true; detailedButton.hidden = true; }
  if (liteDownload) detailedButton.textContent = 'Play Full online with detailed graphics';
  document.getElementById('ns-start-compact').onclick = () => start('compact', true);
  detailedButton.onclick = () => start('standard', true);
  document.getElementById('ns-start-software').onclick = () => start('software', true);
  const interrupted = interruptedStart();
  if (interrupted) showOptions('The previous game start did not finish. Choose a setting to try again.',
    interrupted.profile === 'compact' || interrupted.profile === 'standard');
  else start(softwareByDefault ? 'software' : compactByDefault ? 'compact' : 'standard');
}
