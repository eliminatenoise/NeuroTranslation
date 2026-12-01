# Predict three-dimensional movement

This NeuroTranslate 0.1 checkpoint forecasts the positions of both shoulders, elbows, wrists, hips, knees and ankles 120 milliseconds ahead. It accepts five earlier poses in millimetres. If a recording has eight simultaneous right-leg muscle readings, you can also supply them. A separate reader accepts synchronized positions from two calibrated cameras. [Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/spatial/) · [Download the model and viewer](https://github.com/eliminatenoise/NeuroTranslation/releases/download/neurotranslation-movement-views-20261201/NeuroTranslate-Spatial-Motion.zip)

Extract the ZIP and open the launcher for your system. Node.js 18 or later is required. Choose an optical recording, a point and a time, then reveal the later measurement. **Open my own recording** accepts local JSON files. For a terminal example run `node run-example.mjs` from the extracted folder or `node run-example.mjs recording.json` with your file.

For one camera in NeuroSurge Full or Lite, press **F**, enter **forecast in 3D**, and select **Start camera** when ready. The trained model is optional. Keeping the last estimated position had lower average error in the two-person single-camera test. The 3D viewer and game controls also support recorded inputs. [Launch NeuroSurge](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/)

## Run or change the Python model

Install NumPy, PyTorch and safetensors in a Python environment. Run `python predict.py example-mm.json` in this model folder. For training on your own labelled recordings, run `python train.py --train fit.jsonl --validation validation.jsonl --output my-model`. Each non-empty line is a JSON object with a distinct participant or source group in `group`, a site in `point_index` (0–11), `unit` set to `mm`, five earlier `frames` in the example format, and the measured position 120 ms later in `target_xyz_mm`. Keep all rows for each participant in one split. Use a new output folder. Test the result with `python predict.py example-mm.json --model my-model`.

The separate research scripts prepare the original named sources and reproduce the original fit from its public starting weights. The small adaptation command above uses your own labelled examples and validation groups. [Reproduce the original training run](research/README.md) · [Checkpoint settings](model.json) · [Aggregate results](results.json) · [Source terms](NOTICE.md)

[Simple guide](SIMPLE.md) · [Technical guide](TECHNICAL.md)
