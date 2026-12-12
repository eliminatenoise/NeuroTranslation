# Forecast the image position of a body point

This compact human-motion model forecasts one shoulder, elbow, wrist, hip, knee or ankle 120 milliseconds ahead. It uses five frames up to the selected time. Compare its forecast with **Stay at the last point**, which places the ring at the current position. Both forecasts use the same image coordinates as the input. The downloadable marker viewer runs locally with Node.js 18 or later.

[Download the marker viewer](https://github.com/eliminatenoise/NeuroTranslation/releases/download/camera-motion-viewer-20261212-r2/NeuroTranslate-Camera-Motion.zip). Extract the ZIP and open the launcher for your system. Keep its window open. If your browser does not open automatically, copy the local address from that window. You can also run `node launch.mjs` in the extracted folder.

Choose a marker on the figure or from **Body point**. The close-up identifies the marker, recording and forecast method. Move the time slider, then select **Reveal later position** to compare the forecast ring with the cross. **Find largest error** shows where they are farthest apart for that marker, recording, view and method. The viewer reports the distance in pixels on the original 720 × 540 image. The browser runs the model locally.

Drag to turn or tilt the view. The forecast changes with the angle. Pan, zoom and **Fit recording** change only the display. **Reset view** restores the initial angle and magnification. The Simple and Technical guides open from the viewer without an internet connection. Links to source recordings and other projects go online.

For the command line, open a terminal in the extracted folder. Run `node forecast.mjs` or supply an input with `node forecast.mjs recording.json`. The supplied example is invented. Each frame provides time `t` in seconds and a list `xy` in MediaPipe Pose landmark order. Enter missing points as `null`. All five frames are chronological and each gap is at most 240 ms. The selected point must be visible in the fifth frame. The JSON response reports the predicted image position and the weight hash.

The Python architecture in `camera_model.py`, the geometry routine in `vision.py` and `camera-motion.safetensors` describe the same compact fit. The standalone reader uses the JavaScript counterpart in `runtime/`. The separately downloadable Research Edition has a different model, software environment and memory requirement.

[Open the marker viewer](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/) · [Simple guide](SIMPLE.md) · [Technical guide](TECHNICAL.md) · [Source inventory](source-recordings.json) · [Rights and credits](NOTICE.md)
