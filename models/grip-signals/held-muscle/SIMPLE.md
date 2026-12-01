# Forecasting a muscle signal during a grip

During each grip, an electrode on the skin picked up electricity from a nearby muscle. At 1.20 seconds after the go light we gave the models the readings so far. They each estimated the size of the signal at 1.40 seconds. We compared every estimate with the electrode at that later time. The study measures electrical activity. Measuring how hard the fingers squeeze would require a force measurement.

We tested 1,302 grips from seven people who were left out of this grip model’s training. Four people contributed 420 trials in the Grasping Box study. Three contributed 882 trials in the WAY study. The two experiments used different electrodes. Each person contributed only the muscles their experiment recorded and that had usable signals. The comparison covered 8,400 measurements.

The lowest average error came from **linear model, muscle only** at 0.2962. Holding the last muscle reading gave 0.3096. The compact model gave 0.3335. The large model with updated internal weights gave 0.3288. Lower is better. The score compresses the largest signals so that a few strong grips have less influence. The same score difference can correspond to different changes in the original signal size.

| Method | Mean error | Grasping Box | WAY |
|---|---:|---:|---:|
| Linear model, muscle only | 0.2962 | 0.3517 | 0.2406 |
| Last reading and linear model, blended | 0.2983 | 0.3590 | 0.2375 |
| Last muscle reading | 0.3096 | 0.3740 | 0.2453 |
| Linear model, matched sensors | 0.3158 | 0.3868 | 0.2447 |
| Research model, recurrent update | 0.3288 | 0.3723 | 0.2853 |
| Research model, output fit | 0.3305 | 0.3702 | 0.2907 |
| Compact attention model | 0.3335 | 0.3688 | 0.2983 |
| Average for this time after the cue | 0.4659 | 0.5562 | 0.3756 |

![Error differences for each of the seven people](person-errors.png)

The linear model adds weighted contributions from earlier signals. The compact model learns which earlier observations to emphasize. The large model processes the same sequence several times. In the output-fit version, only the last calculation learned this grip task. The recurrent update also changed weights inside the large model. The blend first compresses the values with a logarithm. It combines three parts of the last reading with one part from a linear model using both scalp and muscle signals in Grasping Box and also movement in WAY. The muscle-only linear row uses a different set of inputs. The viewer converts the result back to multiples of the resting signal. We chose those proportions using a different group of three people.

The updated large model had less error than the compact model for 2 of the seven people. For a sense of uncertainty, we resampled people within each experiment and recalculated the difference. The middle 95% of those differences ran from -0.0161 to +0.0030. The blend improved on the last reading for 7 of seven people. In Grasping Box, the muscle-only linear forecast had the lowest error. In WAY, the blend had the lowest error. Seven people give limited evidence about how a new person will respond. These two studies have also appeared in earlier project evaluations.

In the viewer, choose a grip and a muscle. Under Show on the arm, choose Research model to jump to 1.20 seconds. Six forecasts are shown together below the electrical recordings. Show recording at 1.40 s reveals what happened. Each replay illustrates one trial. The table above uses all 1,302. [Open the recordings](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grips/) · [Technical methods](TECHNICAL.md) · [Data and licences](../NOTICE.md)

## Check the numbers yourself

In the downloaded viewer, open a terminal in the model/held-muscle folder. Install NumPy with `python -m pip install numpy`. Run `python score.py --difference recurrent compact`, then `python score.py --difference development_blend persistence_with_clock_fallback`. The program reads the saved forecasts and measured signals. A negative difference means the first method made a smaller average error. For the recurrent update compared with compact, the average difference was -0.0047. Its middle 95% range of -0.0161 to +0.0030 includes zero, so these seven people support either a small improvement or a small loss. For the blend compared with the last reading, the average difference was -0.0114, with a range from -0.0175 to -0.0053. Both ends favour the blend for this test.

The models had eight earlier readings covering 0.40 seconds through 1.20 seconds. To score each forecast, we measured the signal in the 50 milliseconds ending at 1.40 seconds. We averaged errors for each muscle first, gave each person equal weight within their laboratory, and gave each laboratory half of the overall score. We drew 20,000 groups of people within those laboratories to obtain the ranges above. All 8,400 measurements had a recent reading, so the carry-forward method could use it every time.

The three people used to choose the blend supplied 36 separate trials. We tried 35 ways of dividing the weight in quarters between the last reading, the linear model, the compact model and the recurrent update. Leaving out one of the three people changed which mixture was selected. Of the 1,302 test trials, 126 had already appeared in an earlier comparison of different model weights. The other 1,176 came from the same seven people. Add `--subset previous-126` or `--subset additional-1176` to either scoring command to see the groups separately. With Matplotlib installed, `python plot.py` redraws the figure for all seven people.
