# Hand forecasts across recording setups

## Simple

Open a terminal in the comparison folder. Use Python 3.10 or later. You can run the examples with Python’s standard library and the supplied files.

```sh
python forecast.py example-glove.json --instrument glove-five
python forecast.py example-vicon.json --instrument vicon-four
```

The glove example uses five readings, one for the base of each digit. The camera example uses four. Each command prints the expected angles 300 milliseconds later, in degrees on that instrument’s scale. The values appear under `predicted_angles_deg`, in the same order as the input. Add `--method hold` to see what the forecast would say if each angle stayed where it was at the final reading. The examples use these two simple methods and need no neural network files.

To use your own data, put eight rows under `angles_deg` in a JSON file like either example. Put the oldest row first and leave 50 milliseconds between rows. The first row is 350 milliseconds before the forecast, and the last row is the moment the forecast is made. The rows are at −350, −300, −250, −200, −150, −100, −50 and 0 milliseconds. Enter a finite number of degrees for every angle in every row. Use the instrument option that matches the readings.

| Instrument option | Input columns in order |
| --- | --- |
| `glove-five` | `ThumbMPJ`, `IndexMPJ`, `MiddleMPJ`, `RingMIJ`, `PinkieMPJ` |
| `glove-four` | `IndexMPJ`, `MiddleMPJ`, `RingMIJ`, `PinkieMPJ` |
| `vicon-four` | `RIndexJ1Proj_Y`, `RThirdJ1Proj_Y`, `RRingJ1Proj_Y`, `RPinkieJ1Proj_Y` |

The default `trend` method reads the last row and the row 100 milliseconds before it. For a glove reading that rose from 20° to 22° in that time, it adds three times the 2° change to 22° and forecasts 28°. The Vicon setting uses half the projected change, so those same input numbers give 25°. The hold method would give 22° in either case. These are made-up readings to show the calculation. Each forecast changes only the supplied instrument angles.

## The two recording setups

The original NeuroTranslate 0.1 hand model learned from MyoKi, a study that recorded hand movement during everyday activities. This comparison applied those published model files to Reach&Grasp, a separate study with its own equipment and people. Past joint angles supplied the inputs, later joint angles supplied the targets, and all timings came from within the recordings.

Reach&Grasp’s CyberGlove gives readings for the five digit bases. The comparison also used the same glove readings with the thumb left out, so it could check the same four digits that the Vicon camera setup supplied. Vicon tracks markers and uses their positions to calculate each finger-base angle along a chosen direction. The study’s opening and closing examples support the direction of change for those four angles. The glove and the cameras have no verified shared zero, so a reading of 20° can represent different physical positions. The matching direction for an optical thumb angle also remains unverified. The neural model still expects a thumb input, so the four-angle tests give it one fixed value from its MyoKi training. The error calculation counts only the four measured fingers.

## How the forecasts were tested

Each instrument’s original recording supplied about 100 readings per second. Starting 800 milliseconds into a recording, the test made a forecast every 100 milliseconds. At each requested time in the past, it used the latest reading at or before that time. It also checked the span from 400 milliseconds before issue to make sure the history was continuous. That additional boundary check is separate from the eight input rows. Forecasts and the rows used to make them were saved before the scorer selected a future target. The target was the first reading at or after 300 milliseconds after issue.

Timing matters because the requested times can fall between two actual readings. The largest gap between consecutive readings in the development and fitting files was 10.001408 milliseconds. Before opening the reserved recordings, the study raised the timing allowance from 8 to 10.01 milliseconds, enough for one native step. A past reading could land up to that far before its requested time. A target could land up to that far after. The largest actual target delay was 10.000384 milliseconds. Missing angles or a gap of more than 25 milliseconds could make a forecasting span unusable.

Three reserved people each supplied 16 tasks per measurement arm, for 48 trials in each column of the results below. Each arm had 28,957 planned forecast times. Both glove arms issued 28,957 forecasts and scored 28,813. Vicon issued 28,916 and scored 28,772. The two glove columns come from the same recordings. For each forecast, the score uses how far each predicted angle was from its measured target, regardless of direction. The test averages over the angles and forecast windows in each trial, then gives each task the same weight within a person and each person the same weight in the result.

The portable program reproduced the trend forecasts for all 86,830 issued histories across the three arms, including two views of the same glove files.

## Results for the original model and the simple forecasts

For one test, the original model took the angles as reported by the instrument. In a second test the model kept the recent changes in the readings and placed the most recent reading at the centre it had learned from MyoKi. It then added its forecast change to the actual latest reading from Reach&Grasp. This let the test check whether shifting the starting point helped when using a different instrument.

Two other people’s development recordings set how much recent movement to carry forward in the trend. They also set the mix of the trend and the original model. The chosen mix assigned zero weight to the model in all three arms. It used the full projected change for both glove arms and half the projected change for Vicon. That makes the chosen mix and the trend in the table the same forecast.

| Average absolute error in degrees | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Hold the latest angle | 1.573 | 1.641 | 2.203 |
| Extend the recent trend | 0.616 | 0.650 | 1.966 |
| Original model, angles as reported | 2.148 | 2.324 | 2.866 |
| Original model, anchored at the current pose | 1.916 | 2.066 | 2.561 |
| Further training on MyoKi only | 0.616 | 0.649 | 1.962 |
| Further training on both datasets | 0.600 | 0.626 | 1.964 |

Lower is better. The trend had lower error than both ways of using the original model and than holding the latest angle in all three arms.

## Results after further training

Two research fits learned small corrections to the trend forecast. Both started from the same three published MyoKi model checkpoints, which are saved sets of model weights. Each fit used the same AdamW training rule at a learning rate of 0.0005 and 1,200 updates of 128 examples for each starting checkpoint. For one fit all examples came from the 9,498 original MyoKi windows. For the other, half came on average from those MyoKi windows and half from Reach&Grasp recordings of five separate fit people. The archive lacked two glove recordings in that fit group. Before opening the reserved recordings, the team used the two development people to choose the saved training states and the strength of the correction. The same development recordings determined whether each selected model made one, two or four passes through the same block of calculations over the same eight input rows. The team averaged the three selected forecasts and compared the two fits on exactly the same available test windows. The original released MyoKi checkpoints are a separate set of model files.

| Error reduction from training on both datasets, in degrees | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Compared with the trend | 0.0167 | 0.0243 | 0.0021 |
| Compared with further MyoKi-only training | 0.0167 | 0.0232 | −0.0015 |
| 95% range for the MyoKi-only comparison | 0.0085 to 0.0247 | 0.0141 to 0.0324 | −0.0040 to 0.0007 |

A positive value means lower error with both datasets. For example, the drop in four-angle glove error from 0.650° to 0.626° is about 0.024°. The Vicon result against MyoKi-only training is slightly worse on average, and its range includes zero. To get each range, the study drew new groups of three, with replacement, from the same three people 10,000 times. Keeping each person's two scores together makes the comparison paired. The range describes the sensitivity to who is drawn from this small group. Thousands of forecast windows from those same people still leave only three independent people.

Before looking at the results for those people, the study set 0.25° as the minimum reduction in error over the stronger simple method. It required an interval above zero, usable results from each of the three people and, for a further-trained candidate, some contribution from the learned correction. Even the largest pooled gain over the trend was about one tenth of the preset margin. Every learned candidate fell below the preset accuracy requirement.

## Forecasts during recent movement

A second look used the same forecasts and outcomes. It called a window “recent motion” when any measured angle changed by at least 2° over the last 100 milliseconds before the forecast. The “nearly still” group includes the other windows. Changes in readings can include camera or glove noise. The grouping used only past readings and played no part in choosing a model.

| Scored group | Glove five | Glove four | Vicon four |
| --- | ---: | ---: | ---: |
| Recent motion, windows | 3,671 | 2,724 | 5,783 |
| Recent motion, trend error / pooled error (°) | 0.934 / 0.902 | 1.011 / 0.960 | 3.243 / 3.236 |
| Nearly still, windows | 25,142 | 26,089 | 22,989 |
| Nearly still, trend error / pooled error (°) | 0.585 / 0.570 | 0.614 / 0.594 | 1.601 / 1.600 |

Training on both datasets reduced the glove error by a little in each group. The Vicon results differed by less than 0.01° in either group. These measurements apply to the angles, people and tasks in the recorded test. The [aggregate results](results.json) and [source record](source.json) contain the comparison numbers and its provenance.

## Sources

Daniel Andreas and colleagues released MyoKi v1, which supplied the original training data. [Dataset](https://doi.org/10.6084/m9.figshare.28696778.v1) · [Methods](https://doi.org/10.1038/s41597-025-05852-6) · [Published MyoKi model](https://github.com/eliminatenoise/NeuroTranslation/tree/5c064346f045170d56ed2420ab23d462a1b777fe/models/myoki-hand)

Dario Di Domenico and colleagues released Reach&Grasp v1.0 and documented the camera-derived angles. The two dataset records carry CC BY 4.0, which permits reuse with credit. [Dataset](https://doi.org/10.48557/L6OWMM) · [Methods](https://doi.org/10.1038/s41597-025-04552-5) · [Figure 6 angle mapping](https://github.com/DarioDiDomenico/SData_ReachGrasp/blob/main/code/Figure_6_8.m) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
