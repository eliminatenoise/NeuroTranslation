# NeuroTranslate 0.1 finger and forearm forecasts

[Forecast when part of the hand is out of view](partial/README.md)

This checkpoint predicts fifteen finger bends and a summary of the forearm electrical signal 300 milliseconds ahead. It takes eight consecutive observations spaced 50 milliseconds apart.

[See the finger recordings](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/) · [Open the original data](https://doi.org/10.5281/zenodo.19453843)

[Simple guide](SIMPLE.md) · [Technical guide and full-size run](TECHNICAL.md) · [Download fitting and test data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) · [All measured results](results.json)

## Compare the full Research Edition at different depths

[Open the 3D hand comparison](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/recurrence.html) · [Fit or run the Research Edition heads](recurrence/README.md). The original five-pass runner and the optional refitted checkpoints are included in this folder.

## Forecast a stream of finger angles

Run the example from the model folder. Each row contains 15 angles sampled every 50 ms for one hand. A `null` row means the hand was unavailable. The example contains a short artificial gap.

```sh
python blend_forecast.py forecast stream-example.json
```

[Simple guide](SIMPLE.md) · [Fit and score the blend](TECHNICAL.md)

## Run the supplied example

Use Python 3.11 or later in an environment with NumPy, PyTorch and safetensors installed. Run these commands from the directory containing this file.

```sh
python -m pip install -r requirements.txt
python forecast.py
python forecast.py example.json --mode band --method ridge
python forecast.py example.json --mode camera --method fixed-camera
```

The output lists the three thumb angles, followed by three angles each for the index, middle, ring and little fingers, in degrees. The final value is a forecast of the median signal across forearm contacts. An amplitude of one equals the reference level at the beginning of the source recording. A webcam supplies the camera input. A measured electrical target requires electrodes.

## Supply a recording

For camera input, provide eight arrays of fifteen angles in degrees as a JSON file, earliest first. Run `python forecast.py my-file.json --mode camera`. A NumPy array saved as a `.npy` file is also accepted. The online camera correction uses feedback across successive forecasts and runs in the browser player. The command-line option `fixed-camera` applies its starting coefficients to one history.

For mixed sensors, supply an array with eight rows and 46 columns. Columns are numbered from zero.

| Columns | Values at the end of each 50 ms interval |
|---|---|
| 0–14 | Fifteen video-estimated finger bends in degrees |
| 15–19 | Log of one plus the minimum, first quartile, median, third quartile and maximum across valid relative electrode amplitudes |
| 20–22 | Mean and standard deviation of the log amplitudes, then fraction of valid contacts |
| 23–30 | Log of one plus the relative root-mean-square amplitude of the eight individual contacts |
| 31–36 | Signed mean of the six standardized wrist signals, gyroscope first |
| 37–42 | Log of one plus root-mean-square amplitude of the same six standardized wrist signals |
| 43–45 | Availability of camera, forearm band and wrist signals. One means present and zero means missing |

The electrical reference is the standard deviation per channel over the first eight seconds, after subtracting its early mean. The original camera and band clocks can differ by about 300 ms. The technical guide describes the participant split, baseline methods and measured errors. [Technical guide](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/technical.html)

After fitting a variant, pass its directory to both programs. For example, run `python forecast.py --fit-dir reproduced-fit` and `python score.py --fit-dir reproduced-fit --data ../NeuroTranslate-Finger-Data --output refit-scores.json`. The selected architecture and its weights are read together. The original release remains available in the same folder.
