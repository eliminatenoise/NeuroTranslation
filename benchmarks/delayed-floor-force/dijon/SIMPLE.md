# Floor force forecasts in a second lab

Simple

On plates that had recently carried load, the mixed-activity model's average error was **25.669 N·s** with an 80 ms gap, compared with **27.530 N·s** for holding the last reading steady. That is 6.8% lower. With every force reading available, a straight-line forecast had the lowest loaded-plate error at **10.757 N·s**. The mixed-activity error in that condition was **12.203 N·s**. Simple rules also led on quiet plates and across all windows at both gaps.

## What the plate measured

When a foot presses down on a floor plate, the instrument measures the force between the foot and floor. We used its upward component. The models forecast how much upward push the same plate will measure over the next tenth of a second. To get the reference answer, we added 100 successive readings from that plate, taken one millisecond apart, with each multiplied by one millisecond. We kept the sign of each reading, so a value below zero reduced the total. That total is called impulse. Its unit is the newton-second, written N·s.

We used ordinary overground walking from the first visit of 29 Dijon participants. One other participant's recording was used to check how the instruments stored their readings. The two plates kept their own calibrated direction and measurements. Every 400 ms, we made a forecast for each plate whose readings covered the needed time. The spacing kept the time used for one forecast's answer out of the earlier readings used by another forecast.

## What each method saw

We took eight readings, each an average over 20 ms. In the complete version, all eight were available. In the gap version, we hid the four newest averages, leaving the four older averages. Holding steady means forecasting the last available force for the next 100 ms, with a floor of zero. Recent trend extends a straight line from the last three available averages and floors the predicted force at zero. Zero load always predicts zero. The other two methods learned to forecast from earlier force readings. Both were tested with both amounts of information. Adding 4,096 N to each of the four hidden readings left every prediction with the gap exactly the same. We saved the new forecasts before reading the recorded outcomes for this comparison.

The force-only checkpoints were fitted on 31 people in the Lencioni study. Each forecast used its original saved weights. The walking model learned on level, heel and toe walking and applies its attention layer once. The mixed-activity model adds stair ascent and descent to its fit and applies its layer three times. Their score difference combines the two changes. [Exact model code and weights](https://github.com/eliminatenoise/NeuroTranslation/tree/157d7625a75e729c38e39d80ed360fe6d788e706/docs/delayed-floor-force/model)

The Dijon archive had already been evaluated with other models in this project. This is a transfer check for these specific weights. The settings stayed fixed throughout the comparison. The inputs come from recorded plates with an artificial gap. [Earlier Dijon protocol](https://github.com/eliminatenoise/NeuroTranslation/blob/88860a92b05570c8ac30e9ae395edbcb61fa4eab/benchmarks/expanded-walking-research/cross-lab-force/source-mix/dijon/TECHNICAL.md)

## How to read the results

We identified recently loaded windows using the last 20 ms average available in both tests. That average covers the period from 100 to 80 ms before the forecast starts. At an average of 20 newtons or more, the window enters the recently loaded group. The remaining windows form the quiet group. Both tests score exactly the same windows within each group.

A forecast that misses the recorded impulse by 5 N·s contributes 5 N·s of error, whether it was too high or too low. We averaged each person's errors first, then gave the 29 people equal weight. The three error columns give mean absolute error in N·s. Lower values are better.

| Force gap | Method | Recently loaded, 887 windows | Quiet, 18,959 windows | All 19,846 windows |
| --- | --- | ---: | ---: | ---: |
| 0 ms | Hold steady | 12.199 | 0.301 | 0.869 |
| 0 ms | Recent trend | 10.757 | 0.291 | 0.795 |
| 0 ms | Zero load | 40.723 | 0.474 | 2.413 |
| 0 ms | Walking model | 12.568 | 8.612 | 8.796 |
| 0 ms | Mixed-activity model | 12.203 | 7.948 | 8.152 |
| 80 ms | Hold steady | 27.530 | 0.475 | 1.775 |
| 80 ms | Recent trend | 35.332 | 0.479 | 2.151 |
| 80 ms | Zero load | 40.723 | 0.474 | 2.413 |
| 80 ms | Walking model | 26.139 | 13.921 | 14.502 |
| 80 ms | Mixed-activity model | 25.669 | 20.384 | 20.632 |

On loaded windows with the gap, mixed improved on hold for 28 of 29 people. Its mean reduction was 1.860 N·s, with a paired 95% interval of 1.193 to 2.554. The improvement over the walking model was 0.470 N·s, with interval 0.206 to 0.735. With all readings, mixed had 1.447 N·s more error than trend, with interval 0.648 to 2.201. Across identical loaded windows, the gap added 13.571 N·s of error to walking and 13.466 N·s to mixed.

The intervals come from repeating the comparison 4,000 times with new samples of the 29 people, using the same sampled people for both methods each time. The middle 95% of those differences gives the displayed interval. Quiet periods account for 18,959 of the 19,846 windows. Averaged across the full recording, the simple rules had lower errors at both gaps.

The numbers apply to a single plate during the tested overground walking. The group describes force observed earlier on a plate, which can change by forecast time. The comparison uses force channels only. A new test would be needed to establish transfer of the muscle-assisted blend or performance during a live sensor delay. [Technical](TECHNICAL.md) · [All scores and differences](results.json)

## Sources

[Dijon study](https://www.nature.com/articles/s41597-024-03420-y) · [Versioned Dijon data](https://doi.org/10.6084/m9.figshare.25592865.v1) · [Lencioni training data](https://doi.org/10.6084/m9.figshare.c.4494755.v1) · [Original Floor Force Forecasts](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/)
