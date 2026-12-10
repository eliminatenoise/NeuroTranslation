// The native image has x to the right and y down. CSS preview mirroring happens
// later. A reflected input also reverses the detector's Left/Right convention.
export function cameraFacingSurface(image, side, width, height) {
  if (!['leftHand', 'rightHand'].includes(side) || !(width > 0 && height > 0) ||
      !Number.isFinite(width) || !Number.isFinite(height)) return null;
  const points = [0, 5, 9, 13, 17].map(index => image?.[index]);
  if (points.some(p => !p || !(p.x >= 0 && p.x <= 1) || !(p.y >= 0 && p.y <= 1) ||
      !Number.isFinite(p.x) || !Number.isFinite(p.y))) return null;

  const [wrist, ...bases] = points;
  const rays = bases.map(base => [(base.x - wrist.x) * width, (base.y - wrist.y) * height]);
  const [index, middle, , little] = rays;
  const length = Math.hypot(...middle);
  const breadth = Math.hypot(index[0] - little[0], index[1] - little[1]);
  // Require space on the image for the knuckles, and reject a narrow projection
  // before trying to interpret the order of their bases across the hand.
  if (length < 14 || breadth < 12 || breadth < .36 * length || breadth > 2.5 * length) return null;
  let winding;
  for (let i = 1; i < rays.length; i++) {
    const [ax, ay] = rays[i - 1], [bx, by] = rays[i];
    const area = ax * by - ay * bx;
    // Twice each projected triangle's area. Require both a small pixel margin
    // and a margin relative to the span, including on large close-up hands.
    if (Math.abs(area) < Math.max(9, .045 * length * length)) return null;
    const sign = Math.sign(area);
    if (winding !== undefined && sign !== winding) return null;
    winding = sign;
  }
  return winding === (side === 'leftHand' ? 1 : -1) ? 'palm' : 'back';
}
