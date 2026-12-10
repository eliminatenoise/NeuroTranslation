import {createPoseProcessor} from './pose-processor-88450f4b8ae5f263badaf8011105cd767a3f499e25dc7d31c8b2b7bc472c4a2b.mjs';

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
