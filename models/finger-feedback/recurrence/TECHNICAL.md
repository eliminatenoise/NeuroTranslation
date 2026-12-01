# Research Edition recurrence comparison

[Inspect a sampled forecast](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/recurrence.html) · [Simple guide](SIMPLE.md)

The full, 26.4-billion-parameter Research Edition repeats decoder layers 6 through 17 (zero-based). Internal weights remain fixed in this comparison. Each depth has three fitted 25-by-16 output matrices, one per sensor setting. The 25 inputs are a constant, eight compact-model features and sixteen projected full-model features. Outputs are corrections for fifteen angles and one forearm measurement. Twelve fitting participants contributed 96 histories and three development participants contributed 18 histories. Every history was evaluated in three sensor settings. The fit tested ridge penalties of 0.03, 0.3 and 3. Scores average angle error divided by 25° and forearm error divided by 0.5, with equal weight per input, outcome and development participant. The best score at eight passes was 0.609, compared with 0.619 at five and 0.621 at twelve. The stored readouts cover one, three, five, eight and twelve passes.

## Evaluation

The source camera estimates were interpolated on the deposited 500 Hz clock. The authors report about 300 ms of offset between video and electrodes, equal to this forecast horizon. Cross-sensor errors describe prediction on those file clocks. The biological timing of the two signals remains unresolved. The forearm target is log(1 + median relative RMS amplitude) across available contacts over 50 ms. Each contact is centered and scaled using its own first eight seconds.

In the 60 examples below, all three input settings were available. The same five previously examined test participants contributed twelve times each. Finger error is the mean absolute difference across fifteen joint angles in degrees. Forearm error measures a difference in log-transformed, relative electrical amplitude. The table averages within each person and then across people. Each head forecasts 300 ms ahead. The five-pass head is the previously released fit and the eight-pass head was refitted, so their difference also depends on the fitted output coefficients.

| Input | Five passes, angle error | Eight passes, angle error | Five passes, forearm error | Eight passes, forearm error |
| --- | ---: | ---: | ---: | ---: |
| Finger angles from video | 14.64° | 13.84° | 0.300 | 0.297 |
| Forearm electrodes | 25.94° | 24.90° | 0.200 | 0.221 |
| All recorded sensors | 14.32° | 14.42° | 0.202 | 0.198 |

The angle improvement with video or electrodes alone did not extend to the all-sensor angle metric. The standard five-pass runner remains available in the parent folder. [EMG-FK source](https://doi.org/10.5281/zenodo.19453843)

## Reference methods and paired uncertainty

The compact attention model and simple rule used the identical 60 forecast times. The simple rule carries forward the latest observation of each available target and uses the median of the fitting participants’ individual medians for an unavailable target. On camera input, both references had lower angle error than either full configuration.

| Input | Compact angle error | Simple angle error | Compact forearm error | Simple forearm error |
| --- | ---: | ---: | ---: | ---: |
| Finger angles from video | 12.53° | 12.88° | 0.262 | 0.276 |
| Forearm electrodes | 21.39° | 20.52° | 0.181 | 0.157 |
| All recorded sensors | 12.45° | 12.88° | 0.173 | 0.157 |

Differences below subtract the released five-pass error from the refitted eight-pass error. Negative values favor eight passes. The intervals use all 3,125 paired resamples of five participant means, with replacement. The summaries describe this previously examined test group.

| Input | Angle difference in degrees, 95% interval | People with lower angle error at eight | Forearm difference, 95% interval |
| --- | ---: | ---: | ---: |
| Finger angles from video | −0.806 [−1.584, −0.070] | 4 of 5 | −0.003 [−0.024, +0.025] |
| Forearm electrodes | −1.043 [−2.258, −0.104] | 4 of 5 | +0.021 [+0.004, +0.040] |
| All recorded sensors | +0.102 [−0.294, +0.694] | 3 of 5 | −0.004 [−0.017, +0.008] |

## Reproduce the output heads

The supplied projected states preserve the selected histories, mode ordering, original training targets and availability masks. Refitting them reproduced all 6,000 FP32 coefficient values and all fifteen development scores. NumPy is sufficient for this step. Full inference or encoding new depths also requires the native model. Download the [prepared recordings](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip), the [joint research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [recurrent grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip) and the [publisher's native model checkpoint](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Extract the first three. Follow the joint package's instructions for the supported full-model Python environment. The tested route uses Linux x86-64 and Python 3.13 with the pinned PyTorch, Transformers and safetensors versions. The loader requires 64 GiB available at startup. Peak resident memory was 49.9 GiB for the example and 60-history batch.

Run the commands from the `finger-feedback` folder containing `research.json`. The examples assume the other downloads are in sibling folders. Adjust their paths if needed.

```sh
python recurrence/refit.py --output my-heads
python recurrence/forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --mode camera
python recurrence/forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --checkpoint my-heads --passes 8 --mode each
```

To train a readout for another positive pass count, first compute states for that count with the full model. The next commands use two and six passes as an example.

```sh
python recurrence/encode.py --data ../NeuroTranslate-Finger-Data --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --passes 2 6 --output new-states.npz
python recurrence/refit.py --features new-states.npz --output new-heads
```

Use `--checkpoint new-heads` in the forecast command to run its selected depth. For several histories, pass a JSON or NumPy array of histories as the positional input and add `--batch`. Each history contains eight rows spaced 50 ms apart. Fifteen bend values per row support camera input. The 46-column prepared format also carries electrode and wrist signals and their availability flags.

## Numeric precision

The publisher trained and distributed this variable-loop checkpoint in mixed precision. Expert weights in the first twenty decoder layers use NVFP4 and those in the last four use MXFP8. Other source tensors include BF16 weights and higher-precision scaling information. The verified CPU loader expands the expert values for BF16 computation. The output projections and fitted heads use FP32, and fitting solves the ridge equations in float64. A wider calculation retains the values represented in the source checkpoint. [Publisher model card](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

[Source and reuse](NOTICE.md)

[Checkpoint file and numeric formats](precision.json)
