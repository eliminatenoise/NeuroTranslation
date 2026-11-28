# Forecast the image position of a body point

This compact human-motion model forecasts one shoulder, elbow, wrist, hip, knee or ankle 120 milliseconds ahead. Use five earlier pose-tracker frames. The output is in the same image coordinates as the input. The downloadable marker viewer runs locally with Node.js 18 or later.

Extract the ZIP and open the launcher for your system. Select a body point and move the time slider. Choose **Reveal later position** to compare the forecast with the optical recording. The browser computes the compact model locally.

For the command line, run `node forecast.mjs` or supply an input with `node forecast.mjs recording.json`. The supplied example is invented. Each frame provides time `t` in seconds and a list `xy` in MediaPipe Pose landmark order. Enter missing points as `null`. All five frames are chronological and each gap is at most 240 ms. The selected point must be visible at issue. The JSON response reports the predicted image position and the weight hash.

The Python architecture in `camera_model.py`, the geometry routine in `vision.py` and `camera-motion.safetensors` describe the same compact fit. The standalone reader uses the JavaScript counterpart in `runtime/`. The separately downloadable Research Edition has a different model, software environment and memory requirement.

[Open the marker viewer](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/) · [Simple guide](SIMPLE.md) · [Technical guide](TECHNICAL.md) · [Source inventory](source-recordings.json) · [Rights and credits](NOTICE.md)
