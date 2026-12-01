import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { MeshoptSimplifier } from 'meshoptimizer';
import { decodePack } from '../../docs/previews/neurosurge/scene/src/ns-pack.mjs';

const game = new URL('../../docs/previews/neurosurge/', import.meta.url);
const output = new URL('mobile/', game);
const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const json = async (path) =>
  JSON.parse(await readFile(new URL(path, game), 'utf8'));
const pinned = JSON.parse(
  await readFile(new URL('sources.json', import.meta.url), 'utf8')
);
for (const [path, hash] of Object.entries(pinned.sha256)) {
  if (digest(await readFile(new URL(path, game))) !== hash)
    throw Error('Source changed: ' + path);
}
const index = await json('packs/PACK-INDEX.json');
const rigFile = await readFile(new URL('packs/BODY-RIG.json', game));
if (digest(rigFile) !== index.rig.sha256)
  throw Error('Body rig checksum mismatch');
const rig = JSON.parse(rigFile).rig;
const plans = [
  ['arm-brain', 'inputs/MESH-MANIFEST.json'],
  ['fullbody', 'inputs/FULLBODY-MESH-MANIFEST.json'],
  ['head', 'packets/bodyparts3d-head-r1/HEAD-MESH-MANIFEST.json'],
  ['face-muscles', 'packets/face-muscles-r1/FACE-MESH-MANIFEST.json'],
  [
    'missing-muscles',
    'packets/missing-muscles-r1/MISSING-MUSCLES-MESH-MANIFEST.json'
  ]
];
const sources = [],
  packHashes = {};
for (const [packName, manifest] of plans) {
  const pack = index.packs.find((p) => p.name === packName);
  const bytes = await readFile(new URL('packs/' + pack.file, game));
  if (digest(bytes) !== pack.sha256)
    throw Error('Pack checksum mismatch: ' + packName);
  packHashes[packName] = pack.sha256;
  const entries = decodePack(gunzipSync(bytes)).meshes;
  for (const asset of (await json(manifest)).assets) {
    const file = asset.path.split('/').at(-1);
    const meshKey = pack.keys.find((key) => key.endsWith('/' + file));
    const entry = entries.get(meshKey);
    if (!entry || entry.sourceSha256 !== asset.sha256)
      throw Error('Mesh provenance mismatch: ' + file);
    const id = asset.element_id;
    const label =
      asset.name ||
      asset.embedded_source_name ||
      asset.plain_name ||
      asset.concepts?.[0]?.en;
    if (!label) continue;
    const field = asset.groups?.join(' ') || '';
    const kind = /iris|sclera|lens/i.test(label)
      ? 'eye'
      : field.includes('brain')
        ? 'brain'
        : asset.kind || (field.includes('muscle') ? 'muscle' : 'bone');
    const side =
      ['left', 'right'].find((s) =>
        new RegExp('\\b' + s + '\\b', 'i').test(label)
      ) ||
      (['left', 'right'].includes(asset.laterality)
        ? asset.laterality
        : undefined);
    sources.push({
      id,
      label,
      kind,
      side,
      mesh: entry.mesh,
      segment: rig.meshSegment[id]?.segment
    });
  }
}
const byName = new Map(sources.map((s) => [s.label.toLowerCase(), s]));
const byId = new Map(sources.map((s) => [s.id, s]));

// The original left arm is animated by the separate game-arm rig. Use equivalent
// named right-arm bindings to identify its logical left segment, retaining its own geometry.
function segmentFor(part) {
  if (part.kind === 'brain' || part.kind === 'eye') return 'skull';
  if (part.segment) return part.segment;
  if (part.side !== 'left') return undefined;
  const twin =
    byName.get(part.label.toLowerCase().replace(/\bleft\b/g, 'right')) ||
    (part.id.endsWith('M') ? byId.get(part.id.slice(0, -1)) : undefined);
  if (!twin?.segment) return undefined;
  return twin.segment.replace(/^r_/, 'l_');
}

const superficial =
  /deltoid|biceps brachii|triceps brachii|brachialis|brachioradialis|extensor carpi|flexor carpi|extensor digitorum|palmaris longus|flexor digitorum superficialis|thenar|abductor pollicis brevis|hypothenar|pectoralis major|trapezius|latissimus dorsi|rectus abdominis|external oblique|serratus anterior|sternocleidomastoid|gluteus maximus|gluteus medius|rectus femoris|vastus medialis|vastus lateralis|sartorius|biceps femoris|semitendinosus|adductor longus|gastrocnemius|soleus|tibialis anterior|fibularis longus|occipitofrontalis|orbicularis|zygomaticus|nasalis|buccinator|masseter|temporalis|mentalis|depressor anguli oris|levator labii superioris/i;
const cortex =
  /precentral gyrus|postcentral gyrus|superior frontal gyrus|middle frontal gyrus|inferior frontal gyrus|superior parietal lobule|supramarginal gyrus|occipital lobe|superior temporal gyrus|middle temporal gyrus|angular gyrus|cerebellum/i;
const selected = sources
  .filter(
    (p) =>
      p.kind === 'bone' ||
      p.kind === 'eye' ||
      (p.kind === 'muscle' ? superficial.test(p.label) : cortex.test(p.label))
  )
  .map((p) => ({ ...p, segment: segmentFor(p) }));
for (const p of selected)
  if (!p.segment) throw Error('Missing segment: ' + p.id + ' ' + p.label);

const budget = 16150;
function weight(p) {
  const { min, max } = p.mesh.bounds;
  const extent = max.map((v, k) => v - min[k]).sort((a, b) => b - a);
  const landmark = /precentral gyrus|iris|sclera/i.test(p.label) ? 1.6 : 1;
  return Math.max(4, Math.sqrt(extent[0] * extent[1])) * landmark;
}
const weights = selected.map(weight),
  sum = weights.reduce((a, b) => a + b, 0);
const minFaces = 12;
const vertices = [],
  triangles = [],
  parts = [];
await MeshoptSimplifier.ready;
for (const [i, s] of selected.entries()) {
  const { positions, indices } = s.mesh;
  const target = Math.min(
    indices.length / 3,
    Math.round(
      minFaces + ((budget - selected.length * minFaces) * weights[i]) / sum
    )
  );
  const [faces] = MeshoptSimplifier.simplify(
    indices,
    positions,
    3,
    3 * target,
    0.2,
    ['Permissive']
  );
  const firstVertex = vertices.length / 3,
    firstTriangle = triangles.length / 3,
    local = new Map(),
    faceSet = new Set();
  const quantized = (v) =>
    [0, 1, 2].map((k) => Math.round(positions[3 * v + k]));
  function put(xyz) {
    const key = xyz.join(',');
    if (!local.has(key)) {
      local.set(key, vertices.length / 3);
      vertices.push(...xyz);
    }
    return local.get(key);
  }
  for (let k = 0; k < faces.length; k += 3) {
    const a = quantized(faces[k]),
      b = quantized(faces[k + 1]),
      c = quantized(faces[k + 2]);
    const u = b.map((v, k) => v - a[k]),
      v = c.map((x, k) => x - a[k]);
    if (
      u[1] * v[2] === u[2] * v[1] &&
      u[2] * v[0] === u[0] * v[2] &&
      u[0] * v[1] === u[1] * v[0]
    )
      continue;
    const tri = [put(a), put(b), put(c)],
      key = [...tri].sort((a, b) => a - b).join(',');
    if (!faceSet.has(key)) {
      triangles.push(...tri);
      faceSet.add(key);
    }
  }
  const vertexCount = vertices.length / 3 - firstVertex,
    triangleCount = triangles.length / 3 - firstTriangle;
  if (!triangleCount)
    throw Error('Part lost at millimetre precision: ' + s.label);
  const color =
    s.kind === 'bone'
      ? [206, 185, 148]
      : s.kind === 'brain'
        ? /precentral/i.test(s.label)
          ? [178, 121, 105]
          : [163, 126, 121]
        : s.kind === 'eye'
          ? /sclera/i.test(s.label)
            ? [215, 207, 179]
            : /iris/i.test(s.label)
              ? [81, 75, 56]
              : [49, 43, 37]
          : [149, 73, 54];
  parts.push({
    id: s.id,
    label: s.label,
    segment: s.segment,
    kind: s.kind,
    color,
    firstVertex,
    vertexCount,
    firstTriangle,
    triangleCount,
    ...(s.side && { side: s.side })
  });
}
if (
  vertices.length / 3 > 65535 ||
  vertices.some((x) => x < -32768 || x > 32767)
)
  throw Error('Mesh exceeds 16-bit format');
const bytes = Buffer.alloc(vertices.length * 2 + triangles.length * 2);
vertices.forEach((v, i) => bytes.writeInt16LE(v, 2 * i));
triangles.forEach((v, i) => bytes.writeUInt16LE(v, 2 * (vertices.length + i)));
const header = {
  format: 'neurosurge-mobile-1',
  vertexCount: vertices.length / 3,
  triangleCount: triangles.length / 3,
  sha256: digest(bytes),
  parts,
  sourcePacks: packHashes,
  rigSha256: index.rig.sha256,
  sourceCommit: pinned.sourceCommit,
  attribution: 'attribution.html',
  coordinates:
    'BodyParts3D 4.0 millimetres: +x subject left, +y posterior, +z up'
};
await mkdir(output, { recursive: true });
await writeFile(new URL('specimen.bin', output), bytes);
await writeFile(
  new URL('specimen.json', output),
  JSON.stringify(header) + '\n'
);
console.log(
  JSON.stringify({
    parts: parts.length,
    vertices: header.vertexCount,
    triangles: header.triangleCount,
    bytes: bytes.length,
    sha256: header.sha256
  })
);
