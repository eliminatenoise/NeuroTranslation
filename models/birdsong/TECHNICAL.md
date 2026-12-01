# Birdsong forecasts · Technical edition

## Source and timing

The FALCON B1 public DANDI 001046 calibration recordings contain 85 multiunit threshold-crossing channels sampled at 30 kHz and a 25 kHz microphone waveform from one zebra finch. The fixed draft asset IDs, byte counts and checksums are in sources.json. Exclude overlapping mini-validation files. Fit on June 26–27, 2021, tune on June 28 and evaluate June 30, July 1 and July 5. There are 40 fitting, eight tuning and nine later motifs.

At a 10 ms issue grid use eight preceding 40 ms bins. Multiply electrode counts by 25 to give rates per second. For sound, take the final 500 samples of each bin, subtract their average, multiply by a 500-sample Hann taper and compute the one-sided squared Fourier magnitude. Multiply each interior frequency bin by 2 / (500 × sum of squared Hann weights). Sum over bands with edges 250, 500, 1,000, 1,500, 2,200, 3,200, 4,800, 7,000 and 10,000 Hz, then apply the natural logarithm of one plus power.

Acoustic targets span +20 to +40 ms. Event counts span +0 to +40 ms. Intervals are open on the left and closed on the right. Use the original within-motif clocks and the archive mask over the entire acoustic target. Both outputs are scored on the common eligible set. A new file containing only earlier measurements can be forecast without this scoring mask.

## Fitting and controls

A source-fitted ridge model supplies a linear baseline for each input mode. Each compact network adds a residual using two four-head, width-48 temporal attention blocks, 96-wide feed-forward layers, learned temporal positions and an input-mode embedding. Every member has 47,565 parameters. Scratch and grasp-started fits share newly initialized sensor projections and readouts. Only the attention blocks, final normalization and temporal positions are imported for transfer.

Each seed (241, 487 and 769) gives the grasp-started fit and its paired fresh fit the same sequence of random draws while both are running. Each fit has its own stopping point. Sample input modes uniformly and motifs equally within fitting date. FP32 AdamW uses 96 issue times per update, a decaying initial learning rate of 0.0005, weight decay 0.001 and gradient norm clipping at one. Source optimization uses 70% standardized acoustic and 30% standardized event prediction, with smooth L1 loss. Check every 160 updates and retain the smallest validation error including step zero. Stop after four checks without 0.5% substantive improvement.

Configurations use equal-seed ensembles. Choose per input mode and target group on June 28. Offered joint input may select a single-stream route. Keep the onset-clock template, training mean and last available measurement as comparisons. Rotate incoming electrode identities by 29 places, retaining sound and source time, for the channel control. Repeat the clock from genuine known motif onset only.

## Observed performance

Of 522 issued times, 396 were scorable. Standardized acoustic mean absolute errors for scratch/transfer were 1.309/1.302 (neural), 0.955/0.986 (sound) and 1.193/1.257 (both). Neural-only transfer improved on two later dates and regressed on one. Relabelling its electrodes increased acoustic error to 1.386. The time template scored 1.297 and recent sound scored 1.260. The tuning-selected acoustic method with both streams available was scratch sound-only.

The corresponding selected neural event forecast averaged 3.170 events of absolute error per electrode over 40 ms, versus 2.809 for the motif clock and 4.062 for the last count. Event expectations are projected to nonnegative values. Average equally across eligible time within a motif, motifs within a date and the three dates. Overlapping windows and repeated renditions do not supply independent subjects. A separate SciPy periodogram and independent event-timestamp search checked the original measurements.

## Use and reproduce

In the viewer, choose a date, input mode and method. Select the band or electrode of interest. Rotate changes only the 3D projection. Reveal measurement displays the later target. Next advances 10 ms and hides it again. Play earlier sound stops at the issue time. Full recorded audio becomes available after reveal. Volume-normalized WAV excerpts are independent of the original-scale input features. The web worker evaluates the actual compact weights, including locally uploaded histories. In either game edition use F and Show birdsong. In the Interoceptomics movement-model stage use Open here and Stage guide.

The ZIP includes three OS launchers for the Node.js local viewer. In the extracted model folder run `python bird_model.py example.json --inputs both --method selected`. Its answer corresponds to expected-example.json. Use `python bird_model.py example-microphone.json` to compute the eight bands from original integer samples. Use `python training/train.py --start transfer --seed 241 --output my-fit` to reproduce a source-only fit. Supply a new output folder. The tested Linux CPU environment was Python 3.13, PyTorch 2.14.1, NumPy 2.5.3, safetensors 0.8.0 and four training threads. INPUTS.md gives the data format and training/README.md documents the archives and selection. [Original archive](https://dandiarchive.org/dandiset/001046) · [Earlier grasp checkpoint](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/neural-grasp-2026-11-29)
