(function (host) {
  "use strict";
  const WIDTH = 32;
  const HEADS = 4;
  const STEPS = 5;
  const FEATURES = 13;
  const LAGS = [150, 100, 60, 30, 0];

  function unpack(spec) {
    const bytes = Uint8Array.from(atob(spec.data), item => item.charCodeAt(0));
    const result = new DataView(bytes.buffer);
    const size = spec.type === "f32" ? 4 : 8;
    const total = spec.shape.reduce((a, b) => a * b, 1);
    if (bytes.length !== total * size) throw new RangeError("The stored model array has the wrong length.");
    return { shape: spec.shape, values: Float64Array.from({ length: total },
      (_, i) => size === 4 ? result.getFloat32(i * size, true) : result.getFloat64(i * size, true)) };
  }

  function load(study) {
    const bundle = study.model;
    if (study.version !== 1 || bundle?.version !== 1) throw new RangeError("This model format is unavailable.");
    const table = group => Object.fromEntries(Object.entries(group).map(([key, spec]) => [key, unpack(spec)]));
    const references = Object.fromEntries(Object.entries(bundle.references).map(([id, group]) => [id, table(group)]));
    const fits = Object.fromEntries(Object.entries(bundle.fits).map(([id, group]) => [id, table(group)]));
    return { references, fits };
  }

  function checked(history, speed, clearance) {
    if (history.length !== STEPS || ![0.8, 1.0].includes(speed) ||
        history.some((row, i) => row.time_ms !== -LAGS[i] || row.left?.length !== 3 ||
          row.right?.length !== 3 || [...row.left, ...row.right].some(v => typeof v !== "number" ||
            !Number.isFinite(v) || Math.abs(v) > 5000))) {
      throw new RangeError("Use five heel readings in millimetres at the stated times and a speed of 0.8 or 1.0 m/s.");
    }
    if (clearance != null && (clearance.length !== 2 || clearance.some(v => typeof v !== "number" ||
         !Number.isFinite(v) || Math.abs(v) > 5000))) throw new RangeError("Supply two current heel-to-belt distances in millimetres.");
  }

  const heels = row => [...row.left, ...row.right];
  const subtract = (a, b) => a.map((value, i) => value - b[i]);
  const add = (a, b) => a.map((value, i) => value + b[i]);
  const between = row => subtract(row.left, row.right);

  function inputs(history, speed, clearance) {
    const origin = heels(history[0]);
    const present = history.at(-1);
    const last = heels(present);
    const basis = [...history.slice(0, -1).flatMap(row => subtract(heels(row), last)), ...between(present), speed];
    if (clearance != null) basis.push(...clearance);
    const tokens = history.map((row, i) => {
      const terrain = i === STEPS - 1 && clearance != null ? [...clearance, 1] : [0, 0, 0];
      return [...subtract(heels(row), origin), ...between(row), speed, ...terrain].map(Math.fround);
    });
    return { last, basis, tokens };
  }

  function reference(weights, input) {
    const center = weights.center.values, scale = weights.scale.values;
    const out = [...weights.intercept.values], coefficients = weights.coefficient.values;
    input.basis.forEach((value, i) => {
      const change = (value - center[i]) / scale[i];
      for (let j = 0; j < out.length; j++) out[j] += change * coefficients[i * out.length + j];
    });
    return add(input.last, out);
  }

  function linear(v, state, name) {
    const { values: weights, shape } = state[name + ".weight"];
    return Array.from(state[name + ".bias"].values, (bias, i) => {
      let sum = bias;
      for (let j = 0; j < shape[1]; j++) sum += v[j] * weights[i * shape[1] + j];
      return sum;
    });
  }

  function norm(x, state, name) {
    const center = x.reduce((a, b) => a + b, 0) / WIDTH;
    const std = Math.sqrt(x.reduce((sum, item) => sum + (item - center) ** 2, 0) / WIDTH + 1e-5);
    return x.map((item, i) => (item - center) / std * state[name + ".weight"].values[i] + state[name + ".bias"].values[i]);
  }

  function gelu(value) {
    const x = Math.abs(value) / Math.SQRT2;
    const t = 1 / (1 + 0.3275911 * x);
    const erf = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return 0.5 * value * (1 + Math.sign(value) * erf);
  }

  function step(tokens, state, name) {
    const spans = tokens.map(row => linear(norm(row, state, name + ".norm1"), state, name + ".qkv"));
    const size = WIDTH / HEADS;
    const mixed = spans.map(row => {
      const output = new Array(WIDTH);
      for (let h = 0; h < HEADS; h++) {
        const at = h * size;
        const scores = spans.map(source => {
          let dot = 0;
          for (let i = 0; i < size; i++) dot += row[at + i] * source[WIDTH + at + i];
          return dot / Math.sqrt(size);
        });
        const peak = Math.max(...scores);
        const weights = scores.map(v => Math.exp(v - peak));
        const sum = weights.reduce((a, b) => a + b, 0);
        for (let i = 0; i < size; i++) {
          output[at + i] = spans.reduce((value, source, j) => value + weights[j] * source[2 * WIDTH + at + i], 0) / sum;
        }
      }
      return output;
    });
    return tokens.map((row, i) => {
      const attended = add(row, linear(mixed[i], state, name + ".proj"));
      const expanded = linear(norm(attended, state, name + ".norm2"), state, name + ".ff.0").map(gelu);
      return add(attended, linear(expanded, state, name + ".ff.2"));
    });
  }

  function learned(state, input) {
    const center = state.center.values, scale = state.scale.values, timing = state.time.values;
    if (center.length !== FEATURES) throw new RangeError("The stored model expects a different kind of observation.");
    let tokens = input.tokens.map((row, i) => {
      const prepared = row.map((value, j) => (value - center[j]) / scale[j]);
      return linear(prepared, state, "input").map((value, j) => value + timing[i * WIDTH + j]);
    });
    for (let block = 0; block < 2; block++) tokens = step(tokens, state, "stack." + block);
    return linear(norm(tokens.at(-1), state, "stack.2"), state, "output").map(value => 40 * value);
  }

  function predict(model, history, speed, clearance, fit) {
    checked(history, speed, clearance);
    if (fit !== "blend" && !Object.hasOwn(model.fits, fit)) throw new RangeError("Choose A, B or blend.");
    const prepared = inputs(history, speed, clearance);
    const baseline = reference(model.references[clearance == null ? "heel" : "clearance"], prepared);
    const position = weights => add(baseline, learned(weights, prepared));
    let compact;
    if (fit === "blend") {
      const a = position(model.fits.A);
      const b = position(model.fits.B);
      compact = a.map((value, axis) => (value + b[axis]) / 2);
    } else {
      compact = position(model.fits[fit]);
    }
    if (!compact.every(Number.isFinite)) throw new RangeError("The forecast is outside the supported numeric range.");
    return { baseline, compact };
  }

  function fromCycle(cycle, issue, belt) {
    const rows = cycle.rows;
    if (!Number.isInteger(issue) || issue < 15 || issue >= rows.length - 10) throw new RangeError("Choose an available issue time.");
    const history = LAGS.map(lag => {
      const row = rows[issue - lag / 10];
      return { time_ms: -lag, left: row.slice(1, 4), right: row.slice(4, 7) };
    });
    const present = rows[issue];
    const clearance = belt ? [present[3] - present[7], present[6] - present[8]] : null;
    return { history, speed: cycle.speed, clearance };
  }

  host.HeelForecast = Object.freeze({ load, predict, fromCycle });
})(globalThis);
