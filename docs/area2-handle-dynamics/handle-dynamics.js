/* Compact handle-forecast model. The game-independent inputs are nominally timed archived readings. */
(function (global) {
  'use strict';

  const dt = 0.02;
  const unpacked = new Map();

  const decoded = new WeakMap();

  function tensor(record) {
    if (decoded.has(record)) return decoded.get(record);
    const bytes = Uint8Array.from(atob(record.b64), char => char.charCodeAt(0));
    const values = record.type === 'f64' ? new Float64Array(bytes.buffer) : new Float32Array(bytes.buffer);
    if (record.shape.reduce((n, k) => n * k, 1) !== values.length) throw new Error('Invalid tensor size');
    decoded.set(record, values);
    return values;
  }

  function weights(name) {
    if (!unpacked.has(name)) {
      const model = global.HandleDynamicsWeights.models[name];
      if (!model) throw new Error('Unknown forecast weights: ' + name);
      const values = {};
      for (const [key, record] of Object.entries(model)) values[key] = tensor(record);
      unpacked.set(name, values);
    }
    return unpacked.get(name);
  }

  function linear(x, w, b) {
    const rows = b.length, cols = x.length;
    if (w.length !== rows * cols) throw new Error('Incompatible linear layer');
    return Array.from({length: rows}, (_, r) => {
      let sum = b[r];
      for (let i = 0; i < cols; i++) sum += w[r * cols + i] * x[i];
      return sum;
    });
  }

  function affine(x, w, name) { return linear(x, w[name + '.weight'], w[name + '.bias']); }

  function norm(x, w, name) {
    const mean = x.reduce((total, v) => total + v, 0) / x.length;
    const variance = x.reduce((total, v) => total + (v - mean) ** 2, 0) / x.length;
    const inv = 1 / Math.sqrt(variance + 1e-5);
    return x.map((v, i) => (v - mean) * inv * w[name + '.weight'][i] + w[name + '.bias'][i]);
  }

  function gelu(value) {
    // Evaluate the Gaussian error function for the same GELU variant as the fitted model.
    const a = Math.abs(value) / Math.SQRT2;
    const t = 1 / (1 + 0.3275911 * a);
    const polynomial = (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t;
    return 0.5 * value * (1 + Math.sign(value) * (1 - polynomial * Math.exp(-a * a)));
  }

  function softmax(values) {
    const peak = Math.max(...values);
    const exp = values.map(x => Math.exp(x - peak));
    const total = exp.reduce((a, b) => a + b, 0);
    return exp.map(x => x / total);
  }

  function features(rows, count, w) {
    const tokens = rows.map((row, t) => {
      const scaled = row.map((v, i) => i < count ? (v - w.mean[i]) / w.scale[i] : 0);
      return affine(scaled, w, 'embedding').map((v, j) => v + w.time_embedding[t * 24 + j]);
    });
    const projections = tokens.map(v => linear(norm(v, w, 'encoder.norm1'),
      w['encoder.self_attn.in_proj_weight'], w['encoder.self_attn.in_proj_bias']));
    // Only the last token is read out. Its single attention layer still sees every past token.
    const query = projections[projections.length - 1], attended = new Array(24).fill(0);
    for (let head = 0; head < 4; head++) {
      const start = 6 * head;
      const attention = softmax(projections.map(p => {
        let dot = 0;
        for (let j = start; j < start + 6; j++) dot += query[j] * p[24 + j];
        return dot / Math.sqrt(6);
      }));
      for (let t = 0; t < attention.length; t++) {
        for (let j = start; j < start + 6; j++) attended[j] += attention[t] * projections[t][48 + j];
      }
    }
    const finalToken = tokens[tokens.length - 1];
    const hidden = affine(attended, w, 'encoder.self_attn.out_proj').map((v,i) => v + finalToken[i]);
    const inner = affine(norm(hidden, w, 'encoder.norm2'), w, 'encoder.linear1').map(gelu);
    const state = affine(inner, w, 'encoder.linear2').map((v,i) => v + hidden[i]);
    return affine(affine(norm(state, w, 'output.0'), w, 'output.1').map(gelu), w, 'output.3');
  }

  function ridge(rows, motionOnly) {
    const w = weights(motionOnly ? 'motion-ridge' : 'ridge');
    const motion = rows.flatMap(r => r.slice(0,2));
    const x = motionOnly ? motion : motion.concat(rows.flatMap(r => r.slice(2,5)));
    const y = Array.from(w.intercept);
    for (let i = 0; i < x.length; i++) {
      const value = (x[i] - w.mean[i]) / w.scale[i];
      for (let j = 0; j < y.length; j++) y[j] += value * w.coef[i * y.length + j];
    }
    return Array.from({length:5}, (_, i) => y.slice(2*i, 2*i+2));
  }

  function simulate(v0, drive, damping, mass, dampingScale, enabled) {
    const velocity = v0.slice(), position = [0,0];
    return drive.map(force => {
      for (let axis = 0; axis < 2; axis++) {
        const external = enabled ? force[axis] : 0;
        velocity[axis] = (velocity[axis] + dt * external / mass) / (1 + dt * damping[axis] * dampingScale / mass);
        position[axis] += dt * velocity[axis];
      }
      return position.map(x => 1000*x);
    });
  }

  function meanPath(perSeed) {
    return perSeed[0].map((p,t) => p.map((_,axis) => perSeed.reduce((s,v) => s + v[t][axis],0) / perSeed.length));
  }

  function predict(example, options = {}) {
    const {family = 'ridge-start', inputs = 'force', lastForceXDeltaN = 0, lastMotionXDeltaMm = 0} = options;
    if (!['initial','ridge-start'].includes(family) || !['motion','force','spikes'].includes(inputs)) throw new Error('Unknown input condition or model family');
    const motionOnly = inputs === 'motion';
    if (!Number.isFinite(lastMotionXDeltaMm)) throw new Error('Position adjustment must be finite');
    if (!Number.isFinite(lastForceXDeltaN)) throw new Error('Force adjustment must be finite');
    if (!Array.isArray(example.inputRows) || example.inputRows.length !== 10) throw new Error('Expected ten history bins');
    const rows = example.inputRows.map(row => {
      if (!Array.isArray(row) || !(row.length === 8 || (motionOnly && row.length === 2)) || !row.every(v => Number.isFinite(Math.fround(v)))) throw new Error('Use ten finite history samples with the required input columns');
      const values = row.map(Math.fround);
      while (values.length < 8) values.push(0);
      return values;
    });
    rows[9][0] = Math.fround(rows[9][0] + lastMotionXDeltaMm);
    if (!motionOnly) rows[9][2] = Math.fround(rows[9][2] + lastForceXDeltaN);
    if (!Number.isFinite(rows[9][0]) || !Number.isFinite(rows[9][2])) throw new Error('The edited sample exceeds the numeric range');
    const initialVelocityMps = rows[9].slice(0,2).map(v => -v/(dt * 1000));
    const ridgePathMm = ridge(rows, motionOnly), count = motionOnly ? 2 : inputs === 'force' ? 5 : 8;
    const directPaths = [];
    const seeds = [7831,7832].map(seed => {
      const w = weights([family,inputs,'physics',seed].join('-'));
      const direct = weights([family,inputs,'direct',seed].join('-'));
      const raw = features(rows,count,w), rawDirect = features(rows,count,direct);
      const dampingNsPerM = Array.from(w.damping_parameter, v => Math.log1p(Math.exp(v)));
      const commandsN = [], directPath = [];
      const previousSpeed = initialVelocityMps.slice();
      for (let t = 0; t < 5; t++) {
        const force = [], pos = [];
        for (let a = 0; a < 2; a++) {
          let baselineForce, baselinePosition;
          if (family === 'ridge-start') {
            const prior = t === 0 ? 0 : ridgePathMm[t-1][a];
            const targetSpeed = (ridgePathMm[t][a]-prior)/(1000*dt);
            baselineForce = (targetSpeed*(1 + dt*dampingNsPerM[a])-previousSpeed[a])/dt;
            previousSpeed[a] = targetSpeed;
            baselinePosition = ridgePathMm[t][a];
          } else {
            baselineForce = 0;
            if (!motionOnly) {
              for (let j = 0; j < 3; j++) baselineForce += rows[9][2+j]*w.force_map[2*j+a];
            }
            baselinePosition = initialVelocityMps[a]*1000*(t+1)*dt;
          }
          force.push(baselineForce + raw[2*t+a]*w.force_scale[0]);
          pos.push(baselinePosition + rawDirect[2*t+a]*direct.direct_scale[t]);
        }
        commandsN.push(force);
        directPath.push(pos);
      }
      directPaths.push(directPath);
      return {seed,dampingNsPerM,commandsN,pathMm:simulate(initialVelocityMps,commandsN,dampingNsPerM,1,1,true)};
    });
    return {family,inputs,initialVelocityMps,seeds,pathMm:meanPath(seeds.map(s=>s.pathMm)),directPathMm:meanPath(directPaths),ridgePathMm};
  }

  function rollout(prediction, {massKg = 1, dampingScale = 1, driveEnabled = true} = {}) {
    if (!Number.isFinite(massKg) || massKg <= 0 || !Number.isFinite(dampingScale) || dampingScale < 0 || typeof driveEnabled !== 'boolean') {
      throw new Error('Use a positive mass, nonnegative damping, and an on/off drive.');
    }
    return meanPath(prediction.seeds.map(seed => simulate(prediction.initialVelocityMps,seed.commandsN,seed.dampingNsPerM,massKg,dampingScale,driveEnabled)));
  }

  global.HandleDynamics = Object.freeze({predict,rollout});
})(globalThis);
