# Force forecasts in Białystok

Simple

The forecasts estimate how much upward force a foot applies to a plate over the next tenth of a second. When we hid the latest 80 milliseconds of readings, the new blend averaged **11.06 N·s of error**. An earlier model designed for the same missing readings averaged **10.73 N·s**. The new blend had looked better on the people used to choose the model, reducing error from 9.90 to 9.77 N·s. The result in Białystok fell short of the rule for replacing the earlier model.

## Recordings and timing

Derlatka and Parfieniuk recorded 324 students aged 19 to 27 walking at their own pace in a lab in Białystok. Two plates were set into the walkway, one after the other. A plate gave 960 force readings each second. The unit, a newton, measures the upward push. We used 13,682 trials with verified dates and trial names. Twenty with unusual names were set aside. The authors marked when each foot came down and lifted. We matched the earlier contact with the first plate and the later contact with the second, then checked the gaps between their start and end times against the published ranges. We left out the estimated reading at each edge of the contact. All methods got the same 56,983 forecast moments from the same 324 people. [Derlatka and Parfieniuk, 2023](https://doi.org/10.1038/s41597-023-01964-z) · [Original force recordings](https://doi.org/10.6084/m9.figshare.20069924.v1) · [Stance indices](https://doi.org/10.6084/m9.figshare.20069927.v1) · [Author code](https://doi.org/10.6084/m9.figshare.17048528.v1) · [CC0 data dedication](https://creativecommons.org/publicdomain/zero/1.0/)

For each contact we made a first forecast after 154 sample periods and then waited another 250 periods before making the next one. Each forecast gets eight averages from the previous 160 milliseconds. A 20 millisecond average covers 19.2 sample periods at this recording speed. When an average starts or ends partway through a period, that reading contributes only the part of the period that falls inside. In the missing-reading test the models received the first four averages. We kept the last four hidden.

The score looks at the 96 readings from the next 100 milliseconds. Each reading contributes its signed force for one 960th of a second. Adding those contributions gives impulse in newton-seconds (N·s). For example, a force of 100 N held for a tenth of a second gives 10 N·s. The spacing means the later readings for one forecast never enter the earlier readings for another forecast on the same plate. We saved every forecast before converting those later readings to numbers for scoring.

## Forecasts and comparison

We trained with the original fitting people from GaitRec and Lencioni. We chose the new blend using separate GaitRec validation people. All model weights were fixed before we converted the Białystok force readings to numbers.

The two published recurrent models each use one learned step repeatedly to build a forecast. The step has 19,681 stored numbers in single precision, the same storage format for all of them. It runs six times with all the readings or three times with the latest ones missing. Both began with a model trained on Lencioni recordings. One then trained on GaitRec. The other used three parts GaitRec to one part Lencioni. [Original benchmark and weights](../README.md)

The earlier delayed specialist trained with the latest readings hidden. When the visible force was at least 20 N and had risen or stayed level, that example counted twice as much during training. The new blend starts with two copies of that specialist. One learns from cases where the earlier force rose or held level. The other learns from falling force. Each adjusts its learned numbers 4,096 more times. Both make three passes. The blend compares the first and fourth visible averages. A rise of at least 20 N gives the rising forecast all the weight, and a fall of at least 20 N gives all the weight to the falling forecast. Between these points the weights change evenly. At no change the blend uses half of each. When the latest available average is below 20 N, it keeps that force constant for the next tenth of a second. A negative average becomes zero. With all eight averages, both experimental approaches use the published GaitRec forecast.

The comparison also includes hold steady, which keeps the last average for the entire forecast, and recent trend, which fits a straight line to the three latest averages and continues it forward. Any projected force below zero becomes zero. An earlier model learned from walking and stair recordings. Force Switch chooses the recent trend with a full history. With the gap it holds below 20 N and uses that earlier trained model at or above 20 N. The Force Switch blend follows the same rule and gives 5% of the final estimate to the recent trend when it uses the trained model. [Force Switch methods](../../treadmill-switch/README.md)

For each forecast we took the size of the difference from the measured impulse. Then we averaged the errors for each person and averaged those numbers across people. Someone with more trials gets the same weight as someone with fewer. To see how much the difference might vary, we drew people again with replacement 4,000 times while keeping both forecasts for every selected person together. The middle 95% of those differences give the interval. The rule set before scoring required the new blend to lower the average by at least 2% compared with the best fixed comparison, with the whole interval for the gain above zero.

## Results

These are the average errors in N·s. A lower number means the forecasts were closer to what the plate measured.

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

With the latest readings hidden, the new blend improved on the published GaitRec model by 0.40 N·s. The paired interval for that gain was 0.32 to 0.48 N·s. The earlier delayed specialist did better overall. Against that specialist the blend made 0.33 N·s more error, with an interval of 0.24 to 0.42 N·s more. That is 3.1% more error on average. It was better for 97 of the 324 people. With all eight earlier readings, the published model that continued with both GaitRec and Lencioni gave the lowest error of 4.38 N·s.

We also looked at the direction of the earlier force. Compare the fourth available average with the first. If it is at least as high, count the history as rising or level. If it is lower, count it as falling. The cases near the switch sit within 20 N of level and have a fourth average of at least 20 N. Those cases are included in the first two rows and shown again at the bottom. All the entries in this table use the missing-reading condition.

| Earlier force | Windows | People | Two-forecast blend | Earlier delayed specialist |
| --- | ---: | ---: | ---: | ---: |
| Rising or level | 34,460 | 324 | 12.71 | 12.44 |
| Falling | 22,523 | 324 | 7.91 | 7.65 |
| Near the switch | 6,041 | 284 | 10.52 | 10.63 |

Near the switch the blend averaged 0.11 N·s less error than the earlier delayed specialist. The interval for that change spans a loss of 0.02 N·s to a gain of 0.26 N·s. The earlier specialist did better in each of the larger direction groups. [Aggregate scores and intervals](results.json)

These results come from recorded steps in one lab, where students picked their own walking pace. We used the authors’ timings from the full recordings to choose parts of the step that were well inside each contact. The forecast itself uses earlier force readings and estimates the next tenth of a second on the same plate. This tells us how the forecasts compare in these walking recordings.
