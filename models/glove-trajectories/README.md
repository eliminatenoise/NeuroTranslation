# Hand instructions and finger movement

[Open the hand study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/glove/) · [Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Sources](NOTICE.md)

This NeuroTranslate 0.1 model predicts how far twelve finger joints will bend 100, 300 or 600 milliseconds after a forecast. The compact sensor model and the research-derived word forecast can run locally. The word option accepts the forty descriptions the study tested. Each description refers to a demonstration video.

## Run a forecast

Use a Python 3.13 environment. This study used the pinned NumPy, SciPy, PyTorch and safetensors versions in requirements.txt. Run `python -m pip install -r requirements.txt` in that environment. Open the launcher for your operating system or run `python forecast.py`. The example uses invented sensor values. Each output is a change in degrees, in the joint order printed alongside it.

Use `python forecast.py --list` to see the cue names, timing choices and joint order. To test the words alone, run `python forecast.py --mode words --cue "Extend index and middle fingers" --phase 1`. To compare your own prepared observation with a later measurement, run `python forecast.py --input earlier.npz --output prediction.npz`. Keep that later measurement separate until you have saved the forecast.

## Inputs

A numerical input file contains `key`, `pose`, `step` and `emg`. There is one row per forecast. The nine integers in a key identify participant, exercise, trial, repetition, cue (0–39), phase (0–6), onset sample, offset sample and issue sample. Only cue identity and phase go into the individual sensor forecast. Rest reference and phase timing require a known cue. In a live pre-offset record, put −1 in the offset field.

Each row has eight 50 ms bins, oldest first. The twelve `pose` angles are differences from the pre-cue resting baseline. The twelve `step` angles are changes from the preceding bin. The four fingers are index, middle, ring, little and each has base, middle and tip joints. The first step requires a ninth preceding glove bin. `emg` holds sixteen channel slots. For each channel, compute the logarithm of (bin RMS plus the floor) divided by (pre-cue median RMS plus that floor), as implemented in training/source/recordings.py. Pad absent channels with NaN. C, P and E in the mode name select the instruction identity, preceding joint positions and forearm signal respectively. All source modes still use cue timing.

## Reproduce the compact fit

Run `python train.py prepare --fetch` to obtain and verify the recorded-data files listed in training/source/ACQUIRED.json. The source download and prepared data need several gigabytes. An optional `--cache DIRECTORY` uses another drive. An existing cache with the checked source files can be prepared without `--fetch`. Then run `python train.py fit --scope all`, or choose `--scope unseen` for the separate 28-movement fit. Use the same cache for both commands. The training files keep the participant roles and development stopping rule. The supplied frozen weights reproduce the issued numerical forecast without a refit. The external cohort contributed no settings. See results.json for held errors, the physical baselines and the separate test of unseen instructions.

## Open a new fit

After fitting, run `python forecast.py --refit training/model --input invented-example.npz`. The command opens the new attention weights and development selection. Add `--scope unseen` to use the model fitted on 28 identities. A regular forecast without `--refit` uses the separately shipped checkpoint.

## Optional full Research Edition

The separate five-pass experiment used the publisher backbone with the earlier NeuroTranslate movement adaptations. It compared an output-only fit with an update inside the model. Of 29,053,440 eligible parameter values, 24,517,206 differed from their starting values at the chosen step, 52. The optimizer kept FP32 master weights and moments. The backbone ran in its released storage and execution precisions.

The comparison used eight preselected forecasts per held participant. The initial native batch gave a different answer for an identical history when other examples changed. We kept the weights and evaluation rows frozen and reran each complete history independently, including its sensor projection. The table below reports the corrected values. Both acquisitions had already been examined.

| Four middle joints at 300 ms | DB1, 40 histories | DB5, 80 histories |
| --- | ---: | ---: |
| Fixed large model, fitted output | 3.037° | 2.488° |
| Internally updated large model | 2.891° | 2.375° |
| Compact model before blending | 2.679° | 2.014° |

Download the [joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [earlier grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), the [publisher backbone](https://huggingface.co/thinkingmachines/TML-d24-varloop-research/tree/657b53ba5da7baefe9ff15dca5cd25f5bd3dbaa2) and the [new hand update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/glove-trajectories-2026-11-30/NeuroTranslate-Glove-Research.zip). Extract each archive into its own directory. Use the full model environment specified by the joint package. From the compact hand model directory, run the following command with your own extracted paths.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --update ../NeuroTranslate-Glove-Research
```

The default input is the invented example. Use `--input` for a prepared observation file. Use `--variant fixed` for the output-only comparison. A full-model run needs substantially more memory than the compact model.
