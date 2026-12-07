// Classic worker because the official WASM loader uses importScripts.
let processor;

function hasWebGL() {
  if (typeof OffscreenCanvas !== 'function') return false;
  for (const type of ['webgl2', 'webgl']) {
    try {
      const context = new OffscreenCanvas(1, 1).getContext(type);
      if (context) {
        context.getExtension('WEBGL_lose_context')?.loseContext();
        return true;
      }
    } catch { /* Try the other context version. */ }
  }
  return false;
}

self.onmessage = async ({data}) => {
  if (!processor) {
    if (data.type !== 'init') {
      data.frame?.close();
      return;
    }
    if (!hasWebGL()) {
      self.postMessage({type: 'requires-document-canvas'});
      return;
    }
    try {
      const {createPoseProcessor} = await import('./pose-processor-90209f30edf670687737163015c69e3a86ac736de48c3fe27fe943ddbe42690c.mjs');
      processor = createPoseProcessor(message => self.postMessage(message));
    } catch (error) {
      self.postMessage({type: 'error', message: String(error.message || error)});
      return;
    }
  }
  await processor.receive(data);
};
