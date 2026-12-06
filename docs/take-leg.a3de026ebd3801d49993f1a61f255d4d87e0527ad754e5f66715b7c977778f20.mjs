const LEG_LABELS = Object.freeze({
  hip_flex:'hip forward lift', hip_abd:'hip side lift', knee_ext:'knee angle', ankle_dorsi:'ankle angle'
});
export const LEG_ANGLES = Object.freeze(['L', 'R'].flatMap(side =>
  Object.keys(LEG_LABELS).map(joint => `${joint}_${side}`)));

export function legTracks(packet) {
  return (packet?.streams ?? []).filter(stream => LEG_ANGLES.includes(stream.id)
    && stream.frame === 'NeuroSurge game pose' && stream.modality === 'displacement'
    && stream.origin === 'inferred' && stream.unit === '°'
    && stream.values.some(Number.isFinite));
}

export function anglesAt(tracks, index) {
  const angles = {};
  for (const track of tracks) {
    const value = track.values[index];
    if (Number.isFinite(value)) angles[track.id] = value;
  }
  return angles;
}

export function bindTakeLegs(panel) {
  const host = panel.querySelector('.take-leg-model');
  const status = panel.querySelector('[data-leg-status]');
  let packet, tracks = [], index = 0;
  let active, model;

  function show() {
    const angles = anglesAt(tracks, index);
    const recorded = Object.keys(angles).length;
    const limits = model.show(angles);
    status.textContent = recorded
      ? `${recorded} of ${LEG_ANGLES.length} leg angles saved for this frame.`
      : 'No leg angles were saved for this frame.';
    if (limits.length) {
      const adjustments = limits.map(({id,applied}) => {
        const side = id.endsWith('_L') ? 'left' : 'right';
        return `${side} ${LEG_LABELS[id.slice(0,-2)]} to ${Number(applied.toFixed(2))}°`;
      });
      status.append(` The skeleton limits ${adjustments.join(', ')}. The graphs keep the saved angles.`);
    }
  }

  function close() {
    active?.abort();
    active = null;
    model = null;
    host.replaceChildren();
    status.textContent = '';
  }

  panel.addEventListener('toggle', async () => {
    if (!panel.open || panel.hidden) {
      close();
      return;
    }
    if (active) return;
    const controller = new AbortController();
    active = controller;
    status.textContent = 'Loading the reference skeleton…';
    try {
      const {createLegRenderer} = await import('./take-leg-renderer.a3de026ebd3801d49993f1a61f255d4d87e0527ad754e5f66715b7c977778f20.mjs');
      if (controller.signal.aborted) return;
      const view = await createLegRenderer(host, controller.signal, () => {
        close();
        status.textContent = 'The 3D view stopped. Reopen it to try again or use the graphs below.';
      });
      if (controller.signal.aborted) return;
      model = view;
      show();
    } catch {
      if (!controller.signal.aborted) {
        close();
        status.textContent = 'The 3D view could not open. The graphs below still show the saved angles.';
      }
    }
  });

  return (take, frame) => {
    if (packet !== take) {
      packet = take;
      tracks = legTracks(packet);
      panel.hidden = !tracks.length;
      if (panel.hidden) {
        panel.open = false;
        close();
      }
    }
    index = frame;
    if (model) show();
  };
}
