const cap = (value) => Math.min(180, Math.max(0, value));

// This is the empirical quantile used by the held-out evaluation. Each number
// is an absolute error in degrees for the same joint and recording.
function radiusFromErrors(errors, prior, fixed) {
  if (errors.length < 4) return fixed;
  const sample = [...prior, ...errors.slice(-24)].sort((a, b) => a - b);
  return sample[Math.ceil(.8 * sample.length) - 1];
}

export function forecastRows(recording, calibration, model, cameraRow, forecasts) {
  const errors = calibration.joints.map(() => []);
  const counts = calibration.joints.map(() => 0);
  let pending = [];
  const result = [];
  let last = -Infinity;
  for (const sample of recording.samples) {
    if (!Number.isFinite(sample.time_ms) || sample.time_ms <= last)
      throw Error('Recording times must increase.');
    last = sample.time_ms;
    const stillPending = [];
    for (const item of pending) {
      if (item.due <= sample.time_ms) {
        item.point.forEach((center, j) => {
          const observed = item.outcome?.[j];
          if (!Number.isFinite(observed)) return;
          errors[j].push(Math.abs(center - observed));
          if (errors[j].length > 24) errors[j].shift();
          counts[j]++;
        });
      } else {
        stillPending.push(item);
      }
    }
    pending = stillPending;
    if (!Array.isArray(sample.history) || sample.history.length !== 8) continue;
    const frames = sample.history.map(cameraRow);
    if (frames.some(row => !row)) continue;
    const prediction = forecasts(model, frames, 'camera');
    const current = calibration.joints.map(index => prediction.carry[index]);
    const point = calibration.joints.map((index, j) =>
      cap(current[j] + calibration.weight * (prediction.attention[index] - current[j])));
    const fixed = point.map((c, j) => [cap(c - calibration.radius[j]), cap(c + calibration.radius[j])]);
    const adaptive = point.map((c, j) => {
      const radius = radiusFromErrors(errors[j],
        calibration.prior.map(row => row[j]), calibration.radius[j]);
      return [cap(c - radius), cap(c + radius)];
    });
    const due = sample.time_ms + 300;
    result.push({time:sample.time_ms, due, point, current, fixed, adaptive,
      counts:[...counts], outcome:sample.outcome});
    pending.push({due, point, outcome:sample.outcome});
  }
  return result;
}

function showExample(root, source, model, cameraRow, forecasts, jointNames) {
  const find = name => root.querySelector('[data-flow="' + name + '"]');
  const recording = find('recording'), joint = find('joint'), back = find('back');
  const next = find('next'), reveal = find('reveal'), actual = find('actual');
  const status = find('status');
  for (const [i, item] of source.recordings.entries())
    recording.add(new Option('Recording ' + item.label, String(i)));
  for (const [i, index] of source.calibration.joints.entries())
    joint.add(new Option(jointNames[index], String(i)));
  joint.value = String(source.calibration.joints.indexOf(4));
  const angle = v => v.toFixed(1) + '°';
  const range = limits => angle(limits[0]) + ' to ' + angle(limits[1]);
  let rows, position, revealed;

  function draw() {
    const j = Number(joint.value), row = rows[position];
    if (!row) {
      for (const key of ['clock','count','angle','point','fixed','adaptive']) find(key).textContent = '—';
      back.disabled = next.disabled = reveal.disabled = true;
      actual.hidden = true;
      actual.textContent = '';
      status.textContent = 'This recording has no complete input window. Choose another recording.';
      return;
    }
    find('clock').textContent = 'Forecast ' + (position + 1) + ' of ' + rows.length +
      ' · ' + (row.time / 1000).toFixed(3) + ' s into the recording';
    find('count').textContent = String(row.counts[j]);
    find('angle').textContent = angle(row.current[j]);
    find('point').textContent = angle(row.point[j]);
    find('fixed').textContent = range(row.fixed[j]);
    find('adaptive').textContent = range(row.adaptive[j]);
    status.textContent = row.counts[j] < 4 ? 'The range uses the starting values until four earlier outcomes are available.' : '';
    back.disabled = position === 0;
    next.disabled = position === rows.length - 1;
    reveal.disabled = revealed;
    actual.hidden = !revealed;
    if (revealed) {
      const y = row.outcome?.[j], [lo, hi] = row.adaptive[j];
      actual.textContent = Number.isFinite(y)
        ? 'The camera angle at ' + (row.due / 1000).toFixed(3) + ' s was ' + angle(y) +
          '. Absolute forecast error ' + angle(Math.abs(row.point[j] - y)) +
          '. The angle fell ' + (y >= lo && y <= hi ? 'inside' : 'outside') + ' the range using earlier errors.'
        : 'The later angle is missing for this joint. This forecast contributes no error to its next range.';
    } else {
      actual.textContent = '';
    }
  }
  function move(i) { position = i; revealed = false; draw(); }
  function loadRecording() {
    rows = forecastRows(source.recordings[Number(recording.value)], source.calibration, model, cameraRow, forecasts);
    move(0);
  }
  recording.addEventListener('change', loadRecording);
  joint.addEventListener('change', () => move(position));
  back.addEventListener('click', () => move(position - 1));
  next.addEventListener('click', () => move(position + 1));
  reveal.addEventListener('click', () => { revealed = true; draw(); });
  loadRecording();
  find('controls').hidden = false;
  root.dataset.ready = 'true';
}

const root = typeof document === 'undefined' ? null : document.getElementById('recorded-feedback');
if (root) {
  let loading = false;
  async function openExample() {
    if (!root.open || loading || root.dataset.ready) return;
    loading = true;
    const status = root.querySelector('[data-flow="status"]');
    status.textContent = 'Opening the hand recordings…';
    try {
      const [{loadModel, cameraRow, forecasts}, {jointNames}, response] = await Promise.all([
        import('./model.mjs'), import('./hand.mjs'), fetch(new URL('word-flow-examples.json', import.meta.url)),
      ]);
      if (!response.ok) throw Error('The recording request failed');
      const [model, source] = await Promise.all([loadModel(), response.json()]);
      showExample(root, source, model, cameraRow, forecasts, jointNames);
    } catch {
      status.textContent = 'The recordings could not open. Close and reopen this example to retry. For a downloaded copy, use the stage guide launcher.';
    } finally {
      loading = false;
    }
  }
  if (location.hash === '#recorded-feedback') root.open = true;
  root.addEventListener('toggle', openExample);
  window.addEventListener('hashchange', () => {
    if (location.hash === '#recorded-feedback') root.open = true;
  });
  openExample();
}
