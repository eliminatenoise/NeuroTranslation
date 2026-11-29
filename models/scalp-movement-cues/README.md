# NeuroTranslate 0.1 scalp movement cues

Estimate which of two movement instructions appeared from scalp EEG recorded up to one, two or three seconds later. The task log supplies the answer.

[Open the recordings](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/cues/) · [Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Model and training code](https://github.com/eliminatenoise/NeuroTranslation/releases/download/scalp-movement-cues-2026-11-30/NeuroTranslate-Motor-Cues.zip) · [Standalone viewer](https://github.com/eliminatenoise/NeuroTranslation/releases/download/scalp-movement-cues-2026-11-30/NeuroTranslate-Motor-Cues-Viewer.zip) · [All fitted comparisons](https://github.com/eliminatenoise/NeuroTranslation/releases/download/scalp-movement-cues-2026-11-30/NeuroTranslate-Motor-Cue-Fits.zip)

## Run the checkpoint

Extract the entire model ZIP. Use a Python environment with NumPy, SciPy, PyTorch and safetensors. requirements.txt gives the versions used for this evaluation. From the extracted model folder run:

```sh
python -m pip install -r requirements.txt
python classify.py example.npz --lead 2 --out cue-forecast.json
```

The Windows, macOS and Linux launchers run this same example. The output gives the two possible instructions and the probability of the second. PhysioNet rows carry the original run number. Graz rows carry the zero-based block index from the original MATLAB cell array and the T or E session. Graz cue times are seconds since the start of that block. Use the recording, block and time together to identify the trial. MODEL.json supplies the example’s recording and the expected first-use probabilities at one, two and three seconds.

Use an original PhysioNet task filename to supply its known cue pair and movement/imagery condition. S001R03.edf requests left or right fist movement. This command scores every non-rest cue with a complete history:

```sh
python classify.py S001R03.edf --out first-run.json
python classify.py S001R07.edf --support S001R03.edf --labels 8 --out later-run.json
```

Calibration requires a distinct earlier run of the same person and task. Select 4, 8 or all eligible earlier labels. A Graz file such as A01E.mat restricts the evaluation to known left/right hand trials. Use A01T.mat as earlier support for that person. Obtain these files from their sources. The fitted input covers the 22 electrodes listed in MODEL.json, in that order.

## Reproduce the fit

The original PhysioNet task data require about 3.4 GB, plus space for processed features and fitted models. Supply an existing raw source directory or add --fetch to download the checksum-verified files. A one-person run with --person 1 checks the data reader. The full fit needs every assigned fitting and development participant.

```sh
python prepare_data.py --work study --fetch
python train.py --work study --method all --threads 4
python classify.py example.npz --model-folder study/checkpoint --out refit.json
```

The complete run trains the linear comparisons and five attention candidates. It chooses a mixture and calibration rule on the development people and saves the exact selected checkpoint when those choices reproduce the published recipe. Intermediate fitted parameters stay in study/fit. The additional fits download includes all baseline and attention checkpoints, the earlier-label calibration, and the three-seed initialization controls.

[Results](results.json) · [Sources and reuse](NOTICE.md)
