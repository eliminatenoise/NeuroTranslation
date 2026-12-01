# Simple

## Run the model locally

Extract the complete model ZIP into one folder and open a terminal there. The browser study runs without installing the model. For new predictions, use Python 3.13 in a fresh environment. The Linux and Windows CPU builds come from PyTorch’s CPU wheel index. The same index offers a native build for Apple silicon on macOS 14 or later. On Windows, py -3.13 can be used in place of python. We ran training and prediction on Linux.

~~~sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.14.1
python -m pip install -r requirements.txt
python predict.py --file example.npz --mode image
~~~

The last command uses four camera observations from the index-press example. The output gives an event probability, a total in newtons, and forty smaller force estimates that add up to the total. The launcher named for your operating system runs this same prediction. Try --mode pressure to use earlier pad readings, or --mode both to combine cameras and pad readings. The complete ZIP contains the image-processing weights. From a Git checkout, add --fetch-vision once to retrieve the verified original weights.

## Refit the attention model

Keep the numerical training ZIP intact. Use a new working folder for each fit. The first command below checks and downloads the matching data, fits the network and chooses its number of passes using development recordings. The second reads the newly fitted weights. A custom fit uses its own attention network.

~~~sh
python train.py --fetch --edition expanded --work new-fit --variant aligned-inherit --threads 3
python predict.py --file example.npz --edition expanded --fit-dir new-fit/model/fits/aligned-inherit
~~~

To use the data ZIP you already downloaded, replace --fetch with --data PATH/NeuroTranslate-Pressure-Pad-Training.zip. The earlier four-image comparison is called strict in the commands. Both editions enforce the same four-image window. Use --method aligned-linear-motion-time with --mode image to try the simpler movement-and-time comparison. See [Input fields](INPUTS.md) for the clock, pad corners and sensor units.

## Choose a time ahead

A camera forecast that works for the next third of a second can fail one second ahead. On familiar actions at a new camera position, the image model’s ordering score changed from 87.5% to 46.4%. Motion and elapsed time alone scored 66.2% at the longer delay. The time selector lets you inspect both forecasts from the very same hand picture.

## Use the recorded hand

Choose an action and one of its two camera views. The picture shows what the hand looked like at the selected time. Move the time slider to see another moment. Pick one third of a second or one second ahead. The model gives the chance that the later load will reach one newton and its estimate of the load in newtons (N). A very light touch can stay below one newton.

Choose Reveal later measurement to see what the pad recorded at that future time. Try a different camera view of the same press. The photograph and camera-based estimate can change because each camera saw the hand from a different direction. The later sensor reading is shared by both views.

The forty tiles show where the hand loaded the surface. Within each tile, the force divided by its area gives the average pressure. Pressure is shown in kilopascals (kPa). Both maps use the same colours, ending at 12 kPa. Open the numerical values for pressures above that colour range. The four camera positions in the 3D diagram come from the original calibration. The cones indicate viewing direction. Drag or use the arrow keys to turn the layout, or download it.

The pad has 105 rows and 185 columns of tiny sensors. Their centres are 1.25 mm apart. The display groups those readings into five rows and eight columns, which gives the forty tiles. The pad reports raw counts. Add the counts in an area and divide by 1,736 to get its force in newtons.

## Practise a virtual touch

In either NeuroSurge edition, press F. Type “touch a screen target” or choose the button with that name. You can also open Follow an image point in the C panel and enable Virtual target. Choose Start camera or select a local video and press Play video. Select a distinct spot outside the ring. You may use a fingertip, another visible body part or a visible object. The same point-tracking test applies to each.

Move the spot into the ring and keep it there for at least 150 milliseconds. A hit changes the ring colour and increases the count. Move clearly outside to begin another attempt. Losing the spot, changing source or interrupting the video breaks the attempt. A saved trace can be replayed without adding hits. This measures entry into an area of the screen. In the pressure study, a physical pad supplied a separate measurement. Press F and choose Compare pad pressure to open that study.

## What the model receives

The camera takes four pictures, each one third of a second after the previous one. Together they span one second. The model can use colour, local detail and changes visible between those four pictures. The first picture has no earlier picture inside the window, so the change attached to it is set to a fixed value. In testing, replacing the picture just before the window left all the strict predictions unchanged.

One image representation uses the outline of the pad to line it up across views. Another uses the rectangular crop surrounding the pad. A previously trained image network called DINOv2-Small describes the whole image and forty smaller areas. Each movement predictor has 70,947 adjustable numbers. Two attention blocks can run more than once to process the observed sequence. The model also has settings for earlier pad readings alone or for images together with those readings.

Repeating the last measured load supplies a simple comparison. The motion-and-time model uses how much the image changes and how long the recording has been running. Another comparison gives a higher score when the image is more still. These methods can give different answers on a hand moving towards a surface, holding still or coming off it.

DINOv2-Small was trained earlier to describe images. Its 22,056,576 learned numbers stay fixed during this study. The fitting recordings determine 20 numbers that describe each region of the pad. Another 16 describe the whole image. The model also uses colour and changes between pictures.

Each of the four forecasting networks has 70,947 adjustable numbers. We used 32-bit precision. One network starts with weights from an earlier model and uses the pad outline to line up the pictures. Another starts with fresh weights. The version that uses a rectangular crop keeps the earlier starting weights. A fourth uses the last picture alone to test what the earlier pictures add.

The camera-only model can estimate the current load and forecast one third of a second and one second ahead. The model using earlier pad readings and the model with both inputs give those two future forecasts.

## Who and what was tested

PressureVision supplied 36 people. Twenty-four provided fitting examples, six helped choose the settings, and six were reserved for the final test. The wider fit used 288 physical recordings for learning and 142 for choosing settings. Two other named development recordings were absent. An earlier strict fit used 93 and 47 recordings from the same groups of people. The final choice used development readings alone.

The official test contained 144 recordings of familiar actions and 24 recordings of drawing and pinch-to-zoom. Those two actions were held out from learning. Each of these 168 physical recordings had two views in the comparison. One came from a camera position used with other people in training. Camera 3 was kept out of training and development entirely. Two cameras watching one hand see the same physical press.

A separate collection called EgoPressure supplied 126 palm trials from 21 people. We used a camera worn on the head and a fixed camera. Each source frame number and the camera pose place the pressure pad in the corresponding image. An earlier experiment used index-finger recordings from these same people. The palm recordings are distinct. All fitting in the present experiment used PressureVision.

The development recordings helped choose how many passes each network made through the same four samples and how much weight to give each forecast when combining them. The first test was the ranking score one third of a second ahead. Force error broke ties and helped compare the smaller and wider fits. In the ranking score, average recordings within each hand, then hands within each person, then people. Each person gets the same weight in the final average.

## Ordering upcoming loads

For each recording with both kinds of reading, compare a moment followed by at least one newton with a moment followed by less. A correct ordering gives the higher model score to the first moment. Scores are averaged first across recordings for each hand, then across the two hands for each person, then across people. A score of 50% is the chance ordering for such a pair. A recording entirely above or below the threshold still contributes to force error, but cannot supply this pair.

On familiar actions at the reserved camera angle the camera model scored 87.5% one third of a second ahead. The range from resampling the six test people was 85.1% to 89.6%. Earlier image motion and time alone scored 67.9%. The average advantage was 19.5 percentage points, with a 95% range of 14.5 to 24.0. Our original comparison gave higher scores simply to stiller images. It scored 39.2%. The appearance model gained 48.3 points over this rule, with a 95% range of 42.9 to 54.1.

The result depended on the action and the time ahead. For the new drawing and pinch-to-zoom actions, the camera ranked loads 5.2 percentage points better than motion and time, with a range from 3.6 points worse to 13.1 better. At one second on familiar actions, the camera ranking dropped below chance. On the separate head-camera palm test it dropped from 76.5% at one third of a second to 26.3% at one second. Its settings had been chosen for the shorter forecast.

We also used four ranges of image change, from small to large. Within each recording, we compared moments in the same range. On the shorter forecast the camera scored 87.3% in the reserved view of familiar actions and 85.1% on the external head-camera trials. This comparison uses a different set of pairs. It checks whether the image adds information when gross movement looks similar.

The reported ranges come from 10,000 draws from the people in each test group. Each draw can include the same person more than once. The researchers recalculate the result for each draw to see how much it depends on which people are included.

## Force, position and more data

The load columns give the average distance between an estimate and the measured force, in newtons. Smaller values mean a closer estimate. To locate the load on the pad, we also compared the centre of the predicted distribution with the centre measured across the original sensing cells. The distance is in millimetres. The camera estimate has a centre on all 2,826 familiar-task moments at or above one newton. Repeating the earlier pad reading gives a centre on 2,691 of them. A direct comparison of these positions uses those same 2,691 moments for both methods.

In the familiar actions at the reserved camera angle, combining the images and earlier pad readings produced 1.76 N of error, compared with 2.34 N for repeating the last sensor value. In the new drawing and pinch-to-zoom tasks the corresponding errors were 1.06 N and 0.65 N. The camera-only error on the external head-camera recordings was 7.66 N. Predicting the same force every time, using a value from the training recordings, gave 7.28 N of error. A good ordering of light and heavy moments can coexist with a poor estimate of the amount of force.

Using more recordings helped some comparisons more than others. The wider fit improved the external head-camera ordering by 6.0 percentage points, with a 95% range of 3.3 to 8.9. On the fixed camera in those same trials it scored 1.7 points lower, with a range from 3.4 points lower to 0.2 higher. On the reserved PressureVision camera the gain was 1.2 points, with a range from 0.9 lower to 2.8 higher. These are changes in the amount of training and development data from the same participants. Individual muscle force, a diagnosis and transfer of a skill to a person each require their own measurements.

## Ranking future pad readings

The table counts a recording for ranking when the pad measured at least one load below 1 N and one at or above 1 N, each with a usable forecast at that delay. Those recordings let us compare how the model orders the two kinds of reading. Force error uses all usable recordings.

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
