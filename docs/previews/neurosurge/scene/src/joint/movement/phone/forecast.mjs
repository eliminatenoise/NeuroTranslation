import {dense, layernorm, block} from './math.mjs';

export async function loadForecaster() {
  const [specResponse, weightsResponse] = await Promise.all([fetch('./weights.json'), fetch('./weights.bin')]);
  if (!specResponse.ok || !weightsResponse.ok) throw new Error('The trained model files could not be opened.');
  const spec = await specResponse.json();
  const bytes = await weightsResponse.arrayBuffer();
  if (bytes.byteLength !== spec.values * 4) throw new Error('The trained weight file is incomplete.');
  const fingerprint = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)),
    v => v.toString(16).padStart(2, '0')).join('');
  if (fingerprint !== spec.sha256) throw new Error('The trained weight file has changed.');
  return makeForecaster(spec, bytes);
}

export function makeForecaster(spec, bytes) {
  const weights = {};
  for (const [name, d] of Object.entries(spec.layout)) {
    weights[name] = new Float32Array(bytes, d.offset * 4, d.length);
  }
  return function calculate(tokens, recent, phase) {
    if (tokens.length !== 512 || recent.length !== 16 || phase.length !== 3 ||
        !tokens.every(Number.isFinite) || !recent.every(Number.isFinite) || !phase.every(Number.isFinite)) {
      throw new Error('This recording needs eight rows of camera measurements and their motion history.');
    }
    let values = Array.from({length:8}, (_, t) => {
      const row = dense(tokens.subarray(64 * t, 64 * (t + 1)), weights['input.weight'], weights['input.bias'], 48);
      return row.map((v, j) => v + weights.position[t * 48 + j]);
    });
    for (let layer = 0; layer < 2; layer++) values = block(values, weights, layer);
    const z = layernorm(values[7], weights['norm.weight'], weights['norm.bias']);
    const physical = [0, recent[3], recent.reduce((s, v, i) => s + v * spec.ridge[i], 0), phase[0]];
    const logits = dense(z, weights['mix.weight'], weights['mix.bias'], 4);
    const max = Math.max(...logits);
    const exp = Array.from(logits, v => Math.exp(v - max));
    const sum = exp.reduce((a, b) => a + b);
    const correction = 45 * Math.tanh(dense(z, weights['residual.weight'], weights['residual.bias'], 1)[0]);
    const compact = correction + physical.reduce((s, v, i) => s + v * exp[i] / sum, 0);
    return {compact, stationary:0, velocity:physical[1], linear:physical[2], replay:physical[3]};
  };
}
