# Wrist and ankle paths · Technical

## Playback and targets

Select a recording, joint, forecast and lead. Nine positions at 40 ms spacing give eight displacement vectors. The checkpoint estimates three successive 100 ms displacement vectors. Accumulate them from the last input position for the forecast endpoints. Show later measurements compares interval displacement and endpoint errors as Euclidean distances in mm. Example coordinates are rounded to 0.001 mm. Three WAY recordings and four CMU recordings were selected for coverage before inspecting their forecast errors.

## Architecture and selection

The FP32 compact model has 39,075 trainable parameters. It takes the eight-by-eight matrix of pairwise inner products of the past movements, divided by their mean squared length. Two 48-wide four-head attention blocks run twice with shared weights. Wrist and ankle each have a fitted linear filter. The network adds input-dependent coefficients to that filter for each interval. Outputs follow changes of orthonormal axes and uniform length units. Camera perspective can alter the input geometry.

Selection weighted WAY and CMU development results equally. The combined model averaged 2.98, 5.20 and 6.10 mm for successive increments in 27 grasp recordings from three held-out people. For the third interval the hold, pooled linear and grasp-only models scored 7.64, 6.54 and 5.93 mm. On CMU, 10,292 forecast opportunities were scheduled across 37 clips from ten held groups. Identifiable sites supported 9,424 scheduled opportunities in 32 clips from nine groups, of which 9,328 issued. Third-interval means were 41.37 mm pooled, 45.52 mm hold and 39.08 mm CMU-only. The paired group interval for pooled minus hold spanned zero.

## Camera feedback and evaluation

Press F and choose Compare limb paths for playback. In C select a camera or local video, choose a limb and enable Show the tracked path and forecast. At most once per second, use the most recent 320 ms of observed tracking. For each endpoint, scale the predicted shift by its fitted alignment with up to 24 completed camera shifts. Limit the scale to [0,1] and multiply by n/(n+4), where n counts completed comparisons. Missing sites and gaps over 150 ms clear the history.

At 300 ms, mean optical endpoint errors for hold, direct model and feedback were 19.023, 26.309 and 18.758 px in MoVi (86 people, 42,378 optically scorable issues). The paired feedback-minus-hold difference was −0.265 px, with a 95% resampling interval from −0.336 to −0.195. Wrists improved by 0.885 px and ankles worsened by 0.356 px. MoVi informed the rule. On the prespecified second system, SUMediPose, the means were 32.059, 33.153 and 31.938 px (19 people, 2,986 scorable issues). The difference was −0.121 px [−0.184, −0.067]. Only 319 of these optically scored forecasts gave the model a positive share. Optical references were excluded from camera inputs.

## Recorded physiology

A separate regularized output estimates wrist displacement, signed grip force and five muscle RMS amplitudes from WAY-format measurements. The body-only wrist means were 2.742, 5.177 and 6.566 mm. Adding twelve components from a frozen five-pass, 2,304-wide Research state gave 2.751, 5.210 and 6.602 mm. Scalp-plus-body measurements also failed to improve third-interval wrist accuracy. This branch refitted the output weights. It uses the existing full backbone. The live path overlay uses motion history alone.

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

[WAY grasp-and-lift recordings](https://doi.org/10.6084/m9.figshare.988376) · [WAY study and methods](https://doi.org/10.1038/sdata.2014.47) · [CMU motion capture and terms](https://mocap.cs.cmu.edu/faqs.php) · [MoVi recordings](https://doi.org/10.5683/SP2/JRHDRN) · [SUMediPose recordings](https://doi.org/10.7910/DVN/GRRROM)
