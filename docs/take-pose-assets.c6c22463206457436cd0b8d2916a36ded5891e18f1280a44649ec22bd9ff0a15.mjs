import {decodePack} from './ns-pack.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';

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
