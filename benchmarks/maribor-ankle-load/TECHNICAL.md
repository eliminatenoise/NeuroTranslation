# Forecasting ankle load from surface EMG

## Technical

Past surface electromyography (EMG) improved forecasts of a load-cell signal during paced ankle effort in four participants held out of fitting. All four electrode models passed the original active-trial checks. None passed at rest. The direct summary of the shorter history had the lowest observed active error in both fixed runs. Neither extra history nor recurrence met the improvement rule.

### Recordings and target

In HybridNeuro v1.0.0, participants sat with the right foot strapped to a dynamometer. The benchmark used the two 60-second isometric dorsiflexion trials paced at a nominal 0.7 Hz and two of the seven eyes-closed rest recordings per participant. The right tibialis anterior grid and the load-cell AUX input share the documented 2,048 Hz acquisition clock. We used the 64 surface electrode channels and the directly sampled load-cell channel. The original archive contains 20 participants. Ten supplied fitting data, one was assigned to engineering, four to development and five remained untouched in reserve. The development set contained 5,561 active windows and 9,561 rest windows. [Dataset and CC BY 4.0 licence](https://dk.um.si/IzpisGradiva.php?id=96398&lang=eng) · [Author protocol](https://dk.um.si/Dokument.php?dn=&id=201723)

The target is the signed integral of the stored AUX reading over the next 100 ms. At 2,048 Hz it sums 204 full sample slots and 0.8 of the next, weighted by the sample period. All target and error values use **archive-native AUX units·s**. The export scale and polarity in physical units remain unverified. Voltage, force and torque conversions therefore remain unresolved. The GUI reference and interpolated task targets were excluded.

### Forecasts and controls

For an issue at time `t` with gap `g`, the current history comprises the eight 20 ms root-mean-square (RMS) bands in `[t − g − 160, t − g)`, with times in milliseconds. The older eight-band history ends 80 ms earlier. Four bands overlap, so the combined history has 12 distinct bands spanning 240 ms. The seven gaps were 0, 20, 40, 60, 80, 100 and 120 ms. Direct affine models used the mean, last value, standard deviation and last-minus-first change of log-transformed RMS per channel. Sequence models used a compact gated recurrent network over the same ordered bands. Within each family the two histories used matched model capacity and fitting draws. The input was earlier electrode activity under the specified gap. Subject, clock, cue and force readings were excluded.

Both fixed training runs used person- and activity-balanced fitting draws. Scoring averaged absolute error within a person, then weighted the four people and seven gaps equally. The no-sensor reference was a fit-set median with equal weight for each person and for effort and rest within that person. Both shuffle controls reassigned histories within person, trial and gap. One changed development inputs to the fitted model. The other also changed the inputs used for fitting. In each run, an arm had to reduce error by at least 2% against all three references and have a positive lower 95% paired participant bootstrap bound (4,000 resamples). Forecasts were frozen before development outcomes were read.

### Development results

Mean absolute error in archive-native AUX units·s. Lower is better.

| Forecast | Active run 1 | Active run 2 | Rest run 1 | Rest run 2 |
| --- | ---: | ---: | ---: | ---: |
| Typical load | 22.77 | 22.77 | 16.49 | 16.49 |
| Nominal clock only | 22.68 | 22.68 | — | — |
| Direct, current | **13.51** | **13.87** | 14.15 | 15.25 |
| Direct, current and earlier | 14.51 | 14.47 | 12.95 | 16.20 |
| Recurrent, current | 13.57 | 14.72 | 14.61 | 15.07 |
| Recurrent, current and earlier | 14.68 | 14.33 | 14.48 | 15.63 |
| Direct, current, shuffled at issue | 27.00 | 26.88 | 14.15 | 15.25 |
| Direct, current, shuffled at fit and issue | 22.37 | 22.08 | 16.17 | 17.79 |
| Direct, current and earlier, shuffled at issue | 28.37 | 27.82 | 12.96 | 16.20 |
| Direct, current and earlier, shuffled at fit and issue | 22.62 | 23.16 | 19.62 | 18.16 |
| Recurrent, current, shuffled at issue | 27.75 | 29.25 | 14.62 | 15.07 |
| Recurrent, current, shuffled at fit and issue | 21.79 | 22.01 | 17.49 | 18.34 |
| Recurrent, current and earlier, shuffled at issue | 28.69 | 28.49 | 14.48 | 15.63 |
| Recurrent, current and earlier, shuffled at fit and issue | 22.17 | 22.34 | 15.45 | 16.53 |

The separate active-trial clock reference used trial number and sample time from recording start. It fitted an intercept and sine and cosine terms at 0.7 and 1.4 Hz on the fitting participants. The current direct model reduced active error by **40.4% and 38.9%** relative to that reference. The 95% paired participant intervals for the absolute reduction were 6.64–11.87 and 6.31–11.31 AUX units·s. All four aligned active models cleared the clock comparison in both runs. There was no rest clock comparison.

A second check reassigned already issued forecasts among windows in the same participant, active trial and nominal phase bin. All 5,561 active windows paired. The largest nominal phase mismatch was 39.1 ms. Higher error after reassignment means that the forecast retained useful information tied to its own window under this pairing.

| Forecast | Error added by reassignment, run 1 | Error added by reassignment, run 2 |
| --- | ---: | ---: |
| Direct, current | 6.93 | 6.52 |
| Direct, current and earlier | 7.17 | 6.52 |
| Recurrent, current | 7.06 | 7.08 |
| Recurrent, current and earlier | 6.96 | 6.90 |

This comparison is observational and conditional on a same-person, same-trial pairing. The actual cue phase was unavailable as an independent measurement. The result leaves open contributions from unmeasured phase variation and other features shared by the electrode and load-cell readings.

### Scaling by the first second

A separate, prespecified comparison divided each electrode history by its typical RMS level in the first second of that trial, using a fit-only lower bound on the divisor. Both branches used the same later windows, with the full 360 ms source history starting at or after the end of the first second. The four development participants contributed 14,962 common windows, including 5,481 active and 9,481 at rest. On active trials, longer-history recurrent error changed from 14.30 to 15.05 and from 14.46 to 13.90. The 95% paired intervals for improvement, −2.89 to 0.56 and −1.48 to 2.61, both included zero. The preset improvement rule failed. The short direct model also worsened in both runs, from 13.49 to 15.34 and from 13.78 to 14.82. The scaling plan preceded the primary outcomes. The four-person primary target table already existed and had been scored when the two secondary programs issued their features-only forecasts. The secondary scorer verified both forecast seals before reopening that same target table.

The findings concern development forecasts on recorded, seated fixed-ankle trials. Independent reserve results, physical calibration, cross-apparatus transfer, live device performance and clinical use remain open. The scaling result provides no basis for deploying per-person adaptation.
