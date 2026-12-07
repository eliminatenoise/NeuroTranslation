import {build} from 'esbuild';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');

export async function buildCamera(root) {
  const dir = path.join(root, 'scene/src/camera');
  const assets = [
    'vendor/vision_bundle.mjs',
    'vendor/hand_landmarker.task',
    'vendor/pose_landmarker_lite.task',
    'vendor/wasm/vision_wasm_internal.js',
    'vendor/wasm/vision_wasm_internal.wasm',
    'vendor/wasm/vision_wasm_nosimd_internal.js',
    'vendor/wasm/vision_wasm_nosimd_internal.wasm'
  ];
  const assetDigests = {};
  const sources = [fileURLToPath(import.meta.url)];
  for (const asset of assets) {
    const file = path.join(dir, asset);
    assetDigests[asset] = hash(await readFile(file));
    sources.push(file);
  }
  const assetVersion = hash(JSON.stringify(assetDigests));
  const outputs = [];
  const files = {};

  function emit(entry, bytes) {
    const {name, ext} = path.parse(entry);
    const digest = hash(bytes);
    const filename = './' + name + '-' + digest + ext;
    files[entry] = {file: filename, sha256: digest, bytes: bytes.length};
    outputs.push([path.resolve(dir, filename), bytes]);
    return filename;
  }

  async function bundle(entry, format, define = {}) {
    const result = await build({
      absWorkingDir: root, entryPoints: [path.join(dir, entry)], bundle: true, write: false,
      format, platform: 'browser', target: ['es2022', 'safari15'], minify: true,
      keepNames: true, legalComments: 'inline', metafile: true,
      define: {...define, __NS_CAMERA_ASSET_VERSION__: JSON.stringify(assetVersion)}
    });
    if (result.outputFiles.length !== 1) throw Error('Expected a single camera bundle for ' + entry);
    sources.push(...Object.keys(result.metafile.inputs).map(file => path.resolve(root, file)));
    return emit(entry, result.outputFiles[0].contents);
  }

  async function link(entry, original, replacement) {
    const source = path.join(dir, entry);
    const input = await readFile(source, 'utf8');
    if (input.split(original).length !== 2) throw Error('Expected one camera runtime path in ' + entry);
    sources.push(source);
    return emit(entry, Buffer.from(input.replace(original, replacement)));
  }

  const helper = await bundle('hand-crop-worker.js', 'iife', {'import.meta.url': 'self.location.href'});
  const processor = await bundle('pose-processor.mjs', 'esm', {__NS_HAND_CROP__: JSON.stringify(helper)});
  const worker = await link('pose-worker.js', './pose-processor.mjs', processor);
  const frameModule = await link('pose-frame.mjs', './pose-processor.mjs', processor);
  const frame = await link('pose-frame.html', './pose-frame.mjs', frameModule);
  return {outputs, sources, routes: {worker, frame}, files, assetVersion, assetDigests};
}
