import {createPoseProcessor} from './pose-processor-90209f30edf670687737163015c69e3a86ac736de48c3fe27fe943ddbe42690c.mjs';

// Limit synchronous inference on the document thread. The worker keeps its
// original cadence and the parent still rejects observations that arrive late.
const FRAME_INTERVAL_MS = 150;

function documentCanvas(width = 1, height = 1) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

function connect(event) {
  if (event.source !== parent || event.origin !== location.origin
    || event.data?.type !== 'connect-local-pose' || event.ports.length !== 1) return;
  removeEventListener('message', connect);
  const [port] = event.ports;
  const processor = createPoseProcessor(data => port.postMessage(data), documentCanvas);
  let nextFrame = 0, timer, waiting;

  port.onmessage = ({data}) => {
    if (data.type !== 'frame') {
      void processor.receive(data);
      return;
    }
    waiting = data;
    timer = setTimeout(() => {
      waiting = null;
      nextFrame = performance.now() + FRAME_INTERVAL_MS;
      void processor.receive(data);
    }, Math.max(0, nextFrame - performance.now()));
  };
  addEventListener('pagehide', () => {
    clearTimeout(timer);
    waiting?.frame.close();
    processor.close();
    port.close();
  }, {once: true});
}

addEventListener('message', connect);
