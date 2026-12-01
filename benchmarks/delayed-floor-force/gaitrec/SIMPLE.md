# Force Switch blend

Simple

[Open the force forecast in your browser](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/switch/) · [Technical](TECHNICAL.md)

A force plate measures how hard a foot presses against the ground. This forecast uses earlier readings to estimate how much upward force will act over the next tenth of a second. That amount is called impulse and is measured in newton-seconds (N·s). The test compared each forecast with the amount measured by the same plate.

## Readings and forecasts

We used the GaitRec study’s test group. For each participant, we took the earliest qualifying session from their first admission, at their own walking speed and in normal shoes. If two sessions had the same date, we took the lower session number. The test covered 58,462 time windows in 5,309 trials from 670 people. A trial can supply several windows. The archive stores a separate section for each foot. We scored each set of readings on its own.

The archive supplies 250 vertical force readings per second and keeps the sections where a foot was on the plate. Each forecast needed 160 milliseconds of earlier readings and 100 milliseconds of later readings within that recorded section. We averaged five readings at a time to make eight 20 ms averages before each forecast. For the delayed test, we hid the four newest averages. The later 25 readings gave the measured impulse. We saved all forecasts before reading their measured outcomes. Changing the four hidden averages left every delayed forecast unchanged. [GaitRec study](https://doi.org/10.1038/s41597-020-0481-z) · [Versioned dataset](https://doi.org/10.6084/m9.figshare.c.4788012.v1)

**Hold steady** keeps the newest available average force constant. **Recent trend** estimates how the last three available averages were changing and continues that line. With all eight readings, **Force Switch** and **Force Switch blend** both use the trend. With the last 80 ms hidden, both hold steady when the most recent reading they can see is below 20 N. At 20 N or above, Force Switch uses the trained forecast. The blend uses 95% of that forecast and 5% of the recent-trend forecast. For example, a trained forecast of 50 N·s and a trend forecast of 40 N·s give a blend of 49.5 N·s. Forecasts have a lower limit of zero. The measurements keep their original signs.

We chose those weights using 8,259 windows from 31 earlier Lencioni training participants. Their recordings covered level, heel and toe walking and going up and down stairs. We considered weights in five-percentage-point steps. We tried one mixture for all steps and separate mixtures based on whether the fourth available mean was higher than, equal to or lower than the first. We left out each training person in turn when fitting the mixtures. The trained forecast itself already learned from those people. The single mixture did slightly better in that comparison, so we used it across the three test archives. The 20 N rule was already fixed from the earlier Dijon work. The trained model parameters and the new blend weights stayed fixed throughout the Dijon, WBDS and GaitRec assessments.

## Forecast error with the newest 80 ms hidden

Lower error means the estimate was closer to what the plate later measured. We averaged the errors for each person first, then gave every person equal weight. Values are in N·s.

| Archive | People | Windows | Hold steady | Recent trend | Force Switch | Blend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GaitRec, overground | 670 | 58,462 | 16.652 | 35.000 | 14.607 | 14.154 |
| Dijon, overground | 29 | 19,846 | 1.775 | 2.151 | 1.684 | 1.673 |
| WBDS, treadmill | 41 | 6,150 | 21.643 | 28.921 | 20.889 | 20.746 |

On GaitRec, the blend reduced the average error by 0.453 N·s, or 3.10%, and helped 533 of 670 people. A paired 95% interval from 4,000 resamples of the participants was 0.401 to 0.503 N·s. The two earlier archives kept their original test recordings. With all readings available, both switch methods use the same trend. Their errors were 9.969 N·s in GaitRec, 0.795 in Dijon and 10.541 in WBDS. The trained forecast on its own was more accurate with all readings in GaitRec, at 7.417 N·s. Its full-reading errors in Dijon and WBDS were 8.152 and 11.732 N·s. The switch used its same full-reading rule across the three archives.

## Where the blend helped

In GaitRec, changes in force gave different results. When the earlier readings were rising or level, the blend reduced error by 0.692 N·s on 39,926 windows. When those readings were falling, it added 0.107 N·s of error on 18,536 windows. The study included groups labelled by ankle, heel-bone, hip and knee conditions. Mean error fell in each of those groups. It rose by 0.145 N·s in the 62 healthy controls, whose 95% interval for improvement ranged from −0.361 to 0.058 N·s.

GaitRec trimmed off the parts at the edges of a step below 25 N. Every window tested here triggered the trained branch. The result applies to the part of a step with a recorded force trace through the end of the forecast. Activity in the other foot and the timing between feet are outside this recording. The delay was created by hiding data from recorded trials. [All scores and intervals](results.json) · [Dijon comparison](../dijon/) · [WBDS comparison](../treadmill-switch/)
