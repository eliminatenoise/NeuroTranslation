// Specimen lighting is expressed in view space, beside the examination lamp.
// Meshes, teaching colours and the emissive movement pass remain independent.
export const RAW_LOOK = Object.freeze({
  on: true,
  light: Object.freeze([-0.42, 0.65, 0.74]),
  ambient: 0.31, direct: 0.65, wrap: 0.18, back: 0.90, gamma: 1.10,
  flat: false,
  room: Object.freeze([0.0021, 0.0010, 0.0016]), roomPool: Object.freeze([0.0062, 0.0041, 0.0051]),
  bone: 0xd6c9ac, muscleFloor: 0.01, muscleFloorKeep: 1, muscleFloorRef: 0.0621,
  ink: Object.freeze({ colour: Object.freeze([0.16, 0.13, 0.10]), hex: 0x292119, css: 0.70, alpha: 0.09, innerCss: 0.50, innerAlpha: 0.035, farShare: 0.4 })
});

const f = v => Number.isInteger(v) ? v.toFixed(1) : String(v);

export function rawLightDir(o = RAW_LOOK) {
  const l = o.light, n = Math.hypot(...l) || 1;
  return l.map(x => x / n);
}

export function rawShade(n, front = true, o = RAW_LOOK) {
  const L = rawLightDir(o), wrap = o.wrap || 0;
  const facing = n[0] * L[0] + n[1] * L[1] + n[2] * L[2];
  const diffuse = Math.max(0, (facing + wrap) / (1 + wrap));
  const shade = (o.ambient + o.direct * diffuse) * (front ? 1 : o.back);
  return { shade, linear: Math.pow(shade, o.gamma) };
}

export function rawShadeGlsl(name = 'nsRawK', normalExpr = 'normal', viewPosExpr = 'vViewPosition', o = RAW_LOOK) {
  const L = rawLightDir(o), wrap = o.wrap || 0;
  const direction = o.uniformDirection || `vec3( ${L.map(f).join(', ')} )`;
  const n = o.flat ? `normalize( cross( dFdx( ${viewPosExpr} ), dFdy( ${viewPosExpr} ) ) )` : `normalize( ${normalExpr} )`;
  return `float ${name} = max( ( dot( ${n}, ${direction} ) + ${f(wrap)} ) / ${f(1 + wrap)}, 0.0 );
    ${name} = pow( ( ${f(o.ambient)} + ${f(o.direct)} * ${name} ) * ( gl_FrontFacing ? 1.0 : ${f(o.back)} ), ${f(o.gamma)} );`;
}

export const RAW_HOOKS = Object.freeze({
  ao: '#include <aomap_fragment>', normal: '#include <normal_fragment_begin>',
  lights: Object.freeze(['#include <lights_fragment_begin>', '#include <lights_fragment_maps>', '#include <lights_fragment_end>'])
});

// Relative broad and narrow reflections of a non-metallic surface under the lamp.
const REFLECTION = Object.freeze({
  bone: [0.017, 0.006], muscle: [0.044, 0.030], vessel: [0.046, 0.034],
  nerve: [0.033, 0.014], eye: [0.065, 0.095], organ: [0.060, 0.035], cap: [0.027, 0.010],
  other: [0.035, 0.016]
});

const BONE_NOISE = `vec4 nsBoneHash(vec4 p) {
  p = fract(p * 0.1031);
  p *= p + 33.33;
  return fract(p * (p + p));
}
float nsBoneNoise(vec3 p) {
  vec3 cell = floor(p), t = fract(p);
  t *= t * (3.0 - 2.0 * t);
  vec4 lattice = dot(cell, vec3(1., 37., 113.)) + vec4(0., 37., 113., 150.);
  vec4 h = mix(nsBoneHash(lattice), nsBoneHash(lattice + 1.), t.x);
  return mix(mix(h.x, h.y, t.y), mix(h.z, h.w, t.y), t.z);
}\n`;

export function patchRawShaders(vertexShader, fragmentShader, o = RAW_LOOK, opts = {}) {
  if (typeof vertexShader !== 'string' || typeof fragmentShader !== 'string' ||
    !fragmentShader.includes(RAW_HOOKS.ao) || !fragmentShader.includes(RAW_HOOKS.normal) ||
    !fragmentShader.includes('reflectedLight') || fragmentShader.includes('nsRawK')) return null;

  const kind = opts.kind || (opts.floor > 0 ? 'muscle' : 'other');
  const reflection = REFLECTION[kind] || REFLECTION.other;
  const muscle = kind === 'muscle' && fragmentShader.includes('float nsFascia');
  const bone = kind === 'bone' && vertexShader.includes('#include <begin_vertex>');
  const hdrBoost = fragmentShader.includes('vec4 nsPu =') && fragmentShader.includes('uniform vec4 nsCharge');
  let vs = vertexShader, fs = fragmentShader;
  for (const h of RAW_HOOKS.lights) fs = fs.split(h).join('');
  if (bone) {
    vs = 'varying vec3 nsBoneAtlasMm;\n' + vs.replace('#include <begin_vertex>', '#include <begin_vertex>\nnsBoneAtlasMm = position;');
    fs = 'varying vec3 nsBoneAtlasMm;\n' + BONE_NOISE + fs;
  }
  fs = fs.replace(RAW_HOOKS.ao, `${RAW_HOOKS.ao}
  {
    ${rawShadeGlsl('nsRawK', 'normal', 'vViewPosition', o)}
    ${Number.isFinite(opts.floor) && opts.floor > 0 ? `nsRawK = max(nsRawK, ${f(Math.min(1, opts.floor / (opts.ref || 1)))});` : ''}
    vec3 nsAlbedo = diffuseColor.rgb;
    ${bone ? `float cloud = nsBoneNoise(nsBoneAtlasMm * 0.057);
    vec3 grainP = nsBoneAtlasMm * 0.58;
    float grainFade = 1.0 - smoothstep(0.38, 1.3, length(fwidth(grainP)));
    float fine = (nsBoneNoise(grainP) - 0.5) * grainFade;
    nsAlbedo *= mix(vec3(0.91, 0.85, 0.73), vec3(1.075, 1.07, 1.06), cloud) * (1.0 + 0.08 * fine);` : ''}
    vec3 nsView = normalize(vViewPosition);
    vec3 nsLight = ${o.uniformDirection || `vec3(${rawLightDir(o).map(f).join(', ')})`};
    vec3 nsHalf = normalize(nsLight + nsView);
    float nsNH = max(dot(normalize(normal), nsHalf), 0.0);
    float nsExposure = smoothstep(-0.05, 0.38, dot(normalize(normal), nsLight));
    float nsShine = ${f(reflection[0])} * pow(nsNH, 13.0) + ${f(reflection[1])} * pow(nsNH, 48.0);
    ${muscle ? 'nsShine *= mix(0.67, 1.85, max(nsFascia, nsMTd)) * (1.0 - 0.70 * nsMGlow);' : ''}
    reflectedLight.directDiffuse = nsAlbedo * nsRawK;
    reflectedLight.indirectDiffuse = vec3(0.0);
    reflectedLight.directSpecular = vec3(1.0, 0.97, 0.91) * nsShine * nsExposure;
    reflectedLight.indirectSpecular = vec3(0.0);
  }${hdrBoost ? '\n  if (nsCharge.z > 0.5) totalEmissiveRadiance *= 1.0 + nsHdrBoost.x * max(nsPu.x - nsHdrBoost.y, 0.0);' : ''}`);
  if (hdrBoost && !/uniform\s+vec4\s+nsHdrBoost\s*;/.test(fs)) fs = 'uniform vec4 nsHdrBoost;\n' + fs;
  return { vertexShader: vs, fragmentShader: fs, hdrBoost };
}
