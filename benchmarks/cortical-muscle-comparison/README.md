# Forecasting muscle signals from brain activity

Simple · [Technical](TECHNICAL.md) · [Scores by recording](scores.json)

On three previously studied recordings from a macaque called L, NeuroTranslate 0.1 made smaller errors when its final adjustment learned from both recorded muscle signals and forecasts from Neural Data Transformer 3 (NDT3). Its normalized error was 14.4% lower than when the same adjustment learned from the recorded muscle signals alone. When we applied the adjustment trained with NDT3 to a second macaque, X, it made larger errors than X’s original model. We tested NDT3 in two roles. First it predicted muscle signals itself. Then its forecasts helped train NeuroTranslate, which predicted the later signals on its own. [NDT3 paper](https://proceedings.neurips.cc/paper_files/paper/2025/hash/a00000e6a2208172700510bcd69d48e9-Abstract-Conference.html)

## Direct forecasts from each model

The two animals reached for and grasped objects while electrodes recorded activity in the brain and upper-limb muscles. Brain electrodes recorded brief electrical events called spikes. Muscle electrodes recorded electrical activity, called electromyography or EMG. The archive smooths and scales each recording to describe how strong that activity was. In this test each forecast uses 320 milliseconds of earlier brain activity and zero earlier muscle readings. NDT3 has 45 million learned values and counts spikes in 20-millisecond groups. Compact NeuroTranslate uses 40-millisecond groups. The full NeuroTranslate 0.1 Research Edition repeats part of its calculation five times on the same input.

We predict a reading for each of 16 muscles. The value we compare against is the average of two 20-millisecond readings, with the second ending one tenth of a second after the forecast. For example, a forecast issued 1 second into the recording targets the average for the 40-millisecond interval ending at 1.1 seconds.

For each animal, we fit adjustments on two earlier days and use a separate day to choose between them. A separate fit for each muscle can scale, shift or replace its forecast with a constant. A joint fit can also use the forecasts for other muscles. Each model has the same options. The simplest rule always predicts the middle reading from the fitting days for that muscle.

To combine errors across muscles, we divide each absolute miss by how much that muscle’s readings varied on the fitting days. The divisor is its standard deviation. A miss of half that standard deviation adds 0.5 to the normalized error, regardless of the muscle’s original scale. We average across muscles and forecast times within a day, then give each day equal weight. This gives the normalized mean absolute error, or nMAE. Lower is better.

| Forecast | Separate fits, L | Separate fits, X | Joint fit, L | Joint fit, X |
| --- | ---: | ---: | ---: | ---: |
| Middle fitting-day reading | 0.5612 | 0.4594 | 0.5612 | 0.4594 |
| Compact NeuroTranslate | 0.7406 | 0.4088 | 0.6300 | 0.3976 |
| M1-tuned NDT3, 45 million learned values | 0.4176 | 0.4326 | 0.5224 | 0.4299 |
| Full five-pass NeuroTranslate 0.1 with fitted output | 0.7485 | Unmeasured | 0.6538 | Unmeasured |

L contributed 641 forecasts over three days. X contributed 898 over four. On L, NDT3 had the lowest average error with either fit. Even the middle-reading rule was better than either fitted NeuroTranslate version on L. On X, compact NeuroTranslate was best on average with either fit. NDT3 still had lower error on December 14 with the joint fit and December 19 with the separate fits. [Daily scores](scores.json)

## NDT3 at fitting time

We kept the full NeuroTranslate model fixed on L and fitted only its final adjustment. For the measured-only fit, each training example paired a forecast with the muscle signal the electrodes recorded. For the NDT3-trained fit, the answer was halfway between the recorded signal and an NDT3 forecast calibrated on earlier data. Both fits used 144 examples from the same two days and chose their adjustment on the same 72 examples from a third day. Both selected an adjustment that used all 16 forecasts together and penalized large fitting coefficients with weight 100. We also shuffled which NDT3 forecasts went with which examples within each day and fitted a third adjustment. The shuffled fit selected a separate adjustment for each muscle with penalty 0.01. At prediction time the full NeuroTranslate model and its adjusted output do the work alone. A blend would instead run both models on each new input and mix their predictions.

The table also shows ordinary mean absolute error in the units stored with the recordings and a measure of how much variation the forecast explains, called R². The R² calculation gives more weight to muscles whose signals vary more within that day. Each day counts equally. Higher R² is better, and a negative value means the forecast did worse on that measure than using the day’s average muscle readings.

| L forecast, 641 times using exactly 320 ms of spikes | Normalized error | Error in stored units | R² |
| --- | ---: | ---: | ---: |
| Fit using recorded muscle signals | 0.65120 | 0.24426 | −0.05074 |
| Fit with NDT3 as a teacher | 0.55741 | 0.20736 | +0.08111 |
| Fit with shuffled NDT3 examples | 0.59145 | 0.22100 | −0.09342 |
| Earlier full-model fit using different forecast times | 0.60277 | 0.20159 | −0.18986 |
| Calibrated NDT3 alone | 0.41758 | 0.14388 | +0.27713 |

Using NDT3 as a teacher improved normalized error and R² on average over both the measured-only fit and the shuffled one. Its normalized error was lower than the measured-only fit on all three later days, though it was higher on the earlier day used to choose the fit, 0.45744 versus 0.43927. Compared with the earlier full-model fit, it lowered normalized error by 7.5% and raised ordinary error by 2.9%. The difference arises because normalizing gives muscles with less variation on the fitting days more weight than averaging errors in the stored units. Calibrated NDT3 alone outperformed the model it taught on all three later days.

### Applying L’s fitted output to X

The full model already had a way to read X’s brain recordings and produce forecasts for the same 16 muscles. We kept that model and its existing X settings and applied L’s final adjustment to the forecasts. The main test covers 898 forecasts with complete muscle readings, out of 936 issued across 40 trials on four days. The model’s original recording context can include information from earlier trials. We also examined the first forecast on each day, when the model’s input exactly matched the shorter 320-millisecond history. With one forecast per day, there is too little information to compute R² for that short-history subset.

| X forecast | Short-history error, 4 issues | Recording-context error, 898 issues | Recording-context R² |
| --- | ---: | ---: | ---: |
| X’s original full forecast | 0.20916 | 0.44393 | +0.31556 |
| L’s fit using recorded muscle signals | 0.76613 | 1.58193 | −4.11663 |
| L’s fit with NDT3 as a teacher | 0.54910 | 1.13283 | −1.65461 |
| L’s fit with shuffled NDT3 examples | 0.37025 | 0.56157 | +0.06353 |

Both error columns use the same normalized units. With the original recording context, the NDT3-trained L adjustment reduced error by 28.4% compared with carrying over L’s measured-only adjustment. On all four days, X’s original forecast and the adjustment trained on shuffled L examples each did better than the NDT3-trained adjustment. The four short-history issues are a small subset. Full-day five-pass results on X using exactly 320 milliseconds of spikes remain unmeasured here.

### Fitting on X’s earlier recordings

We repeated the teaching method with X’s compact model using exactly 320 milliseconds of spikes. The adjustment learned from 144 X examples and was selected on 72 others from an earlier day. Compared with the measured-only adjustment, the NDT3-trained adjustment reduced normalized error from 0.54984 to 0.44804, an 18.5% drop. R² improved on three out of four days, from an average of 0.24678 to 0.28373. X’s original compact model still had lower error and higher R², at 0.44284 and 0.31197. This trial compares new fits against the original compact forecast. The direct comparison above fits separate or joint adjustments under a different set of options.

In a separate experiment, we fitted a small correction to X’s original full model. NDT3 used only the preceding 320 milliseconds of brain activity. The full NeuroTranslate model could also use information from earlier trials in the recording. We took one example from each of 72 trials recorded on December 10. In time order, we fitted the correction on the first 36 examples and checked it on the next 18 and then the final 18. Data from that day had already helped select the saved version of NeuroTranslate used here. On the later recordings, the NDT3-trained correction scored 0.53064 normalized error and 0.25392 R². This was 19.5% more normalized error than the original forecast. The measured-only correction scored 0.53704 and 0.22760. Cutting the measured-only correction in half scored 0.47552 and 0.30634. The teacher correction failed both earlier checks, so the model kept its original forecast at all 936 times. On the 898 forecasts with complete muscle readings, normalized error was 0.44393 and R² was 0.31556. [Scores for all controls and dates](scores.json)

## Evaluation coverage and sources

These were public recordings already used in development. The three later L dates also appear in the saved NDT3 model’s list of tuning sessions. X’s seven dates are absent from that list. The full set of recordings seen during NDT3 pretraining and the exact trials it saw remain unknown. We ran the published NDT3 weights on a CPU. Agreement with results from the original GPU implementation remains to be checked. The official FALCON M1 benchmark estimates current muscle activity and uses a separate test split. Independent transfer would require new recordings and input histories matched across models. [FALCON benchmark](https://github.com/snel-repo/falcon-challenge)

The stored muscle signal was smoothed using information from before and after each point and scaled within each session. Its millivolt label describes the archive’s scale. Measuring force would need a separate instrument. Adam G. Rouse and Marc H. Schieber collected the recordings, which DANDI lists under CC BY 4.0. Joel Ye and colleagues developed NDT3. Their model release lists CC BY-NC 4.0. This guide provides aggregate results. Obtain the underlying recordings and weights from the publishers under their respective terms. [M1-A recordings for L](https://dandiarchive.org/dandiset/000941) · [M1-B recordings for X](https://dandiarchive.org/dandiset/001209) · [NDT3 code](https://github.com/joel99/ndt3) · [NDT3 model release](https://huggingface.co/joel99/ndt3)
