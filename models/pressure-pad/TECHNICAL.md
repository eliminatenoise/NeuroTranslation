# Technical

## Prediction and refitting

Use Python 3.13. CPU wheels for Linux, Windows and Apple silicon macOS 14+ are available from PyTorch’s CPU index. Native execution was verified on Linux. From the extracted complete model run the commands below.

~~~sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.14.1
python -m pip install -r requirements.txt
python predict.py --file example.npz --mode image
python train.py --fetch --edition expanded --work new-fit --variant aligned-inherit --threads 3
python predict.py --file example.npz --edition expanded --fit-dir new-fit/model/fits/aligned-inherit
~~~

The platform launcher runs the supplied case. Use --fetch-vision to obtain the fixed image backbone from a Git checkout or set NEUROTRANSLATE_VISION_DIR to the verified bundle directory. Use --data PATH/NeuroTranslate-Pressure-Pad-Training.zip in place of --fetch for a local refit. The trainer checks the distribution hash. Each fit needs a fresh output directory. Both strict and expanded are fixed four-frame networks. A custom fit loads its own attention weights and matching input projection. The released blend and the explicit aligned-linear-motion-time comparison are also available. [Input fields](INPUTS.md) define the calendar-free elapsed times, order of calibration corners, original force units and array layout.

## Forecast interval

At the reserved camera, familiar-action image AUC fell from 0.875 at +1 frame to 0.464 at +3 frames (3 Hz acquisition). Motion and elapsed time scored 0.662 at the longer horizon. The selected model and control can be inspected on both horizons in the viewer.

## Controls and physical reference

F → Compare pad pressure opens a measured index press, palm press or pinch-to-zoom. Switch between the assigned familiar camera and camera 3 at the same issue time. The true later load and pressure map remain attached to the physical trial. The display aggregates a 105×185 Sensel grid into 5×8 regions and divides each regional load by its area (1.25 mm cell pitch). The colour scale saturates at 12 kPa. Numerical values, both calibrated views and a rotatable glTF camera layout are available.

F → Touch a screen target enables an optional C-panel task. A live or local-video point must be observed outside the ring and then inside for 150 ms. Loss, seeking or a discontinuity resets the attempt. Leaving the outer boundary rearms it. Numeric replay does not add a hit. Calibration and pressure data in the recorded study are independent of the personal point tracker.

## Model and measurement

Four samples at 3 Hz span one second. Fixing the first token’s change feature prevents it from depending on the image preceding the window. Both cohort sizes use this strict history for linear controls and recurrent models. DINOv2-Small is frozen at 22,056,576 parameters. Pad-aligned and bounding-box images yield colour and change statistics, twenty fitting-only regional components and sixteen global components. Four 70,947-parameter FP32 networks compare transferred and fresh temporal blocks, alignment, static appearance and observed history. Development chooses recurrence and convex mixtures for each input mode.

The outputs are an event probability for total force ≥1 N, expected total normal load and forty regional normal loads. The regions sum to the total. Separate image-only current estimates and forecasts at +1 and +3 native frames correspond to the current observation, one third of a second and one second. Elapsed-pad and fused routes report future horizons. Pad counts convert to N by division by 1,736. The two sources supply their own calibration geometry. No hand-pose annotation or future pressure value enters an image-only history.

## Splits and statistical unit

PressureVision contributes 24 fitting, six development and six test participants. The smaller strict fit uses 93/47 fitting/development recordings and the expanded fit 288/142 from the same people. Two other planned development records were absent. The test has 144 familiar-action and 24 novel drawing/pinch-to-zoom physical recordings. Each pairs a previously used camera position with camera 3, unseen during training and development. A separate comparison covers 126 EgoPressure palm trials from 21 participants, using head and fixed camera 2 views. Prior index trials from the same cohort are distinct. EgoPressure is evaluation-only.

The primary outcome ranks future readings above or equal to 1 N against lower readings. Compute area under the receiver operating characteristic curve (AUC) per mixed recording, then average recordings within a hand, hands within each participant and finally participants. Bootstrap intervals resample participants 10,000 times. Force errors also include single-class recordings. Motion matching forms four image-change quantile groups per recording and counts positive–negative pairs within the same group. The rank cutoffs use movement only. Current images, actual pad values and future measurements are time-matched by the source clock or frame number.

## Results and limits

At +1 frame on familiar actions through reserved camera 3, image AUC was 0.875 (95% participant interval 0.851–0.896). Raw stillness scored 0.392, giving a paired model gain of 0.483 (0.429–0.541). Learned motion plus elapsed time scored 0.679. The paired gain over motion and time was 0.195 (0.145–0.240). On unseen actions it was 0.052 (−0.036 to 0.131). Within motion-matched pairs AUC was 0.873 on the primary comparison and 0.851 on the external head-camera trials. These conditional comparisons have different pair support.

The fused model reduced familiar-task total force error to 1.76 N from 2.34 N for sensor persistence. On the novel actions its error rose to 1.06 N versus 0.65 N for persistence. External head-camera-only error was 7.66 N against 7.28 N for a constant derived from fitting data. Spatial centre error uses positive predicted mass at a measured force ≥1 N and the source’s 1.25 mm pitch. The familiar reserved-camera comparison has 2,826 measured contact frames for the selected image centre. Pairing a pressure model with persistence gives 2,691 shared positive-mass windows. Ranking, force calibration and localisation are distinct outcomes.

At +3 frames, the camera ranking fell to 0.464 on the familiar-action reserved camera and 0.263 on the external head camera. All model choices used +1-frame development AUC, with force error used for tie and edition comparisons. The expanded-minus-smaller +1-frame AUC difference was 0.012 (−0.009 to 0.028) on the primary camera, 0.060 (0.033–0.089) on the separate head camera and −0.017 (−0.034 to 0.002) on the separate fixed camera. The primary and external cohorts contain six and 21 independent people respectively. Both instruments measure normal surface loading. Personal contact force, muscle tension and retained biological learning would need distinct references.

## Ranking future pad readings

The ranking count is the number of recordings with at least one usable forecast in each measured force class at that delay. The classes are below 1 N and at or above 1 N. Force-error estimates include usable recordings with either or both classes.

| Recording group | Time ahead | Recordings used for ranking | Pad readings | At least 1 N | Camera | Motion and time |
| --- | --- | --- | --- | --- | --- | --- |
| Familiar actions, reserved camera | ⅓ s | 108 | 6,832 | 2,826 | 87.5% | 67.9% |
| Familiar actions, reserved camera | 1 s | 108 | 6,544 | 2,826 | 46.4% | 66.2% |
| Same presses, familiar camera positions | ⅓ s | 108 | 6,832 | 2,826 | 88.3% | 68.5% |
| Same presses, familiar camera positions | 1 s | 108 | 6,544 | 2,826 | 45.9% | 66.4% |
| Drawing and pinch-zoom, reserved camera | ⅓ s | 23 | 2,589 | 838 | 72.2% | 67.0% |
| Drawing and pinch-zoom, reserved camera | 1 s | 23 | 2,541 | 837 | 55.7% | 56.4% |
| Separate palm study, head camera | ⅓ s | 84 | 3,531 | 1,259 | 76.5% | 65.1% |
| Separate palm study, head camera | 1 s | 84 | 3,279 | 1,166 | 26.3% | 64.8% |
| Same palm trials, fixed camera | ⅓ s | 84 | 3,531 | 1,259 | 74.8% | 63.0% |
| Same palm trials, fixed camera | 1 s | 84 | 3,279 | 1,166 | 25.1% | 59.3% |

## Force and position at one third of a second

| Recording group | Camera error (N) | Last reading (N) | Camera and pad error (N) | Centre error (mm) |
| --- | --- | --- | --- | --- |
| Familiar actions, reserved camera | 3.44 | 2.34 | 1.76 | 36.1 |
| Same presses, familiar camera positions | 3.48 | 2.34 | 1.76 | 25.3 |
| Drawing and pinch-zoom, reserved camera | 1.02 | 0.65 | 1.06 | 41.3 |
| Separate palm study, head camera | 7.66 | 6.51 | 5.38 | 32.0 |
| Same palm trials, fixed camera | 7.69 | 6.51 | 5.18 | 31.1 |

[Open the study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/pressure-pad/) · [Complete model ZIP](https://github.com/eliminatenoise/NeuroTranslation/releases/download/pressure-pad-2026-11-30/NeuroTranslate-Pressure-Pad.zip) · [Training data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/pressure-pad-2026-11-30/NeuroTranslate-Pressure-Pad-Training.zip) · [Sources](NOTICE.md)
