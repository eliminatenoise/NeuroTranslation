/** A camera permission dialog can take focus while its tab stays visible. */
export function waitForVisibleCameraFocus() {
  let cancel;
  const ready = new Promise(resolve => {
    const finish = value => {
      window.removeEventListener('focus', resume);
      clearTimeout(deadline);
      resolve(value);
    };
    const resume = () => {
      if (!document.hidden && document.hasFocus()) finish(true);
    };
    const deadline = setTimeout(() => finish(false), 15000);
    cancel = () => finish(false);
    window.addEventListener('focus', resume);
    resume();
  });
  return {ready, cancel};
}
