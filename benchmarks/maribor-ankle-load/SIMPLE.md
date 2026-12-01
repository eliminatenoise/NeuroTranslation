# Forecasting ankle load from surface EMG

## Simple

Electrical activity recorded at the skin helped forecast a load-cell reading during paced ankle effort. The test used four people whose recordings were left out of fitting. All four ways of using the electrodes passed the checks during effort. None passed at rest. The model that summarized the most recent visible readings had the lowest average effort error in both training runs. Using a longer history or a model that worked through the readings in order did not meet the rule for an improvement.

### What was recorded

The study was part of HybridNeuro at the University of Maribor. A person sat with their right foot strapped into an apparatus that held the ankle in place. They tried to lift the front of the foot, so they could put load on the apparatus while the ankle stayed fixed. Small electrodes on the skin above the tibialis anterior, the muscle at the front of the shin, recorded its electrical activity. This is surface electromyography, or EMG. A separate load cell recorded the load on the apparatus. The 64 electrodes and the sensor channel each provided 2,048 readings per second. [Dataset and CC BY 4.0 licence](https://dk.um.si/IzpisGradiva.php?id=96398&lang=eng) · [Author protocol](https://dk.um.si/Dokument.php?dn=&id=201723)

The comparison used the two one-minute effort trials per person. The target they followed went up and down about once every 1.4 seconds, or 0.7 cycles per second. The study also recorded seven trials per person sitting with their eyes closed. We used two of those rest recordings. Of the archive’s 20 participants, ten supplied data to fit the models and one was assigned to check the data and methods. Four other people contributed the 5,561 effort windows and 9,561 rest windows used here. Five people were kept in reserve and their recordings stayed unopened.

Each prediction covers one tenth of a second after the issue time. To make the answer, we add the signed readings over those 100 milliseconds, weighted by how much time each one represents. At the archive’s sample rate that means 204 complete slots and four fifths of the next one. Negative readings keep their sign. The resulting number represents the area under the stored reading over that short interval. The archive calls the sensor channel AUX. The exact conversion from the stored values to volts and from the signal to newtons or ankle torque remains unresolved. The errors below use **archive-native AUX units·s**, meaning the stored units multiplied by seconds.

### What the models saw

We split the earlier electrode readings into 20 ms sections. Each section becomes one number per electrode using a root mean square. That means squaring the values, averaging those squares and taking the square root. It gives the size of the electrical signal even when the raw values go above and below zero. A short history contained the eight latest visible sections, or 160 ms. A second 160 ms history started 80 ms earlier. Half of it overlapped the short history. Where we used both, the four extra sections made 240 ms of distinct history.

The seven gaps between the last visible readings and the forecast were 0, 20, 40, 60, 80, 100 and 120 ms. At an 80 ms gap, for example, the latest band ends 80 ms before the forecast starts. This excludes the newest readings while leaving the later 100 ms target the same. The models used the visible electrode values under the chosen gap. Force readings, the trial clock, the cue and the person’s identity were kept out of their inputs. The direct models used simple straight-line fits to summaries of the visible electrode readings. The summaries use a log scaling, then describe the average, last value, spread and change from first to last. The recurrent models work through the visible sections in order and carry information forward from one section to the next.

### How the forecasts compared

The table shows mean absolute error. It averages the size of the misses without treating a forecast that was too low differently from one that was too high. Lower is better. Each of the four people and each of the seven gaps contributed equal weight. The numbers show two runs with different fixed starts for fitting.

| Forecast | Effort run 1 | Effort run 2 | Rest run 1 | Rest run 2 |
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

The typical-load forecast always gives the middle value learned from fitting data, with equal weight for each person and for that person's effort and rest windows. The shuffle tests move each electrode history to another window in the same person, trial and gap. The first shuffle gives the already fitted model the wrong history at prediction time. The second also fits a model while the histories are shuffled. A model had to reduce error by at least 2% against each reference in both runs. We also estimated a 95% interval by repeatedly sampling the four participants with replacement and keeping each person's errors for the two methods together. The entire interval had to favour the aligned model. Forecasts were saved before the later load readings were opened for scoring.

The regular effort task gives even a clock a hint. The clock-only comparison knows the trial number, the number of samples since the recording started and the nominal pace. It fits repeating terms at 0.7 and 1.4 cycles per second on the fitting participants. The clock's error was 22.68 during effort. The short direct summary was **40.4% and 38.9% lower**. Its paired intervals for the absolute error reduction were 6.64–11.87 and 6.31–11.31 in the same archive units·s. All four electrode models passed this separate comparison. The rest recordings had no clock-only result.

We also swapped the saved predictions between effort windows from the same person and trial at nearly the same place in the scheduled cycle. All 5,561 effort windows could be paired, and the largest difference in nominal phase was 39.1 ms. The difference in the table is how much larger the average error became after the swap.

| Forecast | Error added by the swap, run 1 | Error added by the swap, run 2 |
| --- | ---: | ---: |
| Direct, current | 6.93 | 6.52 |
| Direct, current and earlier | 7.17 | 6.52 |
| Recurrent, current | 7.06 | 7.08 |
| Recurrent, current and earlier | 6.96 | 6.90 |

The swap checks whether the forecast was better matched to its own window among similar points in the nominal cycle. It uses the planned rhythm. The actual cue phase was unavailable as an independent measurement. The result is evidence about the association within these recordings. It leaves open whether part of the advantage came from deviations from the planned rhythm or another influence shared by the muscle and sensor readings.

### Setting a starting level for each electrode

A separate comparison used each trial's first second to estimate a typical level for each electrode. The model then used later signals divided by that level. A lower limit learned from the fitting people kept very small starting levels from becoming large multipliers. For every scored window the full 360 ms source history began at or after the end of that first second. The comparison scored the same 14,962 later windows in both branches, including 5,481 during effort and 9,481 at rest. It used the same four development participants.

For the recurrent model with both histories, effort error rose from 14.30 to 15.05 in one run and fell from 14.46 to 13.90 in the other. The estimated ranges for improvement were −2.89 to 0.56 and −1.48 to 2.61. Both included zero, so this approach missed the preset improvement rule. The short direct summary also did worse both times, from 13.49 to 15.34 and from 13.78 to 14.82. The scaling test was planned before the main outcomes became available. By the time the two secondary programs issued forecasts from electrode features alone, the main set of load-cell targets from the four people already existed and had been scored. The secondary scorer checked the sealed forecasts from both branches before reopening that same set of targets.

These are development results from a person sitting with the ankle held in place. A live device, clinical use, comparisons across different equipment and measurements in physical force or torque units all need separate tests. The trial-specific scaling comparison gives no basis for deploying per-person adaptation. The five reserved participants remain separate from these results.
