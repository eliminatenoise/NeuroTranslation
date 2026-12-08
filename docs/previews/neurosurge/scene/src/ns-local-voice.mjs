// On-device English dictation for the Command box. Setup and audio have separate controls.
import {createOfflineSpeech} from './ns-offline-voice.mjs';

const LANGUAGE = 'en-US';
const LABELS = Object.freeze({
  unavailable: 'Use voice',
  ready: 'Use voice',
  checking: 'Checking voice…',
  setup: 'Set up English voice',
  installing: 'Setting up voice…',
  retry: 'Check voice again',
});

export function bindLocalVoice({dialog, field, button, help, status, onListen, onTranscript}) {
  const win = dialog.ownerDocument.defaultView;
  const Native = [win.SpeechRecognition, win.webkitSpeechRecognition].find(candidate =>
    typeof candidate === 'function' && candidate.prototype && 'processLocally' in candidate.prototype);
  const offline = createOfflineSpeech(win);
  let Recognition = Native ?? offline?.Recognition;
  const options = {langs:[LANGUAGE], processLocally:true};
  const unavailable = 'Voice is unavailable on this device. Type your movement.';
  const stopped = 'Dictation stopped. Type your movement or try again.';
  let mode = 'unavailable';
  let recognition = null;
  let installation = null;
  let checkVersion = 0;
  let disposed = false;
  let pageSuspended = false;

  function updateButton() {
    button.textContent = LABELS[mode];
    button.disabled = Boolean(recognition) || mode === 'unavailable' || mode === 'checking' || mode === 'installing';
  }

  function show(next, description = '') {
    mode = next;
    updateButton();
    if (help) {
      help.textContent = description;
      help.hidden = !description;
    }
  }

  function showInstalling() {
    show('installing', 'Setting up English voice. You can type a command while you wait.');
  }

  function offerOfflineVoice() {
    if (!offline || Recognition !== Native) return false;
    Recognition = offline.Recognition;
    void checkVoice();
    return true;
  }

  async function checkVoice(readyMessage = '') {
    if (!dialog.open || disposed || pageSuspended) return;
    if (installation) {
      showInstalling();
      return;
    }
    if (typeof Recognition.available !== 'function') {
      show('ready', readyMessage);
      return;
    }
    const version = ++checkVersion;
    show('checking', 'Checking English voice on this device.');
    try {
      const state = await Recognition.available(options);
      if (disposed || !dialog.open || version !== checkVersion) return;
      if (state === 'available') {
        show('ready', readyMessage);
      } else if (state === 'downloadable' && typeof Recognition.install === 'function') {
        show('setup', Recognition === offline?.Recognition
          ? 'Set up about 44 MB of local English voice files. You can type a command at any time.'
          : 'Your browser may download English speech files. You can type a command at any time.');
      } else if (state === 'downloading') {
        show('retry', 'The browser is preparing voice files. Choose Check voice again when it finishes.');
      } else if (!offerOfflineVoice()) {
        show('unavailable', unavailable);
      }
    } catch {
      if (!disposed && dialog.open && version === checkVersion && !offerOfflineVoice()) {
        show('retry', 'The browser could not check English voice. Check again or type your movement.');
      }
    }
  }

  async function setupVoice() {
    if (installation) return;
    showInstalling();
    let ready = false;
    try {
      // Start the browser's installation request in this click, while it has user activation.
      installation = Promise.resolve(Recognition.install(options));
      field.focus({preventScroll:true});
      ready = await installation === true;
    } catch {
      // The browser can refuse setup. This dialog still accepts typed commands.
    } finally {
      installation = null;
    }
    if (disposed || pageSuspended || !dialog.open) return;
    if (ready) {
      void checkVoice('English voice is ready. Choose Use voice to dictate.');
    } else if (!offerOfflineVoice()) {
      show('setup', 'Voice setup did not finish. Try again or type your movement.');
    }
  }

  function stop() {
    if (!recognition) return;
    const active = recognition;
    recognition = null;
    active.onresult = active.onerror = active.onend = null;
    try { active.abort(); } catch { /* already ended */ }
    updateButton();
    if (status.textContent === 'Listening…') status.textContent = stopped;
  }

  function dictate() {
    onListen?.();
    const draft = field.value;
    const start = field.selectionStart ?? draft.length;
    const end = field.selectionEnd ?? start;
    const before = draft.slice(0, start);
    const after = draft.slice(end);
    let lastDraft = draft;
    try {
      const active = new Recognition();
      active.processLocally = true;
      if (active.processLocally !== true) throw new Error('On-device speech unavailable');
      active.lang = LANGUAGE;
      active.continuous = false;
      active.interimResults = false;
      active.onresult = event => {
        if (recognition !== active || !dialog.open) return;
        // Final results are cumulative. Rebuild the dictated span from its original
        // selection so a later event neither duplicates words nor erases typed text.
        if (field.value !== lastDraft) { stop(); return; }
        const words = Array.from(event.results)
          .filter(result => result.isFinal !== false)
          .map(result => result[0]?.transcript?.trim())
          .filter(Boolean)
          .join(' ');
        if (!words) return;
        const startsWord = /^[\p{L}\p{N}\p{M}]/u;
        const endsWord = /[\p{L}\p{N}\p{M}]$/u;
        const leading = endsWord.test(before) && startsWord.test(words) ? ' ' : '';
        const trailing = endsWord.test(words) && startsWord.test(after) ? ' ' : '';
        const spoken = before + leading + words;
        lastDraft = spoken + trailing + after;
        onTranscript(lastDraft);
        field.setSelectionRange(spoken.length, spoken.length);
        status.textContent = 'Check the words, then move or find a recording.';
        field.focus({preventScroll:true});
      };
      active.onerror = event => {
        if (recognition !== active) return;
        const reasons = {
          'not-allowed': 'Microphone permission was denied. Type your movement.',
          'service-not-allowed': 'On-device dictation is unavailable. Type your movement.',
          'language-not-supported': 'English dictation is unavailable on this device. Type your movement.',
          'no-speech': 'No words heard. Type or try again.',
        };
        stop();
        const serviceUnavailable = event.error === 'language-not-supported' || event.error === 'service-not-allowed';
        if (serviceUnavailable && offerOfflineVoice()) {
          status.textContent = stopped;
          return;
        }
        status.textContent = reasons[event.error] || stopped;
        if (serviceUnavailable && typeof Recognition.available === 'function') {
          void checkVoice();
        }
      };
      active.onend = () => {
        if (recognition !== active) return;
        recognition = null;
        updateButton();
        if (status.textContent === 'Listening…') status.textContent = 'No words heard. Type or try again.';
      };
      recognition = active;
      updateButton();
      status.textContent = 'Listening…';
      field.focus({preventScroll:true});
      active.start();
    } catch (error) {
      stop();
      const permissionDenied = error?.name === 'NotAllowedError' || error?.name === 'SecurityError';
      if (!permissionDenied && offerOfflineVoice()) {
        status.textContent = stopped;
        return;
      }
      status.textContent = unavailable;
      if (typeof Recognition.available === 'function') void checkVoice();
    }
  }

  function press() {
    if (!dialog.open || disposed || pageSuspended || button.disabled) return;
    if (mode === 'ready') dictate();
    else if (mode === 'setup') void setupVoice();
    else if (mode === 'retry') void checkVoice();
  }

  function close() {
    checkVersion++;
    stop();
  }

  function hidePage() {
    pageSuspended = true;
    close();
    offline?.release();
  }

  function restorePage(event) {
    if (!event.persisted || !pageSuspended) return;
    pageSuspended = false;
    if (dialog.open) void checkVoice();
  }

  button.addEventListener('click', press);
  if (Recognition) {
    win.addEventListener('pagehide', hidePage);
    win.addEventListener('pageshow', restorePage);
  }
  return {
    open() {
      if (Recognition) void checkVoice();
      else {
        show('unavailable');
        status.textContent = unavailable;
      }
    },
    stop,
    close,
    dispose() {
      disposed = true;
      close();
      if (Recognition) {
        offline?.release();
        win.removeEventListener('pagehide', hidePage);
        win.removeEventListener('pageshow', restorePage);
      }
      button.removeEventListener('click', press);
    },
  };
}
