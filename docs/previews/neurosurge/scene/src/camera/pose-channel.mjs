const routes = typeof __NS_CAMERA_ROUTES__ === 'object' ? __NS_CAMERA_ROUTES__ : {
  worker: './pose-worker.js',
  frame: './pose-frame.html'
};

// Pose messages stay on this device. Prefer the worker whenever it has WebGL.
export function createPoseChannel() {
  const client = { onmessage: null, onerror: null, onmessageerror: null, postMessage, terminate };
  let worker = new Worker(new URL(routes.worker, import.meta.url));
  let frame, port, initial, closed = false;

  function reportError() {
    if (!closed) client.onerror?.();
  }

  function openFrame() {
    worker.terminate();
    worker = null;
    const connection = new MessageChannel();
    port = connection.port1;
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
        frame.contentWindow.postMessage({type: 'connect-local-pose'}, location.origin, [connection.port2]);
        port.postMessage(initial);
      } catch {
        connection.port2.close();
        reportError();
      }
      initial = null;
    }, {once: true});
    document.body.append(frame);
  }

  worker.onmessage = event => {
    if (closed) return;
    if (event.data.type === 'requires-document-canvas' && initial) {
      openFrame();
      return;
    }
    if (event.data.type === 'ready') initial = null;
    client.onmessage?.(event);
  };
  worker.onerror = reportError;
  worker.onmessageerror = event => { if (!closed) client.onmessageerror?.(event); };

  function postMessage(data, transfers = []) {
    if (closed) throw new DOMException('Stopped', 'AbortError');
    if (data.type === 'init') initial = data;
    (worker ?? port).postMessage(data, transfers);
  }

  function terminate() {
    if (closed) return;
    closed = true;
    initial = null;
    worker?.terminate();
    port?.close();
    frame?.remove();
    worker = port = frame = null;
  }

  return client;
}
