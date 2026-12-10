import {readFile} from "node:fs/promises";
import "./runtime-data.js";
import "./forecast.js";

const [file, run = "A"] = process.argv.slice(2);
if (!file || process.argv.length > 4) {
  console.error("Use node run.mjs example.json blend. Replace blend with A or B for one training run.");
  process.exitCode = 2;
} else {
  try {
    const input = JSON.parse(await readFile(file, "utf8"));
    const model = HeelForecast.load(globalThis.heelForecastStudy);
    const result = HeelForecast.predict(model, input.history, input.speed, input.clearance, run);
    const positions = values => ({left: values.slice(0, 3), right: values.slice(3, 6)});
    console.log(JSON.stringify({ forecast_horizon_ms: 100, units: "mm", input: input.clearance == null ? "heel" : "clearance",
      run, linear: positions(result.baseline), compact: positions(result.compact) }, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
