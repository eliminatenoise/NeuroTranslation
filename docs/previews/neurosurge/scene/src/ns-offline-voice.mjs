// On-device English fallback for browsers without native local recognition.
const ASSETS = new URL('../voice-offline/', import.meta.url);
const SETUP_TIMEOUT_MS = 90_000;
const LISTEN_TIMEOUT_MS = 12_000;
const FINAL_RESULT_TIMEOUT_MS = 1_200;

export function createOfflineSpeech(win) {
  const Audio = win.AudioContext || win.webkitAudioContext;
  const media = win.navigator?.mediaDevices;
  if (!win.isSecureContext || typeof Audio !== 'function' ||
      typeof win.AudioWorkletNode !== 'function' || typeof win.Worker !== 'function' ||
      typeof win.WebAssembly?.instantiate !== 'function' || typeof media?.getUserMedia !== 'function') {
    return null;
  }

  let model = null;
  let preparation = null;
  const asset = name => new URL(name, ASSETS).href;

  function loadLibrary(signal) {
    if (win.Vosk?.Model) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const tag = win.document.createElement('script');
      const cancel = () => finish(new Error('Voice setup cancelled'));
      const timeout = win.setTimeout(() => finish(new Error('Voice software unavailable')), SETUP_TIMEOUT_MS);
      function finish(error) {
        win.clearTimeout(timeout);
        signal.removeEventListener('abort', cancel);
        tag.onload = tag.onerror = null;
        tag.remove();
        if (error) reject(error);
        else resolve();
      }
      signal.addEventListener('abort', cancel, {once:true});
      tag.src = asset('vosk.js');
      tag.onload = () => finish();
      tag.onerror = () => finish(new Error('Voice software unavailable'));
      try { win.document.head.append(tag); }
      catch (error) { finish(error); }
    });
  }

  async function prepare(signal) {
    await loadLibrary(signal);
    if (signal.aborted) throw new Error('Voice setup cancelled');
    const candidate = new win.Vosk.Model(asset('english.tar.gz'), -1);
    try {
      await new Promise((resolve, reject) => {
        const cancel = () => finish(new Error('Voice setup cancelled'));
        const timeout = win.setTimeout(() => finish(new Error('Voice setup timed out')), SETUP_TIMEOUT_MS);
        function finish(error) {
          win.clearTimeout(timeout);
          signal.removeEventListener('abort', cancel);
          if (error) reject(error);
          else resolve();
        }
        signal.addEventListener('abort', cancel, {once:true});
        candidate.on('load', message => finish(message.result ? null : new Error('Voice model unavailable')));
        candidate.on('error', () => finish(new Error('Voice model unavailable')));
      });
      if (signal.aborted) throw new Error('Voice setup cancelled');
      model = candidate;
      return true;
    } catch (error) {
      candidate.terminate();
      throw error;
    }
  }

  function release() {
    preparation?.controller.abort();
    preparation = null;
    model?.terminate();
    model = null;
  }

  class OfflineRecognition {
    static async available() {
      return model ? 'available' : preparation ? 'downloading' : 'downloadable';
    }

    static async install() {
      if (model) return true;
      if (preparation) return preparation.task;
      const controller = new AbortController();
      const task = prepare(controller.signal).catch(() => false).finally(() => {
        if (preparation?.controller === controller) preparation = null;
      });
      preparation = {controller, task};
      return task;
    }

    get processLocally() { return true; }
    set processLocally(value) {
      if (value !== true) throw new Error('On-device speech is required');
    }

    finished = false;
    started = false;

    stopCapture() {
      const {audio, audioNode, input, mute, stream} = this;
      this.stream = this.audio = this.audioNode = this.input = this.mute = null;
      this.captureEvents?.abort();
      this.captureEvents = null;
      if (audioNode) {
        audioNode.port.onmessage = null;
        audioNode.port.close();
        audioNode.disconnect();
      }
      input?.disconnect();
      mute?.disconnect();
      for (const track of stream?.getTracks() || []) track.stop();
      if (audio && audio.state !== 'closed') void audio.close().catch(() => {});
    }

    abort() {
      if (this.finished) return;
      this.finished = true;
      win.clearTimeout(this.timer);
      this.stopCapture();
      this.recognizer?.remove();
      this.onend?.();
    }

    finishListening() {
      if (!this.started) {
        this.abort();
        return;
      }
      this.stopCapture();
      this.timer = win.setTimeout(() => this.abort(), FINAL_RESULT_TIMEOUT_MS);
      try { this.recognizer.retrieveFinalResult(); }
      catch { this.fail('service-not-allowed'); }
    }

    fail(error) {
      if (this.finished) return;
      this.onerror?.({error});
      this.abort();
    }

    async start() {
      try {
        if (!model || this.finished) throw new Error('Set up English voice first');
        const audio = this.audio = new Audio({sampleRate:16_000});
        const stream = await media.getUserMedia({audio:{channelCount:1, echoCancellation:false}, video:false});
        if (this.finished) {
          for (const track of stream.getTracks()) track.stop();
          return;
        }
        this.stream = stream;
        const tracks = stream.getAudioTracks();
        if (!tracks.some(track => track.readyState === 'live')) {
          this.fail('audio-capture');
          return;
        }
        const captureEvents = this.captureEvents = new AbortController();
        const lostCapture = () => {
          if (this.stream === stream) this.fail('audio-capture');
        };
        const options = {once:true, signal:captureEvents.signal};
        stream.addEventListener('inactive', lostCapture, options);
        for (const track of tracks) track.addEventListener('ended', lostCapture, options);
        this.timer = win.setTimeout(() => this.finishListening(), LISTEN_TIMEOUT_MS);
        await audio.audioWorklet.addModule(asset('pcm.js'));
        if (this.finished) return;
        this.recognizer = new model.KaldiRecognizer(audio.sampleRate);
        this.recognizer.on('result', event => {
          const text = event.result?.text?.trim();
          if (this.finished || !this.started || !text) return;
          const result = Object.assign([{transcript:text}], {isFinal:true});
          this.onresult?.({results:[result]});
          this.abort();
        });
        this.recognizer.on('error', () => this.fail('service-not-allowed'));
        this.input = audio.createMediaStreamSource(stream);
        this.audioNode = new win.AudioWorkletNode(this.audio, 'local-voice-pcm');
        this.audioNode.port.onmessage = event => {
          if (this.started && this.stream && !this.finished && event.data?.length) {
            this.recognizer.acceptWaveformFloat(event.data, audio.sampleRate);
          }
        };
        this.mute = audio.createGain();
        this.mute.gain.value = 0;
        this.input.connect(this.audioNode);
        this.audioNode.connect(this.mute);
        this.mute.connect(audio.destination);
        await audio.resume();
        if (this.finished) return;
        this.started = true;
      } catch (error) {
        this.fail(error.name === 'NotAllowedError' ? 'not-allowed' : 'service-not-allowed');
      }
    }
  }

  return {Recognition:OfflineRecognition, release};
}
