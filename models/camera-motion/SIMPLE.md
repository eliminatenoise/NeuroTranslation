# Movement 120 ms ahead · Simple

Choose a shoulder, elbow, wrist, hip, knee or ankle. The model predicts where that point will appear in the image 120 milliseconds later, about one eighth of a second. It can follow either side of the body. The forecast appears as a ring. A later reading lets you see how far it missed.

## Use a recorded example

Open the marker viewer. Three short recordings come from Carnegie Mellon’s motion-capture lab. Small markers were attached to a person’s body and tracked in three dimensions. The viewer draws those recorded positions from a chosen angle. Each point represents a skin marker or the average of nearby markers. Select a body point and a recorded time, then choose **Reveal later position**. The cross marks where the projected point went. The distance between the centre of the ring and the cross is the error. The viewer measures it in pixels on the original 720 × 540 image.

Use **Turn left** or **Turn right** to see the same movement from another angle. The view stays fixed while the recording plays. Choose **Stay at the last point** to see how well you would do by assuming the point stayed still. All three examples use projected optical recordings. The separate video study below checks what happens when a camera tracker also has to find the body.

Start with **CMU 80_02**, **Right wrist** and **Human motion model**. Choose **Reset view**. If the later position is hidden, choose **Reveal later position**. Then select **Find largest error**. At 3.37 seconds the wrist moves up in the picture. The model expects it to move down. The forecast and the later point are 59.60 pixels apart. This is the largest miss for that wrist in this view of the recording. The table below reports averages from a separate study.

Check the name of the marker above the close-up. You can read the full recording and method names there even if a menu cuts them short. The close-up follows the marker over five pictures. The solid line ends in a dot at the current position. A dashed line runs to the forecast ring. If you choose **Stay at the last point**, the ring surrounds the current dot. Compare the ring with the cross. The close-up changes scale to keep those marks in view. The scale gives the width of one grid square in pixels on the original image.

Tap a marker to switch body points, or choose one from the menu. The first number beside each point says how far right it is from the left edge of the original picture. The second gives the distance down from the top. These distances can go past the edges of the picture. Choose **Fit recording** to bring all the markers into view. Pan or zoom to look closer. These controls leave the numbers alone. Drag up or down to tilt the view. Turning or tilting changes the picture the model uses.

Use the arrow buttons beside the time slider to step through the recording one frame at a time. To find the largest miss, the viewer compares all 117 times you can select. It keeps the earliest time if more than one has the same error. Choose another marker, method or angle to try a different comparison. The model uses only the five pictures up to the chosen time. The later reading tells you how well it did.

## Try your own movements

Open NeuroSurge Full or Lite. Press **C**. From the idle live-camera recorder, choose **Forecast a tracked point**. You can also press **F**, type **forecast a tracked point**, and press Enter. In the Movement mirror choose a body point. Choose **Human motion model** or **Human motion with tracking feedback** to try the new model. Choose **Start camera** when you are ready to use the camera. Opening the recorder or mirror leaves the camera off. For a file, choose **Recorded video** or **Timestamped stills** and follow the displayed controls. The camera tracker and the small model run locally.

**Human motion model** gives a forecast from the last five frames. **Human motion with tracking feedback** also watches how well earlier forecasts worked. It adjusts the share of the new model and the earlier blend using tracked points that have since become visible. A change of source, point or recording position starts a new history. If the point disappears, the game waits for usable frames. Keep enough of the person in view for the tracker to find nearby joints.

## How the model uses five pictures

If the camera moves closer, a wrist can travel more pixels even when the person makes the same movement. The model first measures how widely the visible body points are spread around their centre. It expresses each earlier movement as a fraction of this size. It looks at the chosen joint, a neighbouring joint, the matching joint on the other side, and the average movement of points it can see in both pictures. It measures the length of those movements and how closely their directions line up. Turning the image or changing its size keeps these relationships. At the end it puts the forecast back into the coordinates of the original image.

The small network has 17,988 adjustable numbers in two groups of calculations. Each group compares the five times through four parallel attention heads, with 32 numbers describing a time point. It starts with 120 simpler coefficients that already combine the earlier movements. Fitting adjusts how much to use each movement. A missing point carries a separate flag. This is why a missing ankle is different from an ankle that was seen to stay still.

We selected 365 Carnegie Mellon recordings from 100 numbered groups using their file lists. We could use 324 files from 90 groups. The other files were too short or lacked enough named body sites. Carnegie Mellon provided examples for all twelve points. The usable Georgia records covered the left shoulder and both hips, knees and ankles. Of the usable groups, 64 supplied training examples, 17 helped choose when to stop, and nine supplied a separate source check. Some group numbers can refer to the same person. At Georgia Tech we used five people for fitting, one to choose settings and four for a separate source check. The camera checks described below came from another lab.

During training we projected measured three-dimensional positions into imagined camera views. Some examples had added measurement noise or briefly missing points. The extended fit used 397,018 examples. After an initial 4,000 training updates, the best version came 13,000 further updates later. Three subsequent checks showed no substantial improvement. These extra views provide different ways of seeing recorded motion. They add no new participants.

## What the test measured

Two stationary cameras recorded 86 participants. The same 86 people had already been used in an earlier study of camera forecasts. A separate optical system tracked their movements in the same laboratory. Its measurements supplied a reference for twelve points on the body. We compared forecasts at the same times and gave each person equal weight. The study covered 1,294,480 forecasts with an optical reference shared by the compared methods.

Later position error includes any error the camera tracker made when it first found the person’s limb. Movement error asks how far, and in which direction, the limb moved from its own starting point. A forecast can track the change well and still finish a few pixels away because its starting point was already off.

| Method | Later position error | Movement error |
|---|---:|---:|
| Keep the last position | 11.14 px | 6.11 px |
| Continue the most recent speed | 13.69 px | 9.38 px |
| NeuroTranslate 0.0 attention | 10.70 px | 6.19 px |
| Earlier tracking-feedback blend | 10.52 px | 5.08 px |
| Human motion model | 11.64 px | 6.91 px |
| Human motion with tracking feedback | 10.45 px | 5.06 px |

Adding the human motion model to tracking feedback lowered average later-position error from 10.52 to 10.45 pixels. Movement error changed from 5.08 to 5.06 pixels. For the latter measure the uncertainty interval included no change. The combined method improved some points and made others worse. Right-wrist movement improved by about 1.22 pixels on average, while left-ankle movement worsened by about 0.66 pixels. The new methods are optional.

The results come from recorded camera views in one evaluation laboratory. Home-camera accuracy depends on the view, lighting, motion and whether the body point is visible. The output is a position in an image. Real-world distance, muscle force and nerve activity need their own measurements.

## How much confidence to place in the result

The two video cameras recorded 30 images per second. A separate system recorded optical measurements 120 times per second. After saving 1,928,340 possible forecasts, we checked which fell inside known movement intervals and had complete, in-view optical references. There were 702,688 supported comparisons from the first camera and 591,792 from the second. To prevent one person’s long recording from dominating, we averaged within each movement, body point and camera view before averaging across people.

We estimated uncertainty by resampling whole participants. For the change in later-position error, the estimate was −0.067 pixels and the 95% interval ran from −0.090 to −0.043 pixels. For the change in movement error, the estimate was −0.027 pixels and the interval ran from −0.057 to +0.003. Average later-position error improved for 67 of 86 people and movement error improved for 55. Negative means the new blend was closer. Zero means an equal average. Positive means it was farther away. The 0.658-pixel deterioration at the left ankle also exceeded the predeclared half-pixel limit for replacing the default.

## The larger research model

The large model used the first 4,000-update camera version to read the five poses. A new input layer passed that information into a previously published NeuroTranslate walking model, reusing its recurrent block. The block processed each history three times. The first comparison kept its internal weights fixed and fitted the output. The second adjusted 28,733,204 selected numbers over 24 updates, using 192 draws from the fitting recordings. For numbers stored in the shorter BF16 format, the optimizer kept a more precise FP32 master copy and running averages.

The full model was slower to run, so its separate test used 224 supported view forecasts from 77 people. On precisely those forecasts, the compact starting point, the larger model with fixed internal weights, and the larger model with adjusted weights missed the later position by 13.70, 15.37 and 16.79 pixels. Their movement errors were 8.55, 10.27 and 11.74 pixels. Both larger versions had a higher average error than their starting model. These six errors apply to the smaller comparison.

## Run the downloaded models

For the offline small model, install Node.js 18 or later, extract the ZIP and open its launcher. To try invented coordinates in a terminal, run **node forecast.mjs**. For another recording, run **node forecast.mjs recording.json**. Put five frames from the same camera in time order and give each time in seconds. Leave at most 240 milliseconds between neighbouring frames. Each frame has a list of body points in the order shown in the example file. Enter each visible point as a pair of image coordinates, and put **null** in the place of each missing point. The point you want to forecast must be visible in the fifth frame. The Research Edition is a separate download. Follow its README to install Python 3.13 and its pinned packages, and place the four original publisher files in the named base folder. The largest original weight file is 19.53 GB. Start with at least 64 GiB of available memory. The instructions describe the tested Linux system. Windows and macOS launchers are included. A physical webcam still needs testing in its intended setting.

## Checking the downloadable research model

A computer can round a calculation slightly differently depending on how numbers are arranged in memory. The large model amplified those small differences. We recovered all 344 original forecasts from the saved experiment. The download now gives each five-frame example the same arrangement in memory and uses two CPU threads to read it, then four to run the large model. This changed 53 of the 344 forecasts by at least 0.002 pixels in one coordinate. The largest change was 3.09 pixels. We checked the corrected download after the reference measurements had been examined. On the same 224 supported views, its later-position error was 16.78 pixels and its movement error was 11.74 pixels. The compact starting model still did better.

[Interactive marker viewer](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/) · [Open NeuroSurge](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/) · [Download the small model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/camera-motion-viewer-20261212-r2/NeuroTranslate-Camera-Motion.zip) · [Research Edition](https://github.com/eliminatenoise/NeuroTranslation/releases/download/camera-motion-2026-11-29/NeuroTranslate-Camera-Research.zip)

[Carnegie Mellon Graphics Lab](https://mocap.cs.cmu.edu/faqs.php) · [Georgia Tech](https://doi.org/10.35090/gatech/70296) · [Georgia licence](https://creativecommons.org/licenses/by/4.0/) · [MoVi paper](https://doi.org/10.1371/journal.pone.0253157) · [MoVi archive](https://doi.org/10.5683/SP2/JRHDRN)
