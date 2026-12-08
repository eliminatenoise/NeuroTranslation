import { ACTIVATION_WAVE } from './ns-activation-wave.mjs';

/** Procedural display geometry for a simulated activation. Units are metres and seconds. */
export const STRAND = Object.freeze({
  segments: 38, burstSegments: 10, across: Object.freeze([-1, -0.34, -0.10, -0.038, 0, 0.038, 0.10, 0.34, 1]),
  profile: Object.freeze([0, 0.028, 0.15, 0.70, 1, 0.70, 0.15, 0.028, 0]),
  white: Object.freeze([0, 0, 0.04, 0.62, 1, 0.62, 0.04, 0, 0])
});

function fadingStrike(row, now, duration) {
  const fraction = Math.max(0, Math.min(1, (row.start + duration - now) / ACTIVATION_WAVE.retreat));
  if (fraction === 1) return row.link;
  const gain = fraction * fraction * (3 - 2 * fraction);
  return { ...row.link, level: row.peak * gain };
}

// Hold the established peak through the outward wave. As the wave retreats,
// fade both live and retained connections on that same clock.
export function strikeLinks(links, retained, startOf, now, duration) {
  if (!links.length && !retained.size) return links;
  const shown = [];
  for (const [id, row] of retained) {
    if (now < row.start || now - row.start >= duration || startOf(row.link.regionId) !== row.start)
      retained.delete(id);
    else row.seen = false;
  }
  for (const link of links) {
    const id = link.key, start = startOf(link.regionId), age = now - start;
    if (link.line === false || link.hint || link.hover || !(age >= 0 && age < duration)) {
      retained.delete(id); shown.push(link); continue;
    }
    let row = retained.get(id);
    if (!row) {
      row = { start, link, peak: link.level, seen: true };
      retained.set(id, row);
    }
    row.peak = Math.max(row.peak, link.level);
    row.link = link.level < row.peak ? { ...link, level: row.peak } : link;
    row.seen = true;
    shown.push(fadingStrike(row, now, duration));
  }
  for (const row of retained.values()) if (!row.seen) shown.push(fadingStrike(row, now, duration));
  return shown;
}

export function strandSeed(id) {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) h = Math.imul(h ^ id.charCodeAt(i), 16777619);
  return h >>> 0;
}

function noise(seed, i) {
  let x = Math.imul(i + 1, 0x1b873593) ^ seed;
  x = Math.imul(x ^ (x >>> 16), 0x85ebca6b);
  return ((x ^ (x >>> 13)) >>> 0) / 2147483648 - 1;
}

function channelOffset(seed, t, steps) {
  const sample = t * steps;
  const low = Math.floor(sample);
  const here = noise(seed, low);
  return here + (noise(seed, low + 1) - here) * (sample - low);
}

// Bends at three scales keep a continuous channel with sharp, irregular changes in direction.
// The main bends survive as the finer electrical filaments move on the simulation clock.
export function strandPath(out, a, b, seed, seconds, maximumOffset = 0.055) {
  const n = out.length / 3 - 1;
  const x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], len = Math.hypot(x, y, z);
  if (len < 1e-7) return false;
  const dx = x / len, dy = y / len, dz = z / len;
  let sx = 0, sy = dz, sz = -dy;
  if (Math.abs(dx) > 0.82) { sx = -dz; sy = 0; sz = dx; }
  const side = Math.hypot(sx, sy, sz);
  sx /= side; sy /= side; sz /= side;
  const ux = dy * sz - dz * sy, uy = dz * sx - dx * sz, uz = dx * sy - dy * sx;
  const fi = Math.max(0, seconds) * 6, frame = Math.floor(fi);
  const f = fi - frame, mix = f * f * (3 - 2 * f);
  const frameSeed = seed + Math.imul(frame, 1103515245), nextSeed = frameSeed + 1103515245;
  const arc = Math.min(maximumOffset, len * 0.32);
  out.set(a, 0); out.set(b, 3 * n);
  for (let i = 1; i < n; i++) {
    const s = (i + 0.24 * noise(seed, i + 59)) / n;
    const envelope = Math.sin(Math.PI * s) ** 0.64 * arc;
    const bend = (index) => {
      const backbone = channelOffset(seed + index, s, 4);
      const turns = channelOffset(seed + index + 97, s, 13);
      const teeth = noise(seed + index + 4867, i);
      const initial = noise(frameSeed, i + index), next = noise(nextSeed, i + index);
      return 0.68 * backbone + 0.53 * turns + 0.13 * teeth + 0.18 * (initial + (next - initial) * mix);
    };
    const u = envelope * bend(0), v = envelope * bend(271);
    out[3*i] = a[0] + x*s + sx*u + ux*v;
    out[3*i+1] = a[1] + y*s + sy*u + uy*v;
    out[3*i+2] = a[2] + z*s + sz*u + uz*v;
  }
  return true;
}

// Several short discharges leave the charged surface during the outward sweep.
export function burstPhase(age, index) {
  const start = .018 + index * .024;
  const t = (age - start) / (.47 - index * .019);
  if (!(t > 0 && t < 1)) return null;
  return { reach: 0.28 + 0.72 * (1 - (1 - t) ** 3), opacity: Math.min(1, t * 8) * (1 - t) ** 0.65 };
}

// Pick a real posed surface sample facing the camera, avoiding either remote tip of a long
// muscle. A second discharge starts at a different surface sample when possible.
export function surfaceContact(points, count, centre, eye, seed, exclude = -1) {
  const x = eye.x - centre[0], y = eye.y - centre[1], z = eye.z - centre[2];
  const len = Math.hypot(x, y, z) || 1;
  let best = -Infinity, chosen = -1;
  for (let i = 0; i < count; i++) {
    if (i === exclude) continue;
    const dx = points[3*i] - centre[0], dy = points[3*i+1] - centre[1], dz = points[3*i+2] - centre[2];
    const r = Math.max(1e-7, Math.hypot(dx, dy, dz));
    const score = (dx*x + dy*y + dz*z) / (len*r) - Math.min(0.75, r * 3) + 0.26 * noise(seed, i);
    if (score > best) { best = score; chosen = i; }
  }
  return chosen;
}

// The charge is composited with the lit tissue so the original fibre/shape detail remains
// visible between narrow, irregular filaments. The caller supplies its existing wave mask.
export const INFUSION_GLSL = `
float nsElectricVein(vec3 p, float t) {
  float bend = sin(p.y * 1.17 + p.z * 0.39) + 0.39 * sin(p.y * 4.7 - p.z * 1.38 + t);
  float d = abs(fract((p.x + 0.68*p.z + 0.54*bend) * 0.73) - 0.5);
  float aa = max(0.012, min(0.09, fwidth(d)));
  return 1.0 - smoothstep(0.014, 0.03 + aa, d);
}
`;

export const EYE_GLSL = `
uniform vec2 nsEyeCharge;
varying vec3 vNsEyeLocal;
float nsEyeSpark(vec2 p, float phase) {
  float a = atan(p.y, p.x + 0.00001), r = length(p);
  float jag = 0.16 * sin(16.0*r+phase) + 0.08 * sin(35.0*r-phase);
  float d = abs(sin(3.5 * (a + jag) + 0.44*sin(3.0*a)));
  return (1.0 - smoothstep(0.09, 0.22 + min(fwidth(d), 0.3), d)) * smoothstep(0.05,0.3,r);
}
`;

// The local eye coordinates are interpolated on the existing eye mesh and follow its pose.
// Negative atlas y points forward. Facets on the rear of a whole eye keep the resting shade.
export function patchElectricEye(shader, charge, part) {
  shader.uniforms.nsEyeCharge = charge;
  shader.vertexShader = 'attribute vec3 nsEyeLocal;\nvarying vec3 vNsEyeLocal;\n' +
    shader.vertexShader.replace('void main() {', 'void main() {\n vNsEyeLocal = nsEyeLocal;');
  const mask = part === 'whole' || part === 'sclera' ? '(0.20 + 0.80*smoothstep(-0.12, 0.72, -vNsEyeLocal.y))' : '1.0';
  shader.fragmentShader = EYE_GLSL + shader.fragmentShader.replace('#include <opaque_fragment>', `
    if (nsEyeCharge.x > 0.0) {
      vec2 eye = vNsEyeLocal.xz;
      float r = length(eye);
      float vein = nsEyeSpark(eye, nsEyeCharge.y);
      // A distant iris can cover only one or two pixels. Keep its blue core legible on
      // the eye surface itself, with a weaker glow on the sclera away from the iris.
      float smallEye = smoothstep(0.075, 0.40, max(fwidth(eye.x), fwidth(eye.y)));
      float iris = 1.0 - smoothstep(0.13, 0.71, r);
      float charge = nsEyeCharge.x * ${mask};
      outgoingLight += charge * (vec3(0.10, 0.56, 1.12) * (0.32 + 0.52*iris + 0.66*smallEye) +
                        vec3(1.2, 1.8, 2.3) * (0.58*iris + 1.35*vein));
    }
    #include <opaque_fragment>`);
}

export function digitPart(name) {
  const match = /\b(distal|middle|proximal) phalanx of (right|left) (thumb|(?:index|middle|ring|little) finger|(?:big|second|third|fourth|little) toe)\b/i.exec(name);
  return match && { joint: match[1].toLowerCase(), digit: (match[2]+' '+match[3]).toLowerCase() };
}

// The point furthest along the distal bone, away from its adjoining phalanx. Both source
// positions are in the same atlas frame before applying the retained mesh's pose.
export function digitSurface(xyz, base) {
  let x = 0, y = 0, z = 0;
  const n = xyz.length / 3;
  if (n < 1) return null;
  for (let i=0; i<xyz.length; i+=3) { x+=xyz[i]; y+=xyz[i+1]; z+=xyz[i+2]; }
  x = x/n - base.x; y = y/n - base.y; z = z/n - base.z;
  const len = Math.hypot(x,y,z);
  if (len < 1e-7) return null;
  const direction = [x/len, y/len, z/len];
  let best = -Infinity, at = 0;
  for (let i=0; i<xyz.length; i+=3) {
    const dot = xyz[i]*direction[0] + xyz[i+1]*direction[1] + xyz[i+2]*direction[2];
    if (dot > best) { best = dot; at = i; }
  }
  return { root: [xyz[at],xyz[at+1],xyz[at+2]], direction };
}

export function graspFlight(age, seed) {
  const t = (age - 0.024 * ((seed >>> 0)%5) / 4) / 0.29;
  if (!(t >= 0 && t < 1)) return null;
  const range = 0.022 + 0.014 * ((seed >>> 0)%23) / 22;
  return { tail: range*t**1.32, head: range*t**1.32 + (0.003 + 0.004*(1-t)),
    drop: 0.007*t*t, opacity: (1-t)*(0.85 + 0.15*Math.sin(Math.PI*t)) };
}
