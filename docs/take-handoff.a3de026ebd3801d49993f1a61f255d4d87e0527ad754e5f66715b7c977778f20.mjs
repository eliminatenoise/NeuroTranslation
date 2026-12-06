import {MAX_TAKE_FILE_BYTES} from './take-file.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs';

const fragment = '#take-inspection=';
const channelPrefix = 'neurosurge-take-inspection-';
const expiryMs = 20_000;

export function inspectionTarget(win) {
  if (!win.isSecureContext || typeof win.BroadcastChannel !== 'function') return null;
  const url = new URL(win.location.href);
  const path = /^(.*\/)previews\/neurosurge(?:\/|$)/.exec(url.pathname);
  if (!path) return null;
  url.pathname = path[1];
  url.search = url.hash = '';
  return url;
}

export function inspectionToken(hash) {
  const value = hash.startsWith(fragment) ? hash.slice(fragment.length) : '';
  return /^[0-9a-f]{32}$/.test(value) ? value : null;
}

export function clearInspectionAddress(win) {
  const url = new URL(win.location.href);
  url.hash = '';
  win.history.replaceState(win.history.state, '', url);
}

function hasTakeBytes(text) {
  return typeof text === 'string' && text.length > 0 && text.length <= MAX_TAKE_FILE_BYTES &&
    new Blob([text]).size <= MAX_TAKE_FILE_BYTES;
}

export function openTakeInspector(win, text, onResult) {
  const target = inspectionTarget(win);
  if (!target || !hasTakeBytes(text)) throw new Error('A compatible website and take are required.');
  const nonce = Array.from(win.crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('');
  target.hash = fragment.slice(1) + nonce;
  const channel = new win.BroadcastChannel(channelPrefix + nonce);
  const deadline = win.performance.now() + expiryMs;
  let sent = false;
  let closed = false;
  const timer = win.setTimeout(() => finish(false), expiryMs);
  function close() {
    if (closed) return;
    closed = true;
    win.clearTimeout(timer);
    win.removeEventListener('pagehide', close);
    channel.close();
  }
  function finish(success) {
    if (closed) return;
    close();
    onResult(success);
  }
  win.addEventListener('pagehide', close, {once:true});
  channel.onmessage = event => {
    if (closed) return;
    if (win.performance.now() >= deadline) { finish(false); return; }
    if (!sent && event.data === 'read') {
      sent = true;
      channel.postMessage({kind:'movement-take', text});
    } else if (sent && (event.data === 'opened' || event.data === 'unavailable')) {
      finish(event.data === 'opened');
    }
  };
  try {
    win.open(target.href, '_blank', 'noopener,noreferrer');
  } catch {
    finish(false);
  }
  return close;
}

export function receiveTake(win, token, load) {
  if (typeof win.BroadcastChannel !== 'function' || !/^[0-9a-f]{32}$/.test(token)) return Promise.resolve(false);
  return new Promise(resolve => {
    const channel = new win.BroadcastChannel(channelPrefix + token);
    const deadline = win.performance.now() + expiryMs;
    let reading = false;
    let finished = false;
    const timer = win.setTimeout(() => close(false), expiryMs);
    const leave = () => close(false);
    const current = () => !finished && win.performance.now() < deadline;
    function close(success) {
      if (finished) return;
      finished = true;
      win.clearTimeout(timer);
      win.removeEventListener('pagehide', leave);
      channel.close();
      resolve(success);
    }
    win.addEventListener('pagehide', leave, {once:true});
    channel.onmessage = async event => {
      if (!current()) { close(false); return; }
      const value = event.data;
      if (reading || value?.kind !== 'movement-take') return;
      reading = true;
      let accepted = false;
      try {
        if (hasTakeBytes(value.text)) accepted = await load(value.text, current);
      } catch { /* Keep the ordinary import available if the take cannot be read. */ }
      if (!current()) { close(false); return; }
      channel.postMessage(accepted ? 'opened' : 'unavailable');
      close(accepted);
    };
    channel.postMessage('read');
  });
}
