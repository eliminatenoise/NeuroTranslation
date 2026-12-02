# Forecasting muscle signals from brain activity

Technical · [Simple](README.md) · [Scores by recording](scores.json)

The 45-million-parameter Neural Data Transformer 3 (NDT3) decoded muscle activity from cortical spikes. On three previously used recordings from macaque L, NeuroTranslate 0.1’s output fit with NDT3 forecasts and measured muscle signals had 14.4% lower normalized error than the matched fit using measured signals alone. On macaque X, the same fitted output scored worse than X’s existing five-pass forecast. In the direct comparison, NDT3 predicted muscle activity. In the teaching experiment, it supplied forecasts during fitting, and NeuroTranslate alone predicted muscle activity during evaluation. [NDT3 paper](https://proceedings.neurips.cc/paper_files/paper/2025/hash/a00000e6a2208172700510bcd69d48e9-Abstract-Conference.html)

## Direct forecasts from each model

The task forecasts 16 upper-limb electromyography (EMG) envelopes at a 100 ms horizon. Each target is the mean of two 20 ms bins ending 100 ms after the forecast. The direct comparison uses exactly 320 ms of past cortical spikes at each issue and zero past EMG. NDT3 receives 20 ms spike counts and compact NeuroTranslate receives 40 ms counts. The five-pass NeuroTranslate 0.1 Research Edition repeats part of the calculation five times on the same input. Its trained backbone stays fixed while an output is fitted.

Each animal supplies two fitting days and a separate tuning day. Per-muscle calibration can scale or shift a forecast or select a constant. Joint calibration can use the other outputs. Each model has the same calibration options. The constant reference is the fitting median for each muscle. Normalized mean absolute error (nMAE) scales each absolute error by that muscle’s fitting standard deviation. Within each day, average across forecast times and muscles, then weight days equally. Stored-unit MAE retains the archive’s scale. Where reported, R² is variance-weighted across muscles within each day and then averaged across days. Lower MAE and higher R² are better.

| Forecast | Per-muscle L | Per-muscle X | Joint L | Joint X |
| --- | ---: | ---: | ---: | ---: |
| Fitting median | 0.5612 | 0.4594 | 0.5612 | 0.4594 |
| Compact NeuroTranslate | 0.7406 | 0.4088 | 0.6300 | 0.3976 |
| M1-tuned NDT3, 45M | 0.4176 | 0.4326 | 0.5224 | 0.4299 |
| Full five-pass NeuroTranslate 0.1 with fitted output | 0.7485 | Unmeasured | 0.6538 | Unmeasured |

L contributed 641 scored forecasts over three days and X contributed 898 over four. NDT3 led both fits on L, where the median also beat both NeuroTranslate entries. Compact NeuroTranslate led both fits on X. NDT3 had the smaller error on X on December 14 with the joint fit and December 19 with the per-muscle fit. [Daily scores](scores.json)

## NDT3 at fitting time

On L, the frozen five-pass forecasts supplied 16 inputs to a fitted output layer. We selected ridge fits on 72 measured samples from a separate earlier day. The matched measured-only and teacher fits used the same 144 fitting samples and both selected joint affine ridge with penalty 100. The teacher target averaged recorded EMG and the earlier-calibrated NDT3 forecast with equal weights. A within-day shuffle of the NDT3 targets tested the value of pairing them to their original times. The shuffled fit selected per-muscle ridge with penalty 0.01. At prediction time the fitted layer uses only NeuroTranslate’s outputs. An inference blend would run both models for each forecast.

| L forecast, 641 strict-history issues | nMAE | Stored-unit MAE | R² |
| --- | ---: | ---: | ---: |
| Measured-only fit | 0.65120 | 0.24426 | −0.05074 |
| NDT3-trained fit | 0.55741 | 0.20736 | +0.08111 |
| Shuffled NDT3 fit | 0.59145 | 0.22100 | −0.09342 |
| Earlier full-only fit, different issue schedule | 0.60277 | 0.20159 | −0.18986 |
| Calibrated NDT3 alone | 0.41758 | 0.14388 | +0.27713 |

The NDT3-trained fit improved both nMAE and R² over the measured-only and shuffled fits on average. On the three later days, nMAE improved against the measured-only fit each day. On the earlier tuning day it rose from 0.43927 to 0.45744. Relative to the earlier full-only fit, later nMAE fell 7.5% and stored-unit MAE rose 2.9%. Calibrated NDT3 alone led the teacher-trained fit on all three later days.

### Applying L’s fitted output to X

We applied the unchanged L fit to X’s five-pass output in the same 16 named muscle channels. The underlying model retained its X-specific adapter and scales and had already used X data. The complete recording-context series can carry information from earlier trials. Four first issues, one per day, matched the strict 320 ms context exactly. Each of those days had one sample, so within-day R² is undefined.

| X forecast | Strict 320 ms subset nMAE, 4 issues | Recording-context nMAE, 898 issues | Recording-context R² |
| --- | ---: | ---: | ---: |
| Original X full output | 0.20916 | 0.44393 | +0.31556 |
| Frozen L measured-only fit | 0.76613 | 1.58193 | −4.11663 |
| Frozen L NDT3-trained fit | 0.54910 | 1.13283 | −1.65461 |
| Frozen L shuffled NDT3 fit | 0.37025 | 0.56157 | +0.06353 |

The recording-context series scored 898 of 936 issues from 40 trials over four days. The NDT3-trained L fit cut nMAE by 28.4% versus the transferred measured-only L fit. X’s original output and the shuffled L fit each had lower nMAE on all four days. A full-day strict 320 ms five-pass comparison on X remains unmeasured here.

### Fitting on X’s earlier recordings

With 144 fitting and 72 tuning examples from X, the same teacher method on strict-history compact outputs lowered nMAE by 18.5% against a matched measured-only fit, from 0.54984 to 0.44804. R² rose on three of four dates and averaged 0.24678 and 0.28373, respectively. The unmodified compact forecast scored 0.44284 and 0.31197.

A separate X experiment fitted a regularized correction to the original full five-pass forecast. NDT3 used 320 ms of cortical spikes. NeuroTranslate retained its original recording context, which could include earlier trials. From 72 distinct December 10 trials we used one example per trial, in time order. The first 36 supplied the correction fit and the two subsequent blocks of 18 supplied the acceptance checks. The December 10 recording had already contributed to NeuroTranslate checkpoint selection. The teacher candidate scored 0.53064 nMAE and 0.25392 R² on the four later days, with 19.5% higher nMAE than the original forecast. The measured-only correction scored 0.53704 and 0.22760. Halving the measured-only correction scored 0.47552 and 0.30634. The teacher correction failed both earlier checks. NeuroTranslate retained X’s original output at all 936 issues and scored 0.44393 nMAE and 0.31556 R² on the 898 scorable forecasts. [Scores for all controls and dates](scores.json)

## Evaluation coverage and sources

The target is an acausally processed, session-normalized EMG envelope. Its stored mV scale describes the recorded signal. Force requires a separate measurement. These are descriptive results on public calibration recordings already used in project development. All three later L dates appear in the tuned NDT3 checkpoint’s session metadata. The seven X dates are absent from that list. Trial-level exposure and full pretraining exposure remain unknown. Local NDT3 used the authors’ weights on CPU, with original GPU numerical parity unverified. The official FALCON M1 benchmark scores contemporaneous EMG on a separate split. An independent transfer test would require new recordings and matched input context. [FALCON benchmark](https://github.com/snel-repo/falcon-challenge)

Adam G. Rouse and Marc H. Schieber collected the recordings. The DANDI datasets are CC BY 4.0. Joel Ye and colleagues published NDT3, whose model release lists CC BY-NC 4.0. This guide provides aggregate results. Obtain recordings and weights from the publishers under their respective terms. [M1-A recordings for L](https://dandiarchive.org/dandiset/000941) · [M1-B recordings for X](https://dandiarchive.org/dandiset/001209) · [NDT3 code](https://github.com/joel99/ndt3) · [NDT3 model release](https://huggingface.co/joel99/ndt3)
