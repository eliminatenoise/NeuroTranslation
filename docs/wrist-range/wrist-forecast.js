/* Computes wrist displacement and a calibrated error radius from optical positions. */
"use strict";
function createWristForecast(weights) {
  const names = Object.keys(weights.radii);
  function linear(model, values) {
    const answer = model.intercept.slice();
    for (let j = 0; j < values.length; j++) {
      const value = (values[j] - model.center[j]) / model.scale[j];
      for (let axis = 0; axis < answer.length; axis++) {
        answer[axis] += value * model.coef[j][axis];
      }
    }
    if (!answer.every(Number.isFinite)) throw new RangeError("The calculated wrist forecast exceeds the numerical range.");
    return answer;
  }
  function forecast(path, method = "motion") {
    if (!names.includes(method)) throw new RangeError("Choose a listed radius method.");
    if (!Array.isArray(path) || path.length !== 11) throw new TypeError("Supply eleven ordered X/Y positions measured in millimetres.");
    for (const point of path) {
      if (!Array.isArray(point) || point.length !== 2 || !Number.isFinite(point[0]) || !Number.isFinite(point[1])) {
        throw new TypeError("Each position needs two finite numbers.");
      }
      if (Math.abs(point[0]) > 1e12 || Math.abs(point[1]) > 1e12) {
        throw new RangeError("Use millimetre coordinates between −1 trillion and +1 trillion on each axis.");
      }
    }
    const origin = path[10];
    const offsets = path.slice(0, 10).flatMap(p => [p[0] - origin[0], p[1] - origin[1]]);
    const displacement = linear(weights.point, offsets);
    const endpoint = origin.map((value, axis) => value + displacement[axis]);
    if (!endpoint.every(Number.isFinite)) throw new RangeError("The calculated wrist position exceeds the numerical range.");
    const model = weights.radii[method];
    let errorScale = 1;
    if (method !== "constant") {
      const features = method === "speed" ? [Math.hypot(offsets[18], offsets[19])] : offsets;
      const logScale = linear(model, features)[0];
      errorScale = Math.exp(Math.max(model.range[0], Math.min(model.range[1], logScale)));
    }
    return { displacement, endpoint, radius: errorScale * model.quantile };
  }
  return Object.freeze({methods: Object.freeze(names), forecast});
}
if (typeof module !== "undefined" && module.exports) module.exports = createWristForecast;
