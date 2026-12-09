import * as THREE from './take-three.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {bodyRigFromFile, bulkBody, BODY_JOINT_SHARES, clampBodyJointTargets, poseBodySegments} from './ns-body.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {bindMovementView} from './view-controls.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {anatomyMesh, fetchAnatomy, fetchAnatomyPack} from './take-pose-assets.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';
import {digitBends, DIGIT_ANGLES} from './take-pose.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs';

const lowerSegments = /^(pelvis|[lr]_(thigh|patella|shank|foot|toes|hallux))$/u;
const rightSegments = /^r_(girdle|clav|upperarm|forearm|radius|hand|(thumb|index|middle|ring|little)_(mc|pp|mp|dp))$/u;
const names = {legs:'the pelvis and legs',left:'the left arm and hand',right:'the right arm and hand'};

function neededLegAngles(segment) {
  if (segment === 'pelvis') return [];
  const side = segment[0].toUpperCase();
  const part = segment.slice(2);
  const hips = [`hip_flex_${side}`, `hip_abd_${side}`];
  if (part === 'thigh') return hips;
  const knee = [...hips, `knee_ext_${side}`];
  return part === 'patella' || part === 'shank' ? knee : [...knee, `ankle_dorsi_${side}`];
}

function rightHandAngles(angles) {
  const rightHand = {}, limits = [];
  for (const joint of DIGIT_ANGLES) {
    const id = 'right-'+joint, value = angles[id];
    if (!Number.isFinite(value)) continue;
    const [digit,part] = joint.split('_');
    const [, , lo, hi] = BODY_JOINT_SHARES[digit === 'thumb' ? 'thumb' : 'finger'][part];
    const applied = Math.max(lo, Math.min(hi, value));
    rightHand[joint] = applied;
    if (applied !== value) limits.push({id,applied});
  }
  return {rightHand,limits};
}

function rightBonePosed(segment, angles, rightHand) {
  const shoulder = Object.hasOwn(angles,'r_shoulder_flex') && Object.hasOwn(angles,'r_shoulder_abd');
  if (['r_girdle','r_clav','r_upperarm'].includes(segment)) return shoulder;
  if (segment === 'r_forearm' || segment === 'r_radius') return Object.hasOwn(angles,'r_elbow_flex');
  const bends = digitBends(segment.slice(2));
  if (!bends.length) return false;
  const digit = segment.split('_')[1];
  return bends.every(id => Object.hasOwn(rightHand,id) || Object.hasOwn(angles,`r_${digit}_flex`));
}

async function bodyAssets(region, signal) {
  const [rigFile, pack, body, arm, head, face, muscle] = await Promise.all([
    fetchAnatomy(new URL('./take-body-rig.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomyPack(new URL('./take-body.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.nspack', import.meta.url), signal),
    fetchAnatomy(new URL('./take-anatomy.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomy(new URL('./take-arm-manifest.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomy(new URL('./take-head-manifest.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomy(new URL('./take-face-manifest.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal),
    fetchAnatomy(new URL('./take-muscle-manifest.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.json', import.meta.url), signal)
  ]);
  // The stored body rig also knows about separate head, shoulder and muscle packets.
  const shoulder = arm.assets.filter(asset => Object.hasOwn(rigFile.rig.meshSegment,asset.element_id));
  const entries = [...body.assets, ...shoulder, ...head.assets, ...face.assets, ...muscle.assets];
  const rig = bodyRigFromFile(rigFile, entries);
  const legs = region === 'legs';
  const regionSegments = legs ? lowerSegments : rightSegments;
  const selected = body.assets.flatMap(asset => {
    const segment = rig.meshSegment[asset.element_id]?.segment;
    if (asset.kind !== 'bone' || !regionSegments.test(segment)) return [];
    return [{asset, segment, mesh:anatomyMesh(pack,asset)}];
  });
  if (!selected.length) throw new Error('No bones for this region');
  const raw = new Map(selected.map(({asset,mesh}) => [asset.element_id,mesh]));
  // Match the game's display shape before applying its joint transforms.
  const {meshesById} = bulkBody(selected.map(row => row.asset), raw);
  const bones = selected.map(({asset,segment}) => ({segment,mesh:meshesById.get(asset.element_id)}));
  return {
    bones,
    focus: legs ? null : rig.pivots.r_glenohumeral.point,
    frame(angles) {
      const notes = [];
      const {rightHand,limits} = rightHandAngles(angles);
      if (!Object.keys(angles).length) return {limits,notes};
      limits.push(...clampBodyJointTargets(angles).clamped.filter(({id}) => Object.hasOwn(angles,id)));
      const matrices = poseBodySegments(rig,angles,{rightHand});
      if (!legs && !(Object.hasOwn(angles,'r_shoulder_flex') && Object.hasOwn(angles,'r_shoulder_abd'))) {
        notes.push('The shoulder uses a reference position where angles are missing.');
      }
      if (!legs) {
        const shared = Object.keys(angles).some(id => /^r_(index|middle|ring|little|thumb)_flex$/u.test(id));
        if (shared) notes.push('A single recorded finger bend can supply any missing bends for that finger.');
      }
      return {
        limits,notes,
        matrixFor(segment) { return matrices[segment]; },
        posed(segment) {
          if (!legs) return rightBonePosed(segment,angles,rightHand);
          const needs = neededLegAngles(segment);
          return needs.length > 0 && needs.every(joint => Object.hasOwn(angles,joint));
        }
      };
    }
  };
}

export async function createPoseRenderer(host, region, signal, onLoss, {handOnly = false} = {}) {
  const anatomy = region === 'left' ? await (await import('./take-left-arm.c6c22463206457436cd0b8d2916a36ded5891e18f1280a44649ec22bd9ff0a15.mjs')).leftArmAssets(signal)
    : await bodyAssets(region, signal);
  signal.throwIfAborted();
  const {bones,focus} = anatomy;
  const canvas = host.ownerDocument.createElement('canvas');
  canvas.setAttribute('aria-label', `3D anatomical model of ${names[region]}`);
  const renderer = new THREE.WebGLRenderer({canvas, alpha:false, powerPreference:'low-power'});
  renderer.setClearColor(0x172627);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xf4f2dd, 0x7c979a, 2.2));
  const light = new THREE.DirectionalLight(0xffecd2, 2.1);
  light.position.set(-550, -850, 1100);
  scene.add(light);
  const posed = new THREE.MeshStandardMaterial({color:0xdaceac, roughness:.84});
  const reference = new THREE.MeshStandardMaterial({color:region === 'legs' ? 0x657a7b : 0x879b9e, roughness:.9});
  const group = new THREE.Group();
  const objects = bones.map(({segment,mesh}) => {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(mesh.positions, 3));
    geometry.setIndex(new THREE.BufferAttribute(mesh.indices, 1));
    geometry.computeVertexNormals();
    const bone = new THREE.Mesh(geometry, reference);
    bone.matrixAutoUpdate = false;
    group.add(bone);
    return {bone, segment};
  });
  scene.add(group);
  const box = new THREE.Box3().setFromObject(group);
  const framed = handOnly ? objects.filter(({segment}) => {
    const part = segment.replace(/^r_/u,'');
    return part === 'hand' || part === 'thumb_mc' || digitBends(part).length > 0;
  }) : objects;
  function frameBounds() {
    const bounds = new THREE.Box3(), placed = new THREE.Box3();
    for (const {bone} of framed) {
      bounds.union(placed.copy(bone.geometry.boundingBox).applyMatrix4(bone.matrix));
    }
    return bounds;
  }
  const homeBox = handOnly ? frameBounds() : box;
  const homeCentre = focus && !handOnly ? new THREE.Vector3(...focus) : homeBox.getCenter(new THREE.Vector3());
  // Hold the same camera while the take plays. For finger-only takes, start
  // close to the hand. Otherwise allow the arm to travel around the shoulder.
  const homeRadius = handOnly ? homeBox.getSize(new THREE.Vector3()).length() * .67
    : focus ? Math.max(homeCentre.distanceTo(box.min),homeCentre.distanceTo(box.max)) * 1.12
      : box.getSize(new THREE.Vector3()).z * .59;
  const centre = homeCentre.clone();
  let radius = homeRadius;
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 5000);
  camera.up.set(0,0,1);
  const homeYaw = region === 'right' ? 0.27 : -0.27;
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
    const halfHeight = radius * (focus ? Math.max(1,height/width) : 1) / zoom;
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
    home() {
      yaw = homeYaw;
      pitch = homePitch;
      centre.copy(homeCentre);
      radius = homeRadius;
      draw();
    }
  });
  const fit = focus && host.ownerDocument.createElement('button');
  if (fit) {
    fit.type = 'button';
    fit.textContent = 'Frame pose';
    fit.disabled = true;
    host.append(fit);
    fit.addEventListener('click', () => {
      const box = frameBounds();
      box.getCenter(centre);
      radius = box.getSize(new THREE.Vector3()).length() * .59;
      controls.resetOffsets();
      draw();
    }, {signal});
  }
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
      const {limits,notes,matrixFor,posed:bonePosed} = anatomy.frame(angles);
      group.visible = Boolean(matrixFor);
      if (fit) fit.disabled = !group.visible;
      if (group.visible) {
        for (const {bone,segment} of objects) {
          bone.matrix.fromArray(matrixFor(segment));
          bone.matrixWorldNeedsUpdate = true;
          bone.material = bonePosed(segment) ? posed : reference;
        }
      }
      draw();
      return {limits,notes};
    }
  };
}
