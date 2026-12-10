(function (host) {
  "use strict";
  // Public NEWBEE channel order: hallux, other toes, first, third and fifth
  // metatarsal heads, arch, and the two heel cells. Each call describes one shoe.
  const WIDTH = 24;
  const HEADS = 4;
  const add = (a, b) => a.map((value, i) => value + b[i]);
  function unpack(spec) {
    const bytes = Uint8Array.from(atob(spec.data), item => item.charCodeAt(0));
    const result = new DataView(bytes.buffer);
    const size = spec.type === "f32" ? 4 : 8;
    const total = spec.shape.reduce((a, b) => a * b, 1);
    if (bytes.length !== total * size) throw new RangeError("The stored model array has the wrong length.");
    return { shape: spec.shape, values: Float64Array.from({ length: total },
      (_, i) => size === 4 ? result.getFloat32(i * size, true) : result.getFloat64(i * size, true)) };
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


  let state;
  function parameters() {
    if (!state) {
      const bundle = host.soleAttentionWeights;
      if (bundle?.version !== 1) throw new Error("Load the sole pressure model weights first.");
      state = Object.fromEntries(Object.entries(bundle.parameters).map(([key, spec]) => [key, unpack(spec)]));
    }
    return state;
  }

  function predict(history, timesMs) {
    if (!Array.isArray(history) || history.length !== 13 || !timesMs || timesMs.length !== 13) {
      throw new RangeError("Supply 13 pressure readings from one shoe and their times in milliseconds.");
    }
    const last = timesMs[12];
    for (let t = 0; t < 13; t++) {
      if (!Number.isFinite(timesMs[t]) || Math.abs(timesMs[t] - last - (t - 12) * 1000 / 60) > 1.00001 ||
          (t > 0 && Math.abs(timesMs[t] - timesMs[t - 1] - 1000 / 60) > 1.00001)) {
        throw new RangeError("The readings must span 200 milliseconds on the 60 Hz recording clock.");
      }
      if (!history[t] || history[t].length !== 8 || !Array.from(history[t]).every(v => typeof v === "number" && Number.isFinite(Math.fround(v)))) {
        throw new RangeError("Each reading must contain eight finite pressures in millibars.");
      }
    }
    // Preserve each sensor's trajectory. Older values break a tie at the latest time.
    function canonical(indices) {
      return indices.sort((i, j) => {
        for (let t = 12; t >= 0; t--) {
          const difference = Math.fround(history[t][i]) - Math.fround(history[t][j]);
          if (difference !== 0) return difference;
        }
        return 0;
      });
    }
    const order = [...canonical([6, 7]), ...canonical([2, 3, 4]), 0, 1, 5];
    const weights = parameters();
    const time = weights.clock.values;
    let tokens = history.map((row, i) => {
      const input = order.map(col => Math.fround(Math.asinh(Math.fround(Math.fround(row[col]) / 200))));
      return linear(input, weights, "input").map((v, j) => v + time[i * WIDTH + j]);
    });
    for (let i = 0; i < 2; i++) tokens = step(tokens, weights, "blocks." + i);
    const correction = linear(norm(tokens[12], weights, "blocks.2"), weights, "output");
    const recent = Array.from(history[12], Math.fround);
    const heel = Math.fround((recent[6] + recent[7]) / 2);
    const metatarsals = Math.fround((recent[2] + recent[3] + recent[4]) / 3);
    return {heel: Math.max(0, heel + 200 * correction[0]), metatarsals: Math.max(0, metatarsals + 200 * correction[1])};
  }

  host.SolePressureAttention = Object.freeze({predict});
})(globalThis);
