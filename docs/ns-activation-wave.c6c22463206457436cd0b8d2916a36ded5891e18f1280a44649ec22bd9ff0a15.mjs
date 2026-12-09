/** Shared display timing for the virtual activation wave. Times are seconds. */
export const ACTIVATION_WAVE = Object.freeze({
  spread: 0.38, hold: 0.07, retreat: 0.52, feather: 0.075, seed: 0.055
});

const { spread, hold, retreat, feather, seed } = ACTIVATION_WAVE;
export const ACTIVATION_WAVE_SECONDS = spread + hold + retreat;

function smooth(value) {
  const t = Math.max(0, Math.min(1, value));
  return t * t * (3 - 2 * t);
}

/** Normalized radius from the activation point to the outer surface. */
export function activationWaveRadius(ageSeconds) {
  if (!(ageSeconds >= 0 && ageSeconds < ACTIVATION_WAVE_SECONDS)) return -1;
  const full = 1 + feather;
  if (ageSeconds < spread) return seed + (full - seed) * smooth(ageSeconds / spread);
  if (ageSeconds < spread + hold) return full;
  return full - (full + feather) * smooth((ageSeconds - spread - hold) / retreat);
}

export function activationWaveMask(normalizedDistance, radius) {
  return 1 - smooth((normalizedDistance - radius + feather) / (2 * feather));
}

/** Use a quiet whole-surface fade when the player has reduced motion enabled. */
export function activationWaveGain(distance, ageSeconds, reduced = false) {
  if (!reduced) return activationWaveMask(distance, activationWaveRadius(ageSeconds));
  return smooth(ageSeconds / spread) * (1 - smooth((ageSeconds - spread - hold) / retreat));
}

const gl = value => value.toFixed(6);
export const ACTIVATION_WAVE_GLSL = [
  'float nsWaveRadius( float age ) {',
  '  if ( age < 0.0 || age >= ' + gl(ACTIVATION_WAVE_SECONDS) + ' ) return -1.0;',
  '  if ( age < ' + gl(spread) + ' ) return mix( ' + gl(seed) + ', ' + gl(1 + feather) + ', smoothstep( 0.0, ' + gl(spread) + ', age ) );',
  '  return mix( ' + gl(1 + feather) + ', ' + gl(-feather) + ', smoothstep( ' + gl(spread + hold) + ', ' + gl(ACTIVATION_WAVE_SECONDS) + ', age ) );',
  '}',
  'float nsWaveMask( float distance, float radius ) {',
  '  return 1.0 - smoothstep( radius - ' + gl(feather) + ', radius + ' + gl(feather) + ', distance );',
  '}',
  'float nsWaveReducedGain( float age ) {',
  '  return smoothstep( 0.0, ' + gl(spread) + ', age ) * ( 1.0 - smoothstep( ' + gl(spread + hold) + ', ' + gl(ACTIVATION_WAVE_SECONDS) + ', age ) );',
  '}'
].join('\n');

/** Bake one distance field over all pieces of a surface. The seed is a
 * real surface point nearest the middle, so a hollow surface can light there.
 * The distance field belongs to rest geometry and follows it during animation. */
export function activationSurfaceDistances(parts) {
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  for (const xyz of parts) for (let offset = 0; offset < xyz.length; offset += 3) {
    for (let axis = 0; axis < 3; axis++) {
      const value = xyz[offset + axis];
      if (value < lo[axis]) lo[axis] = value;
      if (value > hi[axis]) hi[axis] = value;
    }
  }
  if (!Number.isFinite(lo[0])) return parts.map(() => new Float32Array(0));
  const spans = hi.map((value, axis) => value - lo[axis]);
  const minimum = Math.max(1e-9, Math.max(...spans) * 0.08);
  const sx = 1 / Math.max(minimum, spans[0]);
  const sy = 1 / Math.max(minimum, spans[1]);
  const sz = 1 / Math.max(minimum, spans[2]);
  let cx = (lo[0] + hi[0]) * 0.5, cy = (lo[1] + hi[1]) * 0.5, cz = (lo[2] + hi[2]) * 0.5;
  let anchor = null, closest = Infinity;
  for (const xyz of parts) for (let i = 0; i < xyz.length; i += 3) {
    const d = ((xyz[i] - cx) * sx) ** 2 + ((xyz[i + 1] - cy) * sy) ** 2 + ((xyz[i + 2] - cz) * sz) ** 2;
    if (d < closest) { closest = d; anchor = [xyz[i], xyz[i + 1], xyz[i + 2]]; }
  }
  [cx, cy, cz] = anchor;
  let far = 0;
  const fields = parts.map(xyz => {
    const values = new Float32Array(xyz.length / 3);
    for (let i = 0; i < xyz.length; i += 3) {
      const d = Math.sqrt(((xyz[i] - cx) * sx) ** 2 + ((xyz[i + 1] - cy) * sy) ** 2 + ((xyz[i + 2] - cz) * sz) ** 2);
      values[i / 3] = d;
      if (d > far) far = d;
    }
    return values;
  });
  if (far > 0) for (const values of fields) for (let i = 0; i < values.length; i++) values[i] /= far;
  return fields;
}
