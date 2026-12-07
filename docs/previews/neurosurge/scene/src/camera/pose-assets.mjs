const version = typeof __NS_CAMERA_ASSET_VERSION__ === 'string' ? __NS_CAMERA_ASSET_VERSION__ : '';

export function cameraAsset(path) {
  const url = new URL(path, import.meta.url);
  if (version) url.searchParams.set('v', version);
  return url.href;
}

export async function openCameraVision() {
  const vision = await import(cameraAsset('vendor/vision_bundle.mjs'));
  const fileset = await vision.FilesetResolver.forVisionTasks(new URL('vendor/wasm', import.meta.url).href);
  return {
    ...vision,
    fileset: {
      ...fileset,
      wasmLoaderPath: cameraAsset(fileset.wasmLoaderPath),
      wasmBinaryPath: cameraAsset(fileset.wasmBinaryPath)
    }
  };
}
