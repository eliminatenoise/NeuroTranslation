import {decodePack} from './ns-pack.f33fabea0ce8db6aea6688bced7c1a1e6f18e2d97ad20dc9eeca31511d615368.mjs';

export async function fetchAnatomy(url, signal) {
  const response = await fetch(url, {signal});
  if (!response.ok) throw new Error('Missing anatomy file');
  return response.json();
}

export async function fetchAnatomyPack(url, signal) {
  const response = await fetch(url, {signal});
  if (!response.ok) throw new Error('Missing anatomy pack');
  const bytes = await response.arrayBuffer();
  const header = new Uint8Array(bytes, 0, 2);
  const gzip = header[0] === 0x1f && header[1] === 0x8b;
  const packed = gzip
    ? await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    : bytes;
  signal.throwIfAborted();
  return decodePack(packed);
}

export function anatomyMesh(pack, asset) {
  const mesh = pack.meshes.get(`${asset.source_packet}/${asset.path}`);
  if (!mesh || mesh.sourceSha256 !== asset.sha256 || mesh.sourceBytes !== asset.bytes) {
    throw new Error('The rig and anatomy files disagree');
  }
  return mesh.mesh;
}
