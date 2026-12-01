'use strict';

globalThis.NeuroTranslateForceBlend = function blendForceForecast(result) {
  if (result.method === 'mixed_activity') {
    return 0.95 * result.forecast_N_s + 0.05 * result.trend_N_s;
  }
  return result.forecast_N_s;
};
