# NeuroTranslate 0.1 wrist and ankle paths

Forecast the next three tenths of a second from earlier wrist or ankle positions. Open the recorded examples to compare a forecast with measurements in millimetres.

[Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/paths/) · [Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Download the model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/limb-paths-2026-11-30/NeuroTranslate-Limb-Paths.zip) · [Download the training and test windows](https://github.com/eliminatenoise/NeuroTranslation/releases/download/limb-paths-2026-11-30/NeuroTranslate-Limb-Path-Data.zip)

## Run the model

Use Python 3.12 or later in an environment with PyTorch, NumPy and safetensors. The file requirements.txt lists the versions used for this release. In the model folder run the following commands.

```sh
python -m pip install -r requirements.txt
python forecast.py example.json --out forecast.json
```

The Windows, macOS and Linux launchers run the same example with a configured Python installation. Supply your own JSON file with the same fields. Give nine ordered positions in two or three dimensions, all in the same units, a 40 ms spacing, and one of left wrist, right wrist, left ankle or right ankle. The file forecast.json contains the three movement increments and the endpoints in those units.

## Run the optional recorded-signal forecast

```sh
python wrist_signals.py signals-example.json --mode body --out body.json
python wrist_signals.py signals-example.json --mode combined --out combined.json
```

The example has invented values. Supply one WAY-format recording per invocation, with eight bins ending at −280, −240, −200, −160, −120, −80, −40 and 0 ms. Each body row has 22 slots. The five muscle RMS readings use slots 2, 16, 17, 6 and 9 in that order (anterior deltoid, brachioradialis, flexor digitorum, common extensor digitorum and first dorsal interosseous). Slot 18 holds the signed source grip force in newtons. Slots 19–21 hold the three wrist displacements in millimetres per 40 ms. Use null for a missing channel. Combined mode uses two numbers from each of 32 scalp electrodes per 40 ms bin. Supply the 32 mean voltages first, then the 32 root-mean-square changes between consecutive samples in the same electrode order. The second number describes how rapidly the signal varied. The ordered names and source units are in [the input layout](input-layout.json). The returned force includes both the signed source reading and positive compression, with opposite signs. Wrist predictions concern a full 100 ms interval. Each electrical or force target summarizes the final 40 ms of that interval.

For the full five-pass output, download and unpack the [Joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip) and the [publisher’s TML-d24-varloop-research base](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Keep the full publisher files together in one folder. Follow the Research archive’s README and published/requirements.txt to install its additional dependencies. The full path was tested on Linux x86-64 with Python 3.13. Add both `--research-folder PATH_TO_JOINT_RESEARCH --base PATH_TO_PUBLISHER_MODEL` to the signal command. These weights require substantially more memory than the compact checkpoint. The release calculation holds the existing backbone fixed and learns a new mapping from its context and current measured signals.

## Reproduce the compact checkpoint

Unpack the training data ZIP beside the model folder. From the model folder run:

```sh
python train.py --data ../NeuroTranslate-Limb-Path-Data --output ../refit --source pooled --threads 4
```

Use a fresh output directory. The portable program checks the fitting and development file hashes before use. It initializes the temporal blocks from the released finger checkpoint and chooses the training epoch using development recordings. The test files stay separate. The released pooled model reached the selected epoch at 13, and stopped after epoch 21. Use the fitted weights with `python forecast.py example.json --weights ../refit/pooled.safetensors --out refit-forecast.json`. The command also accepts way or cmu for the initial single-source fits. The reported CMU specialist used an additional lower-rate development-only training pass.

To score the published model on the two reserved sets, run the evaluation command below. It returns the error for each consecutive 100 ms movement and lists how many people or recording groups contribute.

```sh
python evaluate.py --data ../NeuroTranslate-Limb-Path-Data --out test-scores.json
```

[Results](results.json) · [Sources and reuse](NOTICE.md) · [Five-pass Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip)
