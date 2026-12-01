# Ankle-load forecasts in five reserved participants

## Simple

Readings from electrodes on the shin helped forecast a load sensor during a paced ankle task in five people whose recordings had been set aside. The model made smaller mistakes than a forecast based on the task's rhythm. It passed seven checks out of eight and fell short of the study’s full rule.

### What each sensor measured

A participant sat with their right foot strapped to an apparatus. They tried to lift the front of the foot while the apparatus held the ankle still. Small electrodes on the skin recorded electrical activity from the muscle at the front of the right shin. This is surface electromyography, or EMG. A separate sensor called a load cell recorded the load on the apparatus. Each person supplied two effort recordings with a target that rose and fell about once every 1.4 seconds, and two rest recordings with their eyes closed. The five people supplied 6,894 effort windows and 12,039 rest windows. [Maribor dataset and CC BY 4.0 licence](https://dk.um.si/IzpisGradiva.php?id=96398&lang=eng) · [Recording protocol](https://dk.um.si/Dokument.php?dn=&id=201723)

The model had already been fitted using ten different people. Its design was selected using four other participants. We used the same two fitted versions on all five people who had been set aside. For each prediction the model got a summary of 160 milliseconds of earlier muscle readings. We tried seven delays from 0 to 120 milliseconds in 20-millisecond steps. A delay of 120 milliseconds means the newest reading supplied to the model was already 120 milliseconds old when it made its forecast. [Earlier four-person comparison](../SIMPLE.md)

The target was the total of the next tenth of a second of load-cell readings, weighted by the short time represented by each reading. The readings keep their positive or negative signs when we add them. We saved and checked every forecast before opening the load readings from the five reserved participants.

### How the comparisons worked

We used four references. The median always predicted the typical load found in the fitting recordings. The first shuffle supplied the fitted model with a muscle history from the wrong time in the same person's trial. The second also shuffled the histories while fitting. Both shuffles kept the same delay. The clock forecast used how long the recording had been running and which trial it was. Its pattern repeats at the expected rhythm and at twice that rate. The pattern was fitted using the ten fitting people.

Mean absolute error measures how far the forecasts were from the readings, regardless of which way they missed. Each person and each delay counted equally. The model’s average errors were **20.87 and 20.68** in the two runs. An error here is in the stored load-reading units multiplied by seconds.

The table shows each reference's error and how much the model reduced it. The brackets show the middle 95% of the estimated reductions in the original error units. We estimated them by drawing five people at a time from the reserve group, allowing repeats, 4,000 times. We kept the two methods' errors paired for the people selected. For each check the model needed a reduction of at least 2% and an interval lying entirely above zero.

| Reference | Run 1 error | Run 1 gain and interval | Run 2 error | Run 2 gain and interval |
| --- | ---: | --- | ---: | --- |
| Typical load | 30.79 | 32.2% [−0.17, 20.00] · missed | 30.79 | 32.8% [0.51, 19.70] |
| Wrong time at prediction | 30.23 | 30.9% [8.02, 10.79] | 30.13 | 31.4% [8.14, 10.77] |
| Wrong time at fitting and prediction | 27.94 | 25.3% [2.58, 11.56] | 27.82 | 25.7% [2.93, 11.35] |
| Task clock | 24.64 | 15.3% [1.22, 5.80] | 24.64 | 16.1% [1.58, 6.20] |

The clock and both shuffles passed in both runs. The typical-load comparison missed the rule in run one because its interval included zero. The typical value gave a smaller error for one of the five people in both runs. At rest, none of the four electrode models passed the agreed checks, and there was no clock comparison. The tests of longer histories and models that process the readings in order missed their improvement rules.

We also swapped forecasts between moments in each person's own effort trial at roughly the same point in the expected rhythm. All 6,894 effort windows could be paired, with at most 39.1 milliseconds between their positions in the expected cycle. The swaps added 5.66 and 5.53 units of error. That gives evidence that earlier readings carried useful information about their own moment in the recording. The actual cue timing was unavailable as a separate measurement.

The experiment covers this particular seated task. Calibration would be needed to express the load in newtons or the turning force at the ankle in newton-metres. A separate live test would be needed to measure how fast the readings reach a device. [Aggregate reserve scores](results.json)
