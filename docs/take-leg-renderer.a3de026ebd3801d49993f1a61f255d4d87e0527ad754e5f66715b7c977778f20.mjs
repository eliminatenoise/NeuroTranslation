import * as THREE from './take-three.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs';
import {bodyRigFromFile, bulkBody, clampBodyJointTargets, poseBodySegments} from './ns-body.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs';
import {decodePack} from './ns-pack.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs';
import {bindMovementView} from './view-controls.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs';

const lowerSegments = /^(pelvis|[lr]_(thigh|patella|shank|foot|toes|hallux))$/u;

function neededAngles(segment) {
  if (segment === 'pelvis') return [];
  const side = segment[0].toUpperCase();
  const part = segment.slice(2);
  const hips = [`hip_flex_${side}`, `hip_abd_${side}`];
  if (part === 'thigh') return hips;
  const knee = [...hips, `knee_ext_${side}`];
  return part === 'patella' || part === 'shank' ? knee : [...knee, `ankle_dorsi_${side}`];
}

async function bodyAssets(signal) {
  const responses = await Promise.all([
    fetch(new URL('./take-body-rig.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal}),
    fetch(new URL('./take-body.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.nspack', import.meta.url), {signal}),
    fetch(new URL('./take-anatomy.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal}),
    fetch(new URL('./take-arm-manifest.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal}),
    fetch(new URL('./take-head-manifest.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal}),
    fetch(new URL('./take-face-manifest.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal}),
    fetch(new URL('./take-muscle-manifest.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.json', import.meta.url), {signal})
  ]);
  if (responses.some(response => !response.ok)) throw new Error('Missing anatomy file');
  const [rigFile, packBytes, body, arm, head, face, muscle] = await Promise.all(
    responses.map((response,index) => index === 1 ? response.arrayBuffer() : response.json())
  );
  // The stored body rig also knows about separate head, shoulder and muscle packets.
  const shoulder = arm.assets.filter(asset => Object.hasOwn(rigFile.rig.meshSegment,asset.element_id));
  const entries = [...body.assets, ...shoulder, ...head.assets, ...face.assets, ...muscle.assets];
  const rig = bodyRigFromFile(rigFile, entries);
  const packedBytes = new Uint8Array(packBytes);
  const gzip = packedBytes[0] === 0x1f && packedBytes[1] === 0x8b;
  const rawPack = gzip
    ? await new Response(new Blob([packedBytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    : packBytes;
  const pack = decodePack(rawPack);
  const selected = body.assets.flatMap(asset => {
    const segment = rig.meshSegment[asset.element_id]?.segment;
    if (asset.kind !== 'bone' || !lowerSegments.test(segment)) return [];
    const packed = pack.meshes.get(`${asset.source_packet}/${asset.path}`);
    if (!packed || packed.sourceSha256 !== asset.sha256 || packed.sourceBytes !== asset.bytes) {
      throw new Error('The rig and anatomy files disagree');
    }
    return [{asset, segment, mesh:packed.mesh}];
  });
  if (!selected.length) throw new Error('No lower-body bones');
  const raw = new Map(selected.map(({asset,mesh}) => [asset.element_id,mesh]));
  // Match the game's display shape before applying its joint transforms.
  const {meshesById} = bulkBody(selected.map(row => row.asset),raw);
  const bones = selected.map(({asset,segment}) => ({segment,mesh:meshesById.get(asset.element_id)}));
  return {rig, bones};
}

export async function createLegRenderer(host, signal, onLoss) {
  const {rig, bones} = await bodyAssets(signal);
  signal.throwIfAborted();
  const canvas = host.ownerDocument.createElement('canvas');
  canvas.setAttribute('aria-label', '3D anatomical model of the pelvis and legs');
  const renderer = new THREE.WebGLRenderer({canvas, alpha:false, powerPreference:'low-power'});
  renderer.setClearColor(0x172627);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xf4f2dd, 0x7c979a, 2.2));
  const light = new THREE.DirectionalLight(0xffecd2, 2.1);
  light.position.set(-550, -850, 1100);
  scene.add(light);
  const posed = new THREE.MeshStandardMaterial({color:0xdaceac, roughness:.84});
  const reference = new THREE.MeshStandardMaterial({color:0x657a7b, roughness:.9});
  const group = new THREE.Group();
  const objects = bones.map(({segment,mesh}) => {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(mesh.positions, 3));
    geometry.setIndex(new THREE.BufferAttribute(mesh.indices, 1));
    geometry.computeVertexNormals();
    const bone = new THREE.Mesh(geometry, reference);
    bone.matrixAutoUpdate = false;
    group.add(bone);
    return {bone, segment, needs:neededAngles(segment)};
  });
  scene.add(group);
  const box = new THREE.Box3().setFromObject(group);
  const centre = box.getCenter(new THREE.Vector3());
  const heightMm = box.getSize(new THREE.Vector3()).z * 1.18;
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 5000);
  camera.up.set(0,0,1);
  const homeYaw = -0.27;
  const homePitch = 0.14;
  let yaw = homeYaw, pitch = homePitch;
  host.append(canvas);

  function draw() {
    const {clientWidth:width, clientHeight:height} = canvas;
    if (!width || !height || signal.aborted) return;
    const {zoom,panX,panY} = controls.state;
    const density = host.ownerDocument.defaultView.devicePixelRatio || 1;
    if (canvas.width !== Math.floor(width * density) || canvas.height !== Math.floor(height * density)) {
      renderer.setPixelRatio(density);
      renderer.setSize(width, height, false);
    }
    const halfHeight = heightMm / (2 * zoom);
    const mmPerPixel = 2 * halfHeight / height;
    const halfWidth = width * mmPerPixel / 2;
    camera.left = -halfWidth - panX * mmPerPixel;
    camera.right = halfWidth - panX * mmPerPixel;
    camera.top = halfHeight + panY * mmPerPixel;
    camera.bottom = -halfHeight + panY * mmPerPixel;
    camera.position.set(centre.x + 1800 * Math.cos(pitch) * Math.sin(yaw),
      centre.y - 1800 * Math.cos(pitch) * Math.cos(yaw), centre.z + 1800 * Math.sin(pitch));
    camera.lookAt(centre);
    camera.updateProjectionMatrix();
    renderer.render(scene,camera);
  }

  const controls = bindMovementView(canvas, {
    draw, signal,
    orbit(dx,dy) {
      yaw += dx * Math.PI/180;
      pitch = Math.max(-1.4, Math.min(1.4, pitch + dy * Math.PI/180));
      draw();
    },
    home() { yaw = homeYaw; pitch = homePitch; draw(); }
  });
  const resize = new ResizeObserver(draw);
  resize.observe(canvas);
  canvas.addEventListener('webglcontextlost', onLoss, {once:true, signal});
  signal.addEventListener('abort', () => {
    resize.disconnect();
    for (const {bone} of objects) bone.geometry.dispose();
    posed.dispose();
    reference.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
  }, {once:true});

  return {
    show(angles) {
      group.visible = Object.keys(angles).length > 0;
      if (group.visible) {
        const matrices = poseBodySegments(rig, angles);
        for (const {bone,segment,needs} of objects) {
          bone.matrix.fromArray(matrices[segment]);
          bone.matrixWorldNeedsUpdate = true;
          bone.material = needs.length && needs.every(joint => Object.hasOwn(angles,joint)) ? posed : reference;
        }
      }
      draw();
      return clampBodyJointTargets(angles).clamped.filter(({id}) => Object.hasOwn(angles,id));
    }
  };
}
