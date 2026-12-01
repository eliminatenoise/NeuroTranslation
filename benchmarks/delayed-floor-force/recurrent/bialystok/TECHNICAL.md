# Force forecasts in Białystok

Technical

With the latest 80 ms hidden, the two-forecast blend had a mean error of **11.06 N·s** on the Białystok recordings. The earlier delayed specialist had the lowest error at **10.73 N·s**. The blend missed the threshold for replacing it. On GaitRec validation people, the same blend had reduced error from 9.90 to 9.77 N·s.

## Recordings and timing

Derlatka and Parfieniuk recorded 324 students aged 19–27 walking at a self-selected pace in one laboratory. Two successive force plates measured vertical force in newtons at 960 Hz. We retained 13,682 trials with verified date and trial names, set aside 20 with atypical names, and matched each trial to its supplied foot-contact indices. Earlier contact went with the first plate and later contact with the second. Onset and offset separations matched the authors’ reported sample ranges. Both estimated boundary readings were excluded from each contact interval. The same 56,983 windows from 324 people entered all comparisons. [Derlatka and Parfieniuk, 2023](https://doi.org/10.1038/s41597-023-01964-z) · [Original force recordings](https://doi.org/10.6084/m9.figshare.20069924.v1) · [Stance indices](https://doi.org/10.6084/m9.figshare.20069927.v1) · [Author code](https://doi.org/10.6084/m9.figshare.17048528.v1) · [CC0 data dedication](https://creativecommons.org/publicdomain/zero/1.0/)

Issue the first forecast 154 sample periods after the start of each retained interval, then advance 250 sample periods. Each of the eight earlier 20 ms means uses overlap weights on the native sample periods. A 20 ms bin spans 19.2 periods. Sum the 96 signed plate readings at and after issue and divide by 960 for the measured 100 ms impulse, in newton-seconds (N·s). No outcome interval is reused as an input on the same plate. For the 80 ms gap, hide the last four means. Store all forecasts before converting the measured outcomes to numbers.

## Forecasts and comparison

All model fitting used the original GaitRec and Lencioni fitting people. The two-forecast blend was chosen on the separate GaitRec validation people and frozen before the Białystok measurements were decoded.

Each published recurrent checkpoint has 19,681 single-precision parameters and repeats one trained block six times with full readings or three times with the gap. Both begin from a model trained on Lencioni. The two published continuations used GaitRec alone or a 75% GaitRec and 25% Lencioni mixture. The previous delayed specialist trained on GaitRec with the gap and gave twice the weight to loaded rising-or-level histories. For the blend, two copies of that specialist continued on rising-or-level and falling histories, respectively. Each had 4,096 further updates. Each uses three passes. If the first-to-fourth mean change is d in newtons, the rising weight is `0.5 + d/40`, limited to the interval [0, 1]. The falling prediction receives the remainder. A last available mean below 20 N uses the nonnegative hold estimate. Both experimental methods use the published GaitRec prediction with the full history. [Original recurrent benchmark and weights](../README.md)

Hold steady uses the latest available mean for the whole forecast interval, with a minimum of zero. Recent trend extends a line fitted to the last three available means and sets projected negative values to zero. The earlier mixed-activity model used walking and stair recordings. Force Switch uses the trend with full readings. With the gap it holds below 20 N or uses the earlier mixed-activity model. Its blend uses the same rules and, when the gap is present and the latest mean is at least 20 N, combines 95% mixed-activity forecast and 5% recent trend. [Force Switch methods](../../treadmill-switch/README.md)

Take absolute error for each window. Average within person first, then across people. For each comparison, resample people in matched pairs 4,000 times and take the 2.5th and 97.5th percentiles. Before the outcome was opened, the replacement rule required at least a 2% reduction and a paired interval above zero for the gain over the strongest fixed comparator with the gap.

## Results

These mean absolute errors are in N·s.

| Method | Full history | Latest 80 ms missing |
| --- | ---: | ---: |
| Two-forecast blend | 4.67 | 11.06 |
| GaitRec recurrent | 4.67 | 11.46 |
| GaitRec and Lencioni recurrent | 4.38 | 12.26 |
| Earlier delayed specialist | 4.67 | 10.73 |
| Hold steady | 11.27 | 20.62 |
| Recent trend | 14.08 | 50.20 |
| Force Switch | 14.08 | 18.20 |
| Earlier mixed-activity model | 7.96 | 18.20 |
| Force Switch blend | 14.08 | 18.04 |

With the gap, the blend reduced error relative to the published GaitRec version by 0.40 N·s, with a paired 95% interval of 0.32 to 0.48 N·s. The earlier specialist was more accurate than the blend by 0.33 N·s, with a paired interval of 0.24 to 0.42 N·s. This is a 3.1% increase in error. The blend had lower error than the earlier specialist in 97 of 324 people. The mixed-source published model led with full readings at 4.38 N·s.

For the delayed comparison, rising or level means the fourth visible mean is at least the first. Near the switch means the difference is within 20 N and the fourth mean is at least 20 N. Those rows also belong to one of the first two groups.

| Earlier force | Windows | People | Two-forecast blend | Earlier delayed specialist |
| --- | ---: | ---: | ---: | ---: |
| Rising or level | 34,460 | 324 | 12.71 | 12.44 |
| Falling | 22,523 | 324 | 7.91 | 7.65 |
| Near the switch | 6,041 | 284 | 10.52 | 10.63 |

Near the switch, average error decreased by 0.11 N·s against the earlier specialist. The paired interval for the gain ranged from −0.02 to 0.26 N·s. The earlier specialist led on both larger direction groups. [Aggregate scores and intervals](results.json)

This comparison covers recorded plate contacts during self-paced walking in one laboratory. Contact labels came from the complete recordings and were used to choose eligible windows for offline scoring. Each target concerns one plate and the next 100 ms. The result supports a comparison within these recorded conditions.
