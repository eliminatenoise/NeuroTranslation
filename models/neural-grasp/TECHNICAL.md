# Grasp forecasts · Technical edition

## Sensor histories and outcomes

Each issue uses eight 40 ms bins ending at the issue time, on a 100 ms within-trial grid. Human WAY-EEG-GAL input comprises 32 signed scalp means and 32 root-mean-square first differences per bin, five surface EMG amplitudes, object grip force and wrist displacement. Human targets are muscle root-mean-square amplitude and mean grip force over the final 40 ms of a 100 ms lead, and net wrist XYZ displacement over 100 ms. Source sensor 4 coordinates are converted from centimetres to millimetres. The runner accepts the archive’s signed GF channel and returns compression-positive newtons.

FALCON M1-A/B input comprises counts per 40 ms converted to rates on 64 local multiunit electrodes and 16 processed upper-limb EMG envelopes. Predict mean envelope in the last 40 ms of a 100 ms lead and event counts in the next 40 ms. Prior and later recording bins belong to the same trial. Missing channels remain masked. The macaque EMG preprocessing includes acausal filtering and session normalization. Scalp activity can include non-neural artefacts. Neither archive measures a complete brain–spine–body pathway.

## Fit and selection

Fit the first two full calibration days per macaque, tune the third, and evaluate the fourth plus later public calibration days. Exclude overlapping mini-validation recordings. M1-A uses DANDI 000941 version 0.241029.1405 and M1-B uses the exact draft blobs listed in sources.json. Human fit participants are 1, 2, 4, 6 and 7. Participant 12 supplies tuning data. People 3, 8 and 10 supply 27 evaluation recordings. The study never reads people 5, 9 or 11. These are project benchmarks on public data with some cohorts used previously.

Fit source-specific means, standard deviations and linear anchors on training data. A 76,098-parameter FP32 network adds a learned correction with two four-head, width-48 attention blocks. Sample brain-only, body-only and combined input availability. Retain compact update 6,400 of 7,200. The Research Edition consumes 195 features per earlier trial. Refresh context after 1, 4, 12 and then each 12 preceding trials, using up to eight prior trials within the recording. A block shares one context across its later forecasts.

Compare a small earlier-trial readout, frozen native features and an adapted native backbone. The 1/3/5/7-pass pilot retained the identity correction at all depths, with equal validation loss. One pass was fastest. With this depth, fit 24 source-balanced updates and retain update 6. Of 200 selected tensors, 52 initialized optimizer moments. Direct weight comparison found 128,967 altered values in 48 original backbone tensors. Master updates and AdamW moments use FP32 for released BF16 trainable weights. The other base weights stay fixed.

Select each input-mode and target-group method on held-out tuning recordings before opening evaluation targets. Combined mode can choose a single-input method. Report all controls, including the trial clock, last value, current wrist velocity and fixed channel-label shifts. A calibration using earlier neural activity reads no earlier outcome labels.

## Held-out measurements

53,251 forecasts were issued and 51,440 had an eligible target. Human wrist endpoint error was 2.919 mm for the selected method, 3.887 mm for constant recent velocity and 9.304 mm for zero displacement. Human compression force MAE was 0.2411 N for selected linear body history versus 0.2284 N for force persistence. Selected muscle MAE versus persistence, in fitting-data standard deviations, was 0.308/0.413 for M1-A, 0.223/0.320 for M1-B and 0.280/0.326 for WAY.

The selected next-electrode forecast had 0.875 and 0.308 events of mean absolute error per 40 ms on M1-A and M1-B. Repeating the latest count gave 0.875 and 0.306. Corrected and unchanged recurrent features often scored similarly. Average channel errors within recordings, recordings within each person, then people within a source. Wrist error is mean Euclidean endpoint distance on complete XYZ. Count forecasts are nonnegative. Poisson deviance floors expected counts at 0.0001. The results file includes 10,000 paired resamples of people or recording days. The three human clusters and two known macaques limit population claims.

## Run a forecast

The offline viewer ZIP includes a Node.js launcher for each desktop OS and five trials. Open it from the extracted folder. Switch input mode, method and endpoint. The tiles show the latest scalp voltage or cortical event rate relative to the same channel’s earlier bins. Select a tile for its trace. For the wrist, Rotate 3D view changes only the projection and Axis length changes the scale. Reveal measurement shows the later reading and error. Next advances 100 ms and hides the new target. The game command in Full and Lite is show grasp signals. Close with Return to game. The Interoceptomics movement-model stage embeds the same viewer and Stage guide returns to that stage.

The model directory includes compact weights, linear coefficients, fitted scales, source/feature order and example.json. Use Python 3.13 with NumPy 2.5.3, PyTorch 2.14.1 and safetensors 0.8.0. Run `python grasp_forecast.py example.json --mode combined --method compact`. Suitably shaped inputs can use null for absent channels. The full input specification is in INPUTS.md.

For frozen or adapted forecasts with an earlier trial, extract the Research Edition, obtain the four pinned files listed in published/checkpoint.json from Thinking Machines Lab revision 657b53ba5da7baefe9ff15dca5cd25f5bd3dbaa2, and supply their directory with `--base FOLDER`. Use the pinned Linux CPU stack in published/README.md and published/requirements.txt. Run `python grasp_forecast.py example.json --mode neural --method adapted --base FOLDER`. The Linux launcher defaults to the adapted method. The full loader checks at least 64 GiB available and has been verified on Linux x86-64. Other native platforms remain unverified. [Upstream Research Edition](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)
