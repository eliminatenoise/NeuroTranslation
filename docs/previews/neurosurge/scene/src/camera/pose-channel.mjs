const routes = typeof __NS_CAMERA_ROUTES__ === 'object' ? __NS_CAMERA_ROUTES__ : {
  worker: './pose-worker.js',
  frame: './pose-frame.html'
};

// Pose messages stay on this device. Prefer the worker whenever it has WebGL.
export function createPoseChannel() {
  const client = { onmessage: null, onerror: null, onmessageerror: null, postMessage, terminate };
  let worker, frame, port, pendingPort, initial, closed = false;

  function reportError() {
    if (!closed) client.onerror?.();
  }

  function openFrame() {
    if (closed || frame) return;
    worker?.terminate();
    worker = null;
    const connection = new MessageChannel();
    port = connection.port1;
    pendingPort = connection.port2;
    port.onmessage = event => { if (!closed) client.onmessage?.(event); };
    port.onmessageerror = event => { if (!closed) client.onmessageerror?.(event); };
    frame = document.createElement('iframe');
    frame.hidden = true;
    frame.title = 'Local pose processing';
    frame.referrerPolicy = 'no-referrer';
    frame.allow = "camera 'none'; microphone 'none'";
    frame.src = new URL(routes.frame, import.meta.url).href;
    frame.addEventListener('error', reportError, {once: true});
    frame.addEventListener('load', () => {
      if (closed) return;
      try {
        frame.contentWindow.postMessage({type: 'connect-local-pose'}, location.origin, [pendingPort]);
        pendingPort = null;
        port.postMessage(initial);
      } catch {
        pendingPort?.close();
        pendingPort = null;
        reportError();
      }
      initial = null;
    }, {once: true});
    document.body.append(frame);
  }

  function openWorker() {
    if (typeof Worker !== 'function') return openFrame();
    let started;
    try {
      started = new Worker(new URL(routes.worker, import.meta.url));
    } catch {
      return openFrame();
    }
    worker = started;
    started.onmessage = event => {
      if (closed || worker !== started) return;
      if (event.data.type === 'requires-document-canvas' && initial) return openFrame();
      if (event.data.type === 'ready') initial = null;
      client.onmessage?.(event);
    };
    started.onerror = event => {
      if (closed || worker !== started) return;
      if (!initial) return reportError();
      event.preventDefault();
      openFrame();
    };
    started.onmessageerror = event => {
      if (!closed && worker === started) client.onmessageerror?.(event);
    };
    started.postMessage(initial);
  }

  function postMessage(data, transfers = []) {
    if (closed) throw new DOMException('Stopped', 'AbortError');
    if (data.type === 'init') {
      initial = data;
      return openWorker();
    }
    (worker ?? port).postMessage(data, transfers);
  }

  function terminate() {
    if (closed) return;
    closed = true;
    initial = null;
    worker?.terminate();
    port?.close();
    pendingPort?.close();
    frame?.remove();
    worker = port = pendingPort = frame = null;
  }

  return client;
}
