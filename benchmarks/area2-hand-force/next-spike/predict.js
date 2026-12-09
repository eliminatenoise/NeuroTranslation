/* Area 2 next-spike forecast. Project code is dedicated to CC0 1.0. */
(function () {
  'use strict';

  function check(condition, message) {
    if (!condition) throw new Error(message);
  }

  function validateSeries(values, width, name) {
    check(Array.isArray(values) && values.length === 8 && values.every(row =>
      Array.isArray(row) && row.length === width && row.every(Number.isFinite)),
    `${name} must contain eight rows of ${width} finite numbers.`);
  }

  function bodyFeatures(rows) {
    const last = rows[7];
    return [...last, ...last.map((v, i) => v - rows[6][i]), ...last.map((v, i) => v - rows[3][i])];
  }

  function predict(model, input, useBody = true) {
    check(model.schema_version === 1 && model.unit_ids.length === 49, 'The model file has an unsupported format.');
    check(input && input.schema_version === 1, 'The input file must use schema version 1.');
    check(Number.isSafeInteger(input.tick) && input.tick >= 0, 'The elapsed tick must be a non-negative whole number.');
    check(Array.isArray(input.unit_ids) && input.unit_ids.length === 49 && new Set(input.unit_ids).size === 49,
      'Supply the 49 distinct source unit identifiers.');
    check(Array.isArray(input.spikes_ms) && input.spikes_ms.length === 49, 'Supply one spike history per unit.');
    const inputIndex = new Map(input.unit_ids.map((id, i) => [id, i]));
    const clock = model.clock[Math.min(20, Math.floor(input.tick / 2))];
    const silence = clock[49];
    const recent = [], previous = [], logits = [];
    for (let i = 0; i < 49; i++) {
      const pos = inputIndex.get(model.unit_ids[i]);
      check(pos !== undefined, 'The unit identifiers must match this recording.');
      const times = input.spikes_ms[pos];
      check(Array.isArray(times) && times.every((ms, k) => Number.isSafeInteger(ms) &&
        ms >= -400 && ms < 0 && (k === 0 || ms >= times[k - 1])),
      'Spike times must be sorted whole milliseconds from −400 through −1.');
      const lateCount = times.filter(ms => ms >= -50).length;
      recent.push(Math.sqrt(lateCount));
      previous.push(Math.sqrt(times.length - lateCount));
      const age = times.length ? -times[times.length - 1] : Infinity;
      const ageBin = model.age_bounds_ms.filter(edge => age >= edge).length;
      logits.push(Math.log(times.length + model.count_strength * clock[i] / (1 - silence)) + model.age_coefficients[ageBin]);
    }
    const features = [...recent, ...previous];
    if (useBody) {
      validateSeries(input.hand_mm, 2, 'Hand position');
      validateSeries(input.force_n, 3, 'Handle force');
      features.push(...bodyFeatures(input.hand_mm), ...bodyFeatures(input.force_n));
    }
    const head = model.heads[useBody ? 'neural_body' : 'neural'];
    for (let j = 0; j < features.length; j++) {
      const z = (features[j] - head.center[j]) / head.scale[j];
      for (let i = 0; i < 49; i++) logits[i] += z * head.weights[j][i];
    }
    for (let i = 0; i < 49; i++) logits[i] += head.weights[features.length][i];
    check(logits.every(Number.isFinite), 'The supplied values exceed the numerical range of this predictor.');
    const peak = Math.max(...logits);
    const weights = logits.map(v => Math.exp(v - peak));
    const total = weights.reduce((sum, v) => sum + v, 0);
    return {unit_ids: [...model.unit_ids], probability: weights.map(v => (1 - silence) * v / total), silence};
  }

  function example(model, options = {}) {
    const {travel = 12, force = 1.5, delay_ms = 0, unit_id = model.unit_ids[0], recent_spike = false} = options;
    check(Number.isFinite(travel) && Number.isFinite(force) && [0, 200].includes(delay_ms) && model.unit_ids.includes(unit_id),
      'Choose a finite hand movement, force, recorded unit and supported delay.');
    const spikes = model.unit_ids.map((id, i) => {
      const values = Array.from({length: (i * 3 + 1) % 7}, (_, j) => -8 - ((i * 31 + j * 83) % 388));
      if (id === unit_id && recent_spike) values.push(-5);
      return values.sort((a, b) => a - b);
    });
    const center = model.heads.neural_body.center;
    const hand = [], load = [];
    for (let i = 0; i < 8; i++) {
      const ms = -351 + i * 50 - delay_ms;
      const progress = (ms + 401) / 400;
      hand.push([center[98] + travel * progress, center[99]]);
      load.push([force * Math.min(1, Math.max(0, progress)), center[105], center[106]]);
    }
    return {schema_version: 1, tick: 16, unit_ids: [...model.unit_ids], spikes_ms: spikes, hand_mm: hand, force_n: load};
  }

  globalThis.Area2Predict = {predict, example};
  if (typeof module !== 'undefined' && module.exports) module.exports = globalThis.Area2Predict;
}());
