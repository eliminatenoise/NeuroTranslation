const LEG_LABELS = {
  hip_flex:'hip forward lift', hip_abd:'hip side lift', knee_ext:'knee angle', ankle_dorsi:'ankle angle'
};
export const LEG_ANGLES = Object.freeze(['L', 'R'].flatMap(side =>
  Object.keys(LEG_LABELS).map(joint => `${joint}_${side}`)));
const fingers = ['index', 'middle', 'ring', 'little'];
export const DIGIT_ANGLES = Object.freeze([
  'thumb_mcp_flex', 'thumb_ip_flex',
  ...fingers.flatMap(digit => ['mcp','pip','dip'].map(joint => `${digit}_${joint}_flex`))
]);
const rightArm = ['r_shoulder_flex','r_shoulder_abd','r_elbow_flex'];
const rightDigits = [...fingers,'thumb'].map(digit => `r_${digit}_flex`);
const leftDirections = ['reach','upper'].flatMap(part => ['X','Y','Z'].map(axis => `left-${part}-${axis}`));
const DEGREES = '°';

function fields(angles, directions = []) {
  return new Map([...angles.map(id => [id,DEGREES]), ...directions.map(id => [id,'1'])]);
}
const poseFields = {
  legs: fields(LEG_ANGLES),
  left: fields(['left-elbow', ...DIGIT_ANGLES.map(id => `left-${id}`)], leftDirections),
  right: fields([...rightArm, ...rightDigits, ...DIGIT_ANGLES.map(id => `right-${id}`)])
};
const labels = {
  ...Object.fromEntries(LEG_ANGLES.map(id => [
    id, `${id.endsWith('_L') ? 'left' : 'right'} ${LEG_LABELS[id.slice(0,-2)]}`
  ])),
  'left-elbow':'left elbow bend',
  r_elbow_flex:'right elbow bend',
  r_shoulder_flex:'right shoulder forward lift',
  r_shoulder_abd:'right shoulder side lift',
  ...Object.fromEntries(rightDigits.map(id => [id, `right ${id.split('_')[1]} bend`]))
};
const digitLabel = {mcp:'base',pip:'middle',dip:'tip',ip:'tip'};

function angleLabel(id) {
  if (Object.hasOwn(labels,id)) return labels[id];
  const [side, bend] = id.split('-');
  const [digit,joint] = bend.split('_');
  return `${side} ${digit} ${digitLabel[joint]} bend`;
}

export function poseTracks(packet) {
  const streams = (packet?.streams ?? []).filter(stream => stream.frame === 'NeuroSurge game pose'
    && stream.modality === 'displacement' && stream.origin === 'inferred');
  return Object.fromEntries(Object.entries(poseFields).map(([region,channels]) => [
    region, streams.filter(stream => channels.has(stream.id)
      && stream.unit === channels.get(stream.id) && stream.values.some(Number.isFinite))
  ]));
}

export function anglesAt(tracks, index) {
  const angles = {};
  for (const track of tracks) {
    const value = track.values[index];
    if (Number.isFinite(value)) angles[track.id] = value;
  }
  return angles;
}

export function leftArmDirections(angles) {
  const read = part => ['X','Y','Z'].map(axis => angles[`left-${part}-${axis}`]);
  const bearing = read('reach'), upper = read('upper');
  const unit = v => Math.abs(Math.hypot(...v) - 1) <= 1e-12;
  return unit(bearing) && unit(upper) ? {bearing,upper} : null;
}

// A distal bone uses its own bend and the bends of the joints before it.
export function digitBends(segment) {
  const digit = /^(thumb|index|middle|ring|little)_(pp|mp|dp)$/u.exec(segment);
  if (!digit) return [];
  const depth = {pp:1,mp:2,dp:3}[digit[2]];
  return DIGIT_ANGLES.filter(id => id.startsWith(digit[1]+'_')).slice(0,depth);
}

function frameDescription(region, angles, {limits, notes}) {
  const keys = Object.keys(angles);
  let result;
  if (region === 'legs') {
    result = keys.length ? `${keys.length} of ${LEG_ANGLES.length} leg angles saved for this frame.`
      : 'No leg angles were saved for this frame.';
  } else {
    const side = region === 'left' ? 'Left' : 'Right';
    const fingers = keys.filter(id => id.startsWith(region+'-') && id.endsWith('_flex'));
    const arm = region === 'left' ? Number(Object.hasOwn(angles,'left-elbow'))
      : rightArm.filter(id => Object.hasOwn(angles,id)).length;
    const shared = region === 'right' ? rightDigits.filter(id => Object.hasOwn(angles,id)).length : 0;
    if (!arm && !fingers.length && !shared) return `No ${side.toLowerCase()} arm or hand angles were saved for this frame.`;
    const armText = arm ? `${arm} arm ${arm === 1 ? 'angle' : 'angles'}` : 'no arm angles';
    const handText = fingers.length ? `${fingers.length} individual finger ${fingers.length === 1 ? 'bend' : 'bends'}`
      : shared ? `${shared} single-bend finger ${shared === 1 ? 'estimate' : 'estimates'}` : 'no finger bends';
    result = `${side} side has ${armText} and ${handText} for this frame.`;
  }
  if (limits.length) {
    const changes = limits.map(({id,applied}) => `${angleLabel(id)} to ${Number(applied.toFixed(2))}°`);
    result += ` The skeleton limits ${changes.join(', ')}. The graphs keep the saved angles.`;
  }
  return [result,...notes].join(' ');
}

export function bindTakePose(panel) {
  const host = panel.querySelector('.take-pose-model');
  const status = panel.querySelector('[data-pose-status]');
  const area = panel.querySelector('select');
  let packet, tracks = poseTracks(null), index = 0;
  let active, model;

  function show() {
    const angles = anglesAt(tracks[area.value], index);
    const description = frameDescription(area.value, angles, model.show(angles));
    if (description !== status.textContent) status.textContent = description;
  }

  function close() {
    active?.abort();
    active = null;
    model = null;
    host.replaceChildren();
    status.textContent = '';
  }

  async function open() {
    close();
    if (!panel.open || panel.hidden) return;
    const controller = new AbortController();
    const {signal} = controller;
    active = controller;
    status.textContent = 'Loading the reference skeleton…';
    try {
      const {createPoseRenderer} = await import('./take-pose-renderer.03cfc96643fe55f4afa81c62301b556f7a1da73dc25487bb9e7156d91de74b5a.mjs');
      signal.throwIfAborted();
      const region = area.value;
      const handOnly = region !== 'legs' && !tracks[region].some(({id}) =>
        region === 'left' ? id === 'left-elbow' : rightArm.includes(id));
      const view = await createPoseRenderer(host, region, signal, () => {
        if (signal.aborted) return;
        close();
        status.textContent = 'The 3D view stopped. Reopen it to try again or use the graphs below.';
      }, {handOnly});
      signal.throwIfAborted();
      model = view;
      show();
    } catch {
      if (!signal.aborted) {
        close();
        status.textContent = 'The 3D view could not open. The graphs below still show the saved angles.';
      }
    }
  }

  panel.addEventListener('toggle', () => {
    if (!panel.open || panel.hidden) close();
    else if (!active) open();
  });
  area.addEventListener('change', open);

  return (take, frame) => {
    index = frame;
    if (packet !== take) {
      packet = take;
      tracks = poseTracks(packet);
      const available = [];
      for (const option of area.options) {
        option.disabled = tracks[option.value].length === 0;
        if (!option.disabled) available.push(option.value);
      }
      panel.hidden = !available.length;
      if (panel.hidden) {
        panel.open = false;
        close();
        return;
      }
      if (!available.includes(area.value)) area.value = available[0];
      if (panel.open) {
        open();
        return;
      }
    }
    if (model) show();
  };
}
