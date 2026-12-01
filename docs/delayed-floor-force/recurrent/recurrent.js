// Offline inference for the recurrent force model, derived from the verified Force Switch port.
(() => {
  'use strict';

  const bins = 8;
  const width = 48;
  const heads = 4;
  const headWidth = width / heads;
  const inverseHeadScale = 1 / Math.sqrt(headWidth);
  const fp32Max = Math.fround(3.4028234663852886e38);
  const pastCentersMs = [-150, -130, -110, -90, -70, -50, -30, -10];
  const seenByGap = { 0: 8, 80: 4 };
  let defaultEngine;

  function decodeWeights(base64, tensors) {
    const bytes = Uint8Array.from(atob(base64), char => char.charCodeAt(0));
    if (bytes.length !== 19681 * 4) throw new Error('The recurrent force weights have the wrong size.');
    const littleEndian = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;
    const view = new DataView(bytes.buffer);
    const floats = littleEndian ? new Float32Array(bytes.buffer) :
      Float32Array.from({ length: bytes.length / 4 }, (_, i) => view.getFloat32(i * 4, true));
    return Object.fromEntries(Object.entries(tensors).map(([name, [offset, count]]) =>
      [name, floats.subarray(offset, offset + count)]));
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

  function recurrentForecast(visible, hold, spec, model, outputScale) {
    const project = (input, name) => linear(input, model[name + '.weight'], model[name + '.bias']);
    const normalize = (input, name) => layerNorm(input, model[name + '.weight'], model[name + '.bias']);
    let sequence = Array.from({ length: bins }, (_, i) => {
      const token = new Float32Array(11);
      if (i < visible.length) {
        token[0] = (visible[i] - spec.forceMean[i]) / spec.forceScale[i];
        token[1] = 1;
      }
      // Eight unused EMG columns stay zero. Missing force bins keep their time feature.
      token[10] = pastCentersMs[i] / 160;
      return project(token, 'inp');
    });

    for (let pass = 0; pass < spec.passes; pass++) {
      const attended = attention(sequence.map(token => normalize(token, 'history.norm1')), model);
      sequence = sequence.map((token, i) => {
        const residual = add(token, attended[i]);
        const hidden = project(normalize(residual, 'history.norm2'), 'history.linear1').map(gelu);
        return add(residual, project(hidden, 'history.linear2'));
      });
    }
    const residual = project(normalize(sequence[bins - 1], 'out.0'), 'out.1')[0];
    const f32 = Math.fround;
    const scale = f32(outputScale);
    const input = f32(f32(f32(hold) / scale) + residual);
    const impulse = f32(f32(input > 20 ? input : Math.log1p(Math.exp(input))) * scale);
    if (!Number.isFinite(impulse)) throw new RangeError('This window exceeds the numerical range of the model.');
    return impulse;
  }

  function readHistory(payload) {
    const raw = payload?.force_N;
    if (!Array.isArray(raw) || raw.length !== bins) {
      throw new TypeError('Supply eight 20 ms force means in force_N.');
    }
    const gap = [4, 5, 6, 7].every(i => raw[i] === null) ? 80 : 0;
    const seen = seenByGap[gap];
    for (let i = 0; i < seen; i++) {
      const value = raw[i];
      if (!Number.isFinite(value)) {
        throw new TypeError('Use finite numbers, with null allowed only in all of the last four positions.');
      }
      if (Math.abs(value) > fp32Max) throw new RangeError('A force value exceeds FP32 range.');
    }
    return { gap, seen, raw };
  }

  function create(bundle) {
    if (bundle?.schema_version !== 1 || !bundle.gaps || !bundle.models || !bundle.tensors ||
        !Number.isFinite(bundle.outputScale) || !Number.isFinite(Math.fround(bundle.outputScale)) ||
        Math.fround(bundle.outputScale) <= 0) {
      throw new TypeError('Load the recurrent force weights first.');
    }
    const { gaps, models, tensors, outputScale } = bundle;
    const specs = new Map();
    for (const [gap, spec] of Object.entries(gaps)) {
      const seen = seenByGap[gap];
      if (!seen || !Number.isSafeInteger(spec?.passes) || spec.passes < 1 ||
          typeof models[spec.weights] !== 'string' || !Array.isArray(spec.forceMean) ||
          !Array.isArray(spec.forceScale) || spec.forceMean.length !== seen || spec.forceScale.length !== seen) {
        throw new TypeError('The recurrent force gap configuration is invalid.');
      }
      for (let i = 0; i < seen; i++) {
        if (!Number.isFinite(spec.forceMean[i]) || !Number.isFinite(spec.forceScale[i]) || spec.forceScale[i] <= 0) {
          throw new TypeError('Recurrent force normalization requires finite means and positive scales.');
        }
      }
      specs.set(Number(gap), { ...spec, forceMean: [...spec.forceMean], forceScale: [...spec.forceScale] });
    }
    if (!specs.size) throw new TypeError('The recurrent force export must contain a gap.');
    const loaded = new Map();

    function predict(payload) {
      const { gap, seen, raw } = readHistory(payload);
      const spec = specs.get(gap);
      if (!spec) throw new RangeError(`No recurrent force model was exported for a ${gap} ms gap.`);
      // The cutoff and simple hold use the raw mean. The learned model uses rounded FP32 features.
      const latestRaw = raw[seen - 1];
      const hold_N_s = Math.max(0, latestRaw) * 0.1;
      const useModel = latestRaw >= 20;
      let forecast_N_s = hold_N_s;
      if (useModel) {
        if (!loaded.has(spec.weights)) loaded.set(spec.weights, decodeWeights(models[spec.weights], tensors));
        const visible = Float32Array.from({ length: seen }, (_, i) => raw[i]);
        const modelHold = Math.max(0, visible[seen - 1]) * 0.1;
        forecast_N_s = recurrentForecast(visible, modelHold, spec, loaded.get(spec.weights), outputScale);
      }
      return { gap_ms: gap, forecast_duration_ms: 100, forecast_N_s, hold_N_s,
        method: useModel ? 'recurrent' : 'hold_steady', passes: useModel ? spec.passes : 0 };
    }
    return Object.freeze({ predict, supportsGap: gap => specs.has(gap) });
  }

  function current() {
    defaultEngine ??= create(globalThis.NeuroTranslateRecurrentForceWeights);
    return defaultEngine;
  }

  globalThis.NeuroTranslateRecurrentForce = Object.freeze({
    create,
    predict: payload => current().predict(payload),
    supportsGap: gap => current().supportsGap(gap),
  });
})();
