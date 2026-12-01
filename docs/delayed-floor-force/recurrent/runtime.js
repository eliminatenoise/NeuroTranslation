// Offline inference for the published force switch.
(() => {
  'use strict';

  const frozen = globalThis.NeuroTranslateForceWeights;
  const bins = 8;
  const width = 48;
  const heads = 4;
  const headWidth = width / heads;
  const inverseHeadScale = 1 / Math.sqrt(headWidth);
  const fp32Max = Math.fround(3.4028234663852886e38);
  const pastCentersMs = [-150, -130, -110, -90, -70, -50, -30, -10];
  const futureCentersMs = [10, 30, 50, 70, 90];
  let state;

  function loadModel() {
    if (state) return state;
    const bytes = Uint8Array.from(atob(frozen.base64), char => char.charCodeAt(0));
    const littleEndian = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;
    const view = new DataView(bytes.buffer);
    const floats = littleEndian ? new Float32Array(bytes.buffer) :
      Float32Array.from({ length: bytes.length / 4 }, (_, i) => view.getFloat32(i * 4, true));
    state = Object.fromEntries(Object.entries(frozen.tensors).map(([name, [offset, count]]) =>
      [name, floats.subarray(offset, offset + count)]));
    return state;
  }

  function linear(input, weight, bias) {
    const output = new Float32Array(bias.length);
    for (let row = 0; row < output.length; row++) {
      const offset = row * input.length;
      let sum = bias[row];
      for (let col = 0; col < input.length; col++) sum += weight[offset + col] * input[col];
      output[row] = sum;
    }
    return output;
  }

  function layerNorm(input, weight, bias) {
    let mean = 0;
    for (const value of input) mean += value;
    mean /= input.length;
    let variance = 0;
    for (const value of input) variance += (value - mean) ** 2;
    const inverseSD = 1 / Math.sqrt(variance / input.length + 1e-5);
    return input.map((value, i) => (value - mean) * inverseSD * weight[i] + bias[i]);
  }

  // x * Phi(x), using the same normal-integral series as the wrist model port.
  // At |x| >= 8 the omitted tail changes no positive FP32 result and is negligible on the negative side.
  function gelu(x) {
    if (Math.abs(x) >= 8) return x > 0 ? x : 0;
    const square = x * x;
    let sum = x;
    let term = x;
    for (let k = 3; k < 257; k += 2) {
      term *= square / k;
      sum += term;
      if (Math.abs(term) <= 1e-15 * Math.abs(sum)) break;
    }
    return x * (0.5 + sum * Math.exp(-square / 2) / Math.sqrt(2 * Math.PI));
  }

  function add(left, right) {
    return left.map((value, i) => value + right[i]);
  }

  function attention(tokens, model) {
    // PyTorch stores query, key and value projections in consecutive row blocks.
    const packed = tokens.map(token => linear(token,
      model['history.self_attn.in_proj_weight'], model['history.self_attn.in_proj_bias']));
    const scores = new Float64Array(tokens.length);
    return packed.map(query => {
      const merged = new Float32Array(width);
      for (let head = 0; head < heads; head++) {
        const first = head * headWidth;
        const end = first + headWidth;
        let max = -Infinity;
        for (let j = 0; j < packed.length; j++) {
          let score = 0;
          for (let k = first; k < end; k++) score += query[k] * packed[j][width + k];
          scores[j] = score * inverseHeadScale;
          max = Math.max(max, scores[j]);
        }
        let denominator = 0;
        for (let j = 0; j < packed.length; j++) {
          scores[j] = Math.exp(scores[j] - max);
          denominator += scores[j];
        }
        for (let j = 0; j < packed.length; j++) scores[j] /= denominator;
        for (let k = first; k < end; k++) {
          let value = 0;
          for (let j = 0; j < packed.length; j++) value += scores[j] * packed[j][2 * width + k];
          merged[k] = value;
        }
      }
      return linear(merged, model['history.self_attn.out_proj.weight'], model['history.self_attn.out_proj.bias']);
    });
  }

  function mixedForecast(visible, hold) {
    const model = loadModel();
    const project = (input, name) => linear(input, model[name + '.weight'], model[name + '.bias']);
    const normalize = (input, name) => layerNorm(input, model[name + '.weight'], model[name + '.bias']);
    let sequence = Array.from({ length: bins }, (_, i) => {
      const token = new Float32Array(11);
      if (i < visible.length) {
        token[0] = (visible[i] - frozen.forceMean[i]) / frozen.forceScale[i];
        token[1] = 1;
      }
      // Eight unused EMG columns stay zero. Missing force bins keep their time feature.
      token[10] = pastCentersMs[i] / 160;
      return project(token, 'inp');
    });

    for (let pass = 0; pass < frozen.passes; pass++) {
      const attended = attention(sequence.map(token => normalize(token, 'history.norm1')), model);
      sequence = sequence.map((token, i) => {
        const residual = add(token, attended[i]);
        const hidden = project(normalize(residual, 'history.norm2'), 'history.linear1').map(gelu);
        return add(residual, project(hidden, 'history.linear2'));
      });
    }
    const residual = project(normalize(sequence[bins - 1], 'out.0'), 'out.1')[0];
    const f32 = Math.fround;
    const scale = f32(frozen.outputScale);
    const input = f32(f32(f32(hold) / scale) + residual);
    const impulse = f32(f32(input > 20 ? input : Math.log1p(Math.exp(input))) * scale);
    if (!Number.isFinite(impulse)) throw new RangeError('This window exceeds the numerical range of the model.');
    return impulse;
  }

  function baselines(visible) {
    const [first, middle, last] = visible.slice(-3);
    const centerMs = pastCentersMs[visible.length - 2];
    const average = (first + middle + last) / 3;
    const slope = (-20 * first + 20 * last) / 800;
    let total = 0;
    for (const time of futureCentersMs) total += Math.max(0, average + slope * (time - centerMs));
    return { hold_N_s: Math.max(0, last) * 0.1, trend_N_s: total * 0.02 };
  }

  function predict(payload) {
    const raw = payload?.force_N;
    if (!Array.isArray(raw) || raw.length !== bins) {
      throw new TypeError('Supply eight 20 ms force means in force_N.');
    }
    const gap = [4, 5, 6, 7].every(i => raw[i] === null) ? 80 : 0;
    const seen = gap ? 4 : bins;
    const visible = new Float32Array(seen);
    for (let i = 0; i < seen; i++) {
      const value = raw[i];
      if (!Number.isFinite(value)) {
        throw new TypeError('Use finite numbers, with null allowed only in all of the last four positions.');
      }
      if (Math.abs(value) > fp32Max) throw new RangeError('A force value exceeds FP32 range.');
      visible[i] = value;
    }

    const { hold_N_s, trend_N_s } = baselines(visible);
    // The published cutoff uses the raw fourth force mean before rounding the model input.
    const useModel = gap === 80 && raw[3] >= frozen.forceGate;
    const forecast_N_s = useModel ? mixedForecast(visible, hold_N_s) : gap ? hold_N_s : trend_N_s;
    const method = useModel ? 'mixed_activity' : gap ? 'hold_steady' : 'recent_trend';
    return { gap_ms: gap, forecast_duration_ms: 100, forecast_N_s, method, hold_N_s, trend_N_s };
  }

  globalThis.NeuroTranslateForce = Object.freeze({ predict });
})();
