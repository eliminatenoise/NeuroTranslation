/** Bind the standard Gamepad mapping after all controls return to neutral. */
export function attachGamepad({grip, activate, mirror, map, pause, region, action, orbit, available}) {
  let raf = 0, device = null, armed = false, previous = [], lastTime = 0;
  const held = button => Boolean(button?.pressed || button?.value > .55);
  const axis = value => Math.abs(value || 0) > .18 ? value : 0;

  function release() {
    grip(false);
    armed = false;
    previous = [];
    lastTime = 0;
  }
  function poll(now) {
    raf = 0;
    if (document.hidden) return;
    let devices;
    try { devices = Array.from(navigator.getGamepads?.() || []); } catch { return; }
    const pad = devices.find(p => p?.connected && p.mapping === 'standard');
    if (!pad) { release(); device = null; return; }
    const id = pad.index + ':' + pad.id;
    const buttons = pad.buttons.map(held), axes = pad.axes.map(axis);
    if (id !== device) { release(); device = id; }
    if (!armed) armed = !buttons.some(Boolean) && !axes.some(Boolean);
    else if (available()) {
      const first = n => buttons[n] && !previous[n];
      if (first(9)) pause();
      if (first(0)) activate();
      if (first(3)) mirror();
      if (first(10)) map();
      if (first(4) || first(12)) region(-1);
      if (first(5) || first(13)) region(1);
      if (first(14)) action(-1);
      if (first(15)) action(1);
      grip(Boolean(buttons[7]));
      if (axes[2] || axes[3]) {
        const dt = Math.min(.05, (now - (lastTime || now)) / 1000);
        orbit((axes[2] || 0) * dt * 2.4, -(axes[3] || 0) * dt * 2.0);
      }
    } else release();
    lastTime = now;
    previous = buttons;
    raf = requestAnimationFrame(poll);
  }
  function wake() { if (!raf && !document.hidden) raf = requestAnimationFrame(poll); }
  window.addEventListener('gamepadconnected', wake);
  window.addEventListener('gamepaddisconnected', () => { release(); device = null; wake(); });
  window.addEventListener('blur', release);
  document.addEventListener('visibilitychange', () => document.hidden ? release() : wake());
  wake();
  return {release, get armed() { return armed; }};
}
