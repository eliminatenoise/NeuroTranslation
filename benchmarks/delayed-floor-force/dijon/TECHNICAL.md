# Floor force forecasts in a second lab

Technical

On plates that had recently carried load, the mixed-activity model's average error was **25.669 N·s** with an 80 ms gap, compared with **27.530 N·s** for holding the last reading steady. That is 6.8% lower. With every force reading available, a straight-line forecast had the lowest loaded-plate error at **10.757 N·s**. The mixed-activity error in that condition was **12.203 N·s**. Simple rules also led on quiet plates and across all windows at both gaps.

## Cohort and clock

Use the 29 evaluation participants' first-session comfortable overground walking, excluding the engineering record. The versioned Dijon data provide calibrated signed vertical force at 1,000 Hz from two separate plates, with 100 Hz frames. Score each plate independently. The issue grid begins 200 ms into a trial and advances by 400 ms on the original frame clock. Each outcome sums the next 100 native signed force readings with a 1 ms multiplier. The issue histories and targets of different rows do not overlap in time on the same plate.

## Frozen forecasts

Take the last eight 20 ms means of the stored past force history. Use all eight at 0 ms gap and the first four at 80 ms. For each gap, run hold at the last available force clipped at zero, recent linear trend from the last three available means, and zero load. The trend forecasts the five 20 ms centers of the outcome interval, clips each force at zero, and sums the five impulses. The two saved attention models run for each gap in FP32 with their original scaling. Adding 4,096 N to each of the four withheld means left every 80 ms forecast byte identical. The new forecasts were sealed before reading the numerical outcomes for this comparison.

The force-only checkpoints were fitted on 31 people in the Lencioni study. Each forecast used its original saved weights. The walking model learned on level, heel and toe walking and applies its attention layer once. The mixed-activity model adds stair ascent and descent to its fit and applies its layer three times. Their score difference combines the two changes. [Exact model code and weights](https://github.com/eliminatenoise/NeuroTranslation/tree/157d7625a75e729c38e39d80ed360fe6d788e706/docs/delayed-floor-force/model)

The Dijon archive had already been evaluated with other models in this project. This is a transfer check for these specific weights. The settings stayed fixed throughout the comparison. The inputs come from recorded plates with an artificial gap. [Earlier Dijon protocol](https://github.com/eliminatenoise/NeuroTranslation/blob/88860a92b05570c8ac30e9ae395edbcb61fa4eab/benchmarks/expanded-walking-research/cross-lab-force/source-mix/dijon/TECHNICAL.md)

## Results

A recent-force mean of at least 20 N defines the loaded group. Lower values define the quiet group. Both use the last shared force bin, which spans 100 to 80 ms before issue. Use identical support at both gaps. All 19,846 issued rows have finite outcomes. Compute mean absolute error within person, then average the 29 participant means equally. All table values are N·s.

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

The paired intervals use the 2.5th and 97.5th percentiles of 4,000 participant-level resamples with seed 3469. No switch rule or fit was selected from the archive.

The numbers apply to a single plate during the tested overground walking. The group describes force observed earlier on a plate, which can change by forecast time. The comparison uses force channels only. A new test would be needed to establish transfer of the muscle-assisted blend or performance during a live sensor delay. [Simple](SIMPLE.md) · [All scores and differences](results.json)

## Sources

[Dijon study](https://www.nature.com/articles/s41597-024-03420-y) · [Versioned Dijon data](https://doi.org/10.6084/m9.figshare.25592865.v1) · [Lencioni training data](https://doi.org/10.6084/m9.figshare.c.4494755.v1) · [Original Floor Force Forecasts](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/)
