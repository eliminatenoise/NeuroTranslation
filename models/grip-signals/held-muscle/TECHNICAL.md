# Held-person muscle forecast evaluation

We evaluated the published step-16, five-pass recurrent update against its output-only control and the compact attention model. One forward call used eight 50 ms observation bins through 1,200 ms. The target is log(1 + RMS of the centered, baseline-standardized muscle signal in the window ending at 1,400 ms). Grasping Box used scalp and muscle features. WAY also used observed movement. Reference entries outside each source’s valid channels were excluded for every method.

| Method | Mean error | Grasping Box | WAY |
|---|---:|---:|---:|
| Linear model, muscle only | 0.2962 | 0.3517 | 0.2406 |
| Last reading and linear model, blended | 0.2983 | 0.3590 | 0.2375 |
| Last muscle reading | 0.3096 | 0.3740 | 0.2453 |
| Linear model, matched sensors | 0.3158 | 0.3868 | 0.2447 |
| Research model, recurrent update | 0.3288 | 0.3723 | 0.2853 |
| Research model, output fit | 0.3305 | 0.3702 | 0.2907 |
| Compact attention model | 0.3335 | 0.3688 | 0.2983 |
| Average for this time after the cue | 0.4659 | 0.5562 | 0.3756 |

For each person, compute a mean absolute error for each measured muscle and average those channel errors. Average people within each laboratory, then average the two laboratory scores. Every comparator uses the same measured cells. The blend combines log-relative amplitudes before taking an absolute difference from the observed log-relative amplitude. The 8,400 eligible trial–channel outcomes came from four Grasping Box participants (420 trials) and three WAY participants (882 trials). Recurrent improved on compact in 2/7 participants, and blend improved on persistence in 7/7. The earlier 126-trial subset and its 1,176-trial complement are available in RESULTS.json. The updated recurrent model minus compact was -0.0047, with a stratified paired participant bootstrap interval of -0.0161 to +0.0030. The blend minus persistence was -0.0114, interval -0.0175 to -0.0053. The 20,000 resamples retain the laboratory membership of each person. The interval describes uncertainty across these seven people within the two laboratories.

Persistence uses the latest amplitude or the fitted clock prediction when that observation is missing. This fallback applied to 0 scored cells. The grid for the blend contained 35 quarter-step, nonnegative vectors summing to one over persistence, linear matched sensors, compact and recurrent. The 36 development trials selected weights of 0.75, 0.25, 0 and 0. Folds that omitted an entire development person selected different weights. All seven test participants were excluded from the grip-specific fit. Their source populations and the 126 earlier frozen-model trials had been assessed before.

## Reproduce the comparison

Use Python with NumPy. From this directory run `python score.py --difference recurrent compact` or `python score.py --difference development_blend persistence_with_clock_fallback`. The default uses all trials. Add `--subset previous-126` or `--subset additional-1176` for the earlier subset or its complement. Run `python plot.py` with Matplotlib installed to draw the paired participant comparisons. The NPZ file contains source trial identifiers (laboratory, participant, block or series, trial index), a measured matrix with missing values, a subset mask and eight matched forecast matrices. Laboratory 0 is Grasping Box and laboratory 1 is WAY. The JSON file records the model download and the data file’s SHA-256. [Model releases and native weights](../recurrent-update/README.md) · [Data and licences](../NOTICE.md)
