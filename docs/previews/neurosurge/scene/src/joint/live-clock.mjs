// Live camera timing uses the browser's monotonic clock. Recorded sources keep their media clock.
export function cameraImageClock(grabbed, captureTime) {
  const hasCaptureTime = Number.isFinite(captureTime) && captureTime >= 0 && captureTime <= grabbed;
  return hasCaptureTime ? {start: captureTime, basis: 'camera'} : {start: grabbed, basis: 'tracker'};
}

export function liveForecastWindow(clock, lead, now = performance.now()) {
  if (!clock) return null;
  const deadline = clock.start + lead * 1000;
  return {deadline, remaining: deadline - now, basis: clock.basis};
}

export function describeLiveForecast(timing, beforeTarget) {
  const milliseconds = Math.floor(timing.remaining);
  const time = milliseconds < 1 ? 'less than 1 ms' : milliseconds + ' ms';
  const label = beforeTarget ? 'Ready ' + time + ' before target.' : 'Ready at or after target.';
  return label + (timing.basis === 'camera' ? ' Camera timestamp.' : ' Tracker input time.');
}
