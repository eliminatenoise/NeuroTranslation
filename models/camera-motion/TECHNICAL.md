# Movement 120 ms ahead · Technical

## Operate the viewer and game

In the marker viewer, choose a CMU recording, one of the 12 body points and a time. Choose **Human motion model** for the fitted forecast or **Stay at the last point** to reuse the current position. The close-up identifies the recording, marker and method. Adjust the projection by dragging the figure. Select **Reveal later position** to inspect the error. The three CMU examples are virtual image projections of measured marker sites. In NeuroSurge Full or Lite, press **C** and choose **Forecast a tracked point** in the idle live-camera recorder, or press **F** and enter **forecast a tracked point**. Select the body point and choose **Human motion model** or **Human motion with tracking feedback**. Press **Start camera** when ready. A local video and timestamped stills use the same input model. Changing the source or point, seeking within a recording or losing track of the point clears the comparison history.

For local use, extract the small ZIP and open an operating-system launcher with Node.js 18 or later. Run **node forecast.mjs** for the invented input, or **node forecast.mjs recording.json**. The full Research Edition needs Python 3.13, its pinned CPU libraries, four original publisher files including a 19.53 GB weight file, and at least 64 GiB available memory for the tested configuration. Its README lists the installation and inference commands. Linux launchers were exercised on this machine. Windows and macOS launchers are supplied.

## Reading the projected error

Select a marker on the figure or use the body point menu. To step through the recording, use the arrows beside the time slider. Positions are (x, y) in a 720 × 540 pixel image, right and down from the top left. The close-up joins five inputs with a solid line and draws the forecast as a ring. The cross marks the later position after you reveal it. Grid spacing in pixels changes with the extent of the visible points. **Fit recording** frames all input positions. Like pan and zoom, it leaves the image coordinates unchanged. Turning or tilting the projection changes the input and recomputes the forecast.

**Find largest error** selects the earliest maximum Euclidean distance between a forecast and the projected marker 120 ms later, over the 117 eligible times in one recording. It fixes the marker, projection and method. Later coordinates enter the comparison only. For CMU 80_02, the right wrist and the human motion model, choose **Reset view**. Select **Reveal later position** if the cross is hidden, then **Find largest error**. The maximum is 59.60 px at 3.37 s. The projected wrist moves up while the model predicts a downward movement. This example is separate from the external benchmark below.

## Model inputs and fitting

Five chronological 2D frames provide the tracked point, its neighbouring and opposite joints, and mean motion of the body sites visible in both frames. Each earlier displacement is divided by the last frame’s body radius and scaled by elapsed time. Dot products, vector magnitudes, observation flags, joint class and frame offset supply the temporal model. It predicts scalar coefficients on four motion vectors per token. Undoing the normalization yields an image-plane position. This construction preserves translation, uniform scale, rotation and reflection of the input geometry.

The compact temporal network has two 32-wide attention blocks, four heads per block, 17,988 trainable parameters and 120 coefficients from a regularized linear initialization. Parameters and browser weights retain 32-bit precision. CMU’s archive selection admitted 324 of 365 selected C3D files with sufficient identifiable sites and duration. CMU subject numbers can refer to the same person. Georgia supplied a second optical setup, with five training records, one tuning record and four source checks. Its fitting recordings supplied the left shoulder and both hips, knees and ankles. CMU supplied training examples for all 12 sites. The extended fit used 397,018 training examples including additional projected views of fitting recordings. The selected continuation added 13,000 updates to the first 4,000. Three more checks met the stopping rule. Camera projection and simulated tracking noise were training operations.

## External measurements and scoring

The external cohort was the previously analysed MoVi F benchmark. Both stationary PG cameras share a trigger with the optical system. The video frame rate was 30 Hz and the optical rate was 120 Hz. Visual3D marker-derived joint centres were interpolated in 3D at issue plus 120 ms and projected with the source calibrations. Gap flags, named activity intervals, in-image projections and common point/activity support in both views were required. Error was averaged within view, activity and point, across paired views, then across participants. All 1,928,340 candidate issue keys were forecast before this comparison opened its optical targets. The primary score used 1,294,480 comparisons, with 702,688 from PG1 and 591,792 from PG2.

| Method | Later position error | Movement error |
|---|---:|---:|
| Keep the last position | 11.14 px | 6.11 px |
| Continue the most recent speed | 13.69 px | 9.38 px |
| NeuroTranslate 0.0 attention | 10.70 px | 6.19 px |
| Earlier tracking-feedback blend | 10.52 px | 5.08 px |
| Human motion model | 11.64 px | 6.91 px |
| Human motion with tracking feedback | 10.45 px | 5.06 px |

Against the existing tracking-feedback blend, the new two-expert blend changed endpoint error by −0.067 px, participant-bootstrap 95% interval −0.090 to −0.043. It changed displacement error by −0.027 px, interval −0.057 to +0.003. Endpoint error improved for 67 of 86 people and displacement error for 55. The worst mean point regression on the two measures was +0.658 px. The blend exceeded the 0.5 px limit for an increase in error at any point, so the earlier default stayed in place. The standalone human model had 11.64 px endpoint and 6.91 px displacement error.

## Full recurrent model

The full 0.1 visual experiment started from the published expanded walking backbone, used new visual input and output layers, and trained 28,733,204 selected parameters for 24 updates on 192 source-fitting draws. Trainable BF16 tensors used FP32 master weights and optimizer moments. Three recurrent passes processed each input separately. The input layer used the camera features from the first 4,000 updates. On 224 matched view forecasts from 77 people, mean endpoint errors were 13.70 px for that compact starting model, 15.37 px with a fitted output on frozen native features, and 16.79 px after native adaptation. Movement errors were 8.55, 10.27 and 11.74 px. These figures apply to the matched subset. The larger table uses the full supported cohort.

The recorded evaluation tested projected marker-derived references. In a Linux browser test, a virtual camera supplied recorded exercise footage to both game editions. Physical webcam accuracy and performance on a new laboratory population remain unmeasured.

Of 100 selected CMU groups, 90 had usable recordings. The source split was 64 fitting, 17 tuning and nine check groups. Source identifiers may represent repeated people. Georgia used five fitting, one tuning and four source-check participants. The five camera frames need increasing times, with no gap above 240 ms. Supply 2D coordinates in MediaPipe Pose landmark order and use null for missing points. The selected point must be present in the last frame. The online blend fits a bounded mixing weight to already resolved tracker errors. Right-wrist movement error decreased by 1.22 px while left-ankle movement error rose by 0.66 px. The predeclared permitted maximum mean regression per point was 0.5 px.

## Numerical reproducibility

The full-model launcher fixes 64-byte alignment of each compact feature buffer and uses two CPU threads for the compact encoder and four for the native model. Reconstructing the original packed example rows recovered all 344 saved compact hidden states and the original prescoring forecasts. Relative to those forecasts, 53/344 single-window outputs changed by at least 0.002 px in one coordinate, with a maximum coordinate change of 3.09 px. Retrospective scoring of the fixed-alignment deployment on the same 224 supported view forecasts from 77 people yielded 16.78 px endpoint and 11.74 px displacement error. The earlier six figures remain the original prospective comparison.

[Interactive marker viewer](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/) · [Open NeuroSurge](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/) · [Download the small model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/camera-motion-viewer-20261212-r2/NeuroTranslate-Camera-Motion.zip) · [Research Edition](https://github.com/eliminatenoise/NeuroTranslation/releases/download/camera-motion-2026-11-29/NeuroTranslate-Camera-Research.zip)

[Carnegie Mellon Graphics Lab](https://mocap.cs.cmu.edu/faqs.php) · [Georgia Tech](https://doi.org/10.35090/gatech/70296) · [Georgia licence](https://creativecommons.org/licenses/by/4.0/) · [MoVi paper](https://doi.org/10.1371/journal.pone.0253157) · [MoVi archive](https://doi.org/10.5683/SP2/JRHDRN)
