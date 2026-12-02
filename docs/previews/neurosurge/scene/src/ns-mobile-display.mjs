// Device classification is shared by startup, resizing and graphics-loss recovery.
export function mobileDisplay(view) {
  if (!view) return false;
  const nav = view.navigator;
  return /Android|iPhone|iPad|iPod|Mobile/i.test(nav?.userAgent || '')
    || (nav?.maxTouchPoints > 1 && /Macintosh/i.test(nav.userAgent))
    || (view.matchMedia?.('(pointer: coarse)').matches && Math.min(view.innerWidth, view.innerHeight) <= 900);
}
export function nativePixelRatio(view) {
  const dpr = view?.devicePixelRatio;
  return Number.isFinite(dpr) && dpr > 0 ? dpr : 1;
}
