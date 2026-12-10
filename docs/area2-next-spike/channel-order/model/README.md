# Area 2 next spike forecast

Open **index.html** in a browser. Choose a window and change the channel assignment to see the forecast update. The model runs on your computer. The four examples are derived from fitting data and illustrate one correct first choice, one incorrect first choice, a tie and a silent interval.

## Using another window

Use **Save input JSON** to obtain an example file. **Open input JSON** loads one local window. Leave out `earliest` when the outcome is unknown. **Save forecast JSON** includes the two seed predictions and their probability average. All 50 probabilities follow the original physical unit order, with silence last.

For command-line use with Node.js 18 or newer, run `node predict.cjs input.json named_body ordinary`. Other channel assignments are `scrambled`, `correctly_labelled`, `calibrated_rate` and `calibrated_rate_body`. The alternative model is `shared_body`. Each mode uses the same fixed source recording and the same permutation, so the source identities are known to the evaluation code even when withheld from the predictor. Using another animal's channel numbers requires a new identification and validation study.

## Input format

- `counts` has eight rows of 49 nonnegative integer spike counts. The rows cover the intervals [−400, −350), …, [−50, 0) ms before forecast time. Each column refers to the corresponding source unit ID in the saved forecast.
- `ageBins` contains 49 integer categories for time since each unit's last spike before the cutoff. The boundaries in milliseconds are 2, 5, 10, 25, 50, 100, 200 and 401. A value exactly on a boundary enters the next category. Category 0 covers ages under 2 ms. Category 8 covers 401 ms or more, including an unseen prior spike.
- As an alternative to both fields, supply `spikesMs`, a list of 49 arrays of ordered, strictly negative spike times relative to the issue time in milliseconds. Include older spikes when needed to determine the last-spike age. The inference code derives counts and categories.
- `body` has eight rows of five measurements. Columns are hand X and Y in mm, then handle-force X, Y and Z in newtons. The archive sample is taken 1 ms before the end of each bin. The corresponding boolean array `present` has the same shape. A missing value can be null with its flag set to false. Available values are standardized with the saved fitting means and standard deviations. Missing values enter as zero with their own missingness flags.
- Optional `earliest` lists the zero-based output slots that actually fired first in the next 50 ms. Include all tied units. Silence is `[49]`. Recorded outcomes are shown after inference and do not enter the model.

The named model learns a unit-specific embedding. The shared model uses the same token weights for every unit and ignores the identity labels. Both include the measured body channels and four-head self-attention across units. Each forecast averages the probabilities of seeds 9217 and 9218. The selected checkpoints are at update 1536 for all four fits. The named model uses 4,626 learned parameters per fit and the shared model uses 3,842. These compact models are separate from the five-pass NeuroTranslate 0.1 Research Edition.

The channel-recovery demonstration reuses two assignments from a separate experiment on the same simulated unknown mapping. The first 16 chronological development trials provided average firing rates and, in the second method, associations with hand and force signals. The one-to-one assignments recovered 14 and 32 of 49 identities, respectively. The forecasts use these saved assignments. They do not estimate an identity mapping from an individual example.

## Recording and reuse

Raeed Chowdhury and Lee Miller (2022), *Area2_Bump: macaque somatosensory area 2 spiking activity during reaching with perturbations*, DANDI version 0.220113.0359. The four short extracts contain binned spike histories, last-spike age categories, sampled hand and force readings, masks and earliest-event labels derived from the 7 December 2017 Han recording. Data are available under Creative Commons Attribution 4.0 International. [DANDI dataset](https://doi.org/10.48324/dandi.000127/0.220113.0359) · [Licence](https://creativecommons.org/licenses/by/4.0/) · [Original study](https://doi.org/10.7554/eLife.48198)
