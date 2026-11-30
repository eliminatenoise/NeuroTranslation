# Hand forecasts across recording setups

## Technical

Open a terminal in the comparison folder and run either command with Python 3.10 or later. The program uses the standard library.

```sh
python forecast.py example-glove.json --instrument glove-five
python forecast.py example-vicon.json --instrument vicon-four
```

The default method is `trend`. Add `--method hold` to repeat the last measurement. Input JSON has an `angles_deg` array of eight finite degree vectors at −350, −300, −250, −200, −150, −100, −50 and 0 ms relative to issue. Each result reports `predicted_angles_deg` at a 300 ms lead, in the supplied instrument’s coordinates and channel order. The portable program uses recent angles and requires no neural weights.

| Instrument option | Input columns in order |
| --- | --- |
| `glove-five` | `ThumbMPJ`, `IndexMPJ`, `MiddleMPJ`, `RingMIJ`, `PinkieMPJ` |
| `glove-four` | `IndexMPJ`, `MiddleMPJ`, `RingMIJ`, `PinkieMPJ` |
| `vicon-four` | `RIndexJ1Proj_Y`, `RThirdJ1Proj_Y`, `RRingJ1Proj_Y`, `RPinkieJ1Proj_Y` |

## Instruments and evaluation

This offline benchmark applied the published MyoKi-trained NeuroTranslate 0.1 pose checkpoints to an independent recording setup, Reach&Grasp. Each of three reserved people contributed 16 tasks per measurement arm. The CyberGlove arm uses five joint readings. Its four-angle control omits the thumb from the same glove histories. Vicon uses four camera-derived projected flexion angles at the finger bases. Published movement examples support the four-finger sign convention. Cross-instrument anatomical zero and signed optical thumb equivalence remain unverified. In the four-angle neural arms, the missing thumb input stays at the fixed MyoKi training centre and only measured angles enter loss and scores. Each arm’s errors use that instrument’s reported degrees.

The study scheduled issues every 100 ms from 800 ms into each recording. A nominal 100 Hz clock supplied the latest native row at or before each history boundary, including a −400 ms continuity check before the eight model rows. After sealing forecasts and input row indices, it selected the first native target row at or after issue +300 ms. History and target tolerances were one-sided, up to 10.01 ms in their respective directions. A pilot used 8 ms. Before reserved acquisition, the largest development/fit native step of 10.001408 ms justified the one-step tolerance. The maximum scored target delay was 10.000384 ms. Accepted histories and target spans required finite observed angles and gaps of at most 25 ms.

## Forecasts and results

Hold returns the current vector. The trend forecast is `latest + 3g × (latest − 100 ms reading)`. Development selected `g` as 1 for each glove arm and 0.5 for Vicon. The frozen model took either reported degrees directly or recent changes anchored at the fixed MyoKi training centre. The anchored method added the predicted change back to the latest reported reading. A nonnegative blend selected on two development people assigned zero weight to the neural forecast in every arm, producing exactly the trend shown below.

Errors are mean absolute differences in degrees, averaged over measured angles and windows within each trial, over tasks within each person, and over people equally.

| Mean absolute error (°) | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Hold | 1.573 | 1.641 | 2.203 |
| Trend | 0.616 | 0.650 | 1.966 |
| Frozen model, reported angles | 2.148 | 2.324 | 2.866 |
| Frozen model, anchored at current pose | 1.916 | 2.066 | 2.561 |
| Further training on MyoKi only | 0.616 | 0.649 | 1.962 |
| Further training on both datasets | 0.600 | 0.626 | 1.964 |

All arms scheduled 28,957 windows in 48 trials. Each glove arm issued 28,957 forecasts and scored 28,813. Vicon issued 28,916 and scored 28,772. The glove arms share underlying recordings.

The portable program reproduced the trend forecasts for all 86,830 issued histories across the three arms, including two views of the same glove files.

The two research-only fits learned corrections to the fixed trend. Both started from the same three published FP32 checkpoints and used 1,200 AdamW updates per seed at learning rate 0.0005 and batch size 128. Both drew from 9,498 original MyoKi fit windows. The pooled arm drew half its examples on average from Reach&Grasp recordings on five separate fit people. The archive lacked two fit glove recordings. Before reserved acquisition, the two development people’s recordings determined checkpoint and correction strength, and whether to use one, two or four passes through the same recurrent block over the same eight input rows. The study averaged the three retained forecasts per fit and compared the fits on the same test windows and target masks. These fits are separate from the released MyoKi checkpoints.

| Pooled error reduction (°) | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Relative to the trend | 0.0167 | 0.0243 | 0.0021 |
| Relative to MyoKi-only further training | 0.0167 | 0.0232 | −0.0015 |
| Paired 95% interval for the MyoKi-only comparison | [0.0085, 0.0247] | [0.0141, 0.0324] | [−0.0040, 0.0007] |

Positive values favour pooling. These exploratory intervals use 10,000 paired resamples of just three people. The preset rule required complete person coverage, at least 0.25° improvement over the stronger baseline, a positive paired interval and, for a further-trained candidate, a nonzero correction. Every learned candidate fell below the preset accuracy requirement.

## Recent movement

A secondary diagnostic defined recent motion as a change of at least 2° in any measured angle during the last 100 ms of the input. It reused the same target rows and kept the same weighting within each group. It may capture instrument noise and did not enter model selection.

| Group | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Recent motion, scored windows | 3,671 | 2,724 | 5,783 |
| Recent motion, trend / pooled error (°) | 0.934 / 0.902 | 1.011 / 0.960 | 3.243 / 3.236 |
| Nearly still, scored windows | 25,142 | 26,089 | 22,989 |
| Nearly still, trend / pooled error (°) | 0.585 / 0.570 | 0.614 / 0.594 | 1.601 / 1.600 |

The test used reported joint angles as inputs and targets. All timings refer to intervals within the recordings. See the [aggregate results](results.json) and [source record](source.json).

## Sources

Daniel Andreas and colleagues released MyoKi v1, which supplied the original training data. [Dataset](https://doi.org/10.6084/m9.figshare.28696778.v1) · [Methods](https://doi.org/10.1038/s41597-025-05852-6) · [Published MyoKi model](https://github.com/eliminatenoise/NeuroTranslation/tree/5c064346f045170d56ed2420ab23d462a1b777fe/models/myoki-hand)

Dario Di Domenico and colleagues released Reach&Grasp v1.0 and documented the camera-derived angles. The two dataset records carry CC BY 4.0. [Dataset](https://doi.org/10.48557/L6OWMM) · [Methods](https://doi.org/10.1038/s41597-025-04552-5) · [Figure 6 angle mapping](https://github.com/DarioDiDomenico/SData_ReachGrasp/blob/main/code/Figure_6_8.m) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
