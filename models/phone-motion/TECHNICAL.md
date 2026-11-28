# Phone-to-marker forecast

## Measurement and timing

The outcome is vertical knee-marker displacement in millimetres, computed as later marker height minus height at issue. The horizon is four 30 Hz frames, or 133.33 ms. Front and side phone tracks are separate 2D inputs. The optical TRC files supply 3D marker positions in metres, converted to millimetres. Before TRC export, the study authors smoothed marker trajectories with a fourth-order 6 Hz Butterworth filter and filled gaps of up to ten consecutive 120 Hz frames by linear interpolation. Longer gaps stayed missing. Our resampling uses adjacent finite exported positions. No per-position flag distinguishes the authors’ filled values. The scored outcome is the displacement in this processed optical reference. A terminal treadmill file contains 14,454 numbered frames against 14,461 declared. Its last seven source frames remain missing. [Study by Guo and colleagues](https://doi.org/10.1038/s41597-026-07862-4) · [Recording archive](https://doi.org/10.5281/zenodo.18399031)

The split assigned all views from each participant together, with 12 people for fitting, four for selection and five for testing. There are 99 optical trials and 294 phone files across seven activities. All 393 uncompressed recordings in dataset versions 2 and 3 have identical SHA-256 hashes under their corresponding participant, activity and view.

Estimate optical-minus-phone lag over ±150 phone frames. Average position and three-frame-increment correlations by bilateral region for shoulders, elbows, wrists, anterior pelvic markers and ankles. Require evidence from two or more regions per candidate. In both 6–16 s and 18–28 s windows require a peak of at least 0.65, a margin of 0.03 over competitors more than six frames away and agreement within two frames. In the 30–40 s window, check the knees independently at the estimated lag. Require correlation of at least 0.65, a local optimum within two frames and a gap of at most 0.05 from the global maximum. Across all splits, none of 198 different-person, same-activity comparisons passed. Adding nine frames to the optical clock changed the estimate by nine in all 46 admitted views.

Estimate the vertical millimetres-per-pixel slope separately for each knee from the first two calibration windows. Score from 47 s. The central camera position is delayed ten frames. Retained coordinates need confidence above 0.8 and contiguous observations around the archive’s centred smoothing window. Past phase matching searches 20–240 frames back and averages up to five separated matches. This experiment uses filtered landmarks and an early optical calibration.

## Models and results

The compact network takes eight 64-value time steps. Two 48-wide attention blocks with four heads combine four physical forecasts and a learned residual. The selected checkpoint updated 3,749 of 41,765 parameters, with the lowest development error after 480 updates. The previously trained shared attention blocks and normalization were fixed. An independently initialized camera-only network and an updated shared network saw the same sampled training rows.

The full publisher Research Edition tested one, three, five and seven recurrent passes. Three was selected. Its physical readout combines prior information from the first available forecast in each 16-second block with current camera features. The native update fit used FP32 optimizer masters and moments where the original forward weights used BF16. Four updates gave the selected checkpoint out of 16 performed. It changed 17,522,883 values in the selected weights, including the new camera projection. The live game camera uses a separate 120 ms image-position forecast.

Each method issued 34,938 forecasts across 13 of 48 test views. There were 34,828 scoreable knee displacements from five people. Compute absolute error within knee, then average across knees, views, activities and participants in that order. The person-paired difference between shared attention and no movement was −12.93 mm. The exact two-sided sign-flip p was 0.0625. Against earlier repetition it was −0.19 mm, with a participant-bootstrap 95% interval of −1.58 to +0.92 mm and p = 0.8125. Across 34,808 common observations, shifting the estimated lag by one frame reversed the ranking in one direction. This cohort does not establish superiority over phase matching or equivalence with a live camera.

| Method | Mean absolute error |
| --- | ---: |
| No movement | 32.21 mm |
| Continue recent speed | 51.69 mm |
| Fit recent motion | 34.66 mm |
| Match an earlier repetition | 19.46 mm |
| Keep shared attention weights | 19.28 mm |
| Update shared attention weights | 19.34 mm |
| Train camera attention from scratch | 19.60 mm |
| Low-cost episode summary | 20.00 mm |
| Current motion without episode information | 19.55 mm |
| Research Edition, earlier recurrent weights | 19.79 mm |
| Research Edition, further readout training only | 19.79 mm |
| Research Edition, updated recurrent weights | 19.78 mm |

## Software

Start the offline viewer with the supplied desktop launcher, or use F in either game edition and enter `compare knee movement`. The stage guide’s Movement model section opens the same comparison. Choose a method and knee, then reveal the later height. Reference bones are separate atlas surfaces oriented between skin landmarks. Only vertical displacement is forecast, judged against the processed optical reference. An opt-in live webcam uses the game’s separate C interface.

With Python 3.11 or later, install `requirements.txt` from the model folder. Run `python predict.py --input example.json`. A saved browser input contains eight feature rows, sixteen calibrated differences, phase-match values and the earlier native context. The ONNX graph accepts FP32 tensors named `camera_history` and `physical_forecasts` with shapes [batch, 8, 64] and [batch, 4].

For source-format files run `python predict.py --phone-csv phone.csv --calibration-trc markers.trc --view side --knee left --save-input knee.json`. The phone file uses frame, person, keypoint, x, y and confidence columns from filtered 30 Hz YOLO tracks. A TRC supplies the matching initial optical marker sequence. Use an unoccupied path for the saved file.

For the compact fit run `python prepare_training.py --camera-zip 03_markerless_data.zip --marker-zip 02_marker_based_data.zip --out prepared`. Then run `python train.py --fit prepared/fit.npz --validation prepared/development.npz --out my-fit`. Use the new weights with `python predict.py --input example.json --weights my-fit/camera.safetensors`. The Windows, macOS and Linux launchers open the browser viewer. To repeat the held-person comparison from the source archives, run `python evaluate.py --camera-zip 03_markerless_data.zip --marker-zip 02_marker_based_data.zip --out evaluation`. It writes the forecast table and participant-weighted scores in separate files. Use a fresh output folder each time. The study’s reported test scores apply to the published weights, selected before those participants were scored.

To run the Research Edition, extract the camera recurrent extension and the earlier joint Research Edition. Obtain the full publisher base separately. From the model folder run `python research_knee.py --input example.json --joint JOINT_FOLDER --base PUBLISHER_FOLDER --extension EXTENSION_FOLDER`. Those three names stand for the extracted locations on your computer. Add `--earlier-weights` for the matched pre-update model. [Original Research Edition](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

For a further native update run `python train_camera_research.py --examples training-example.json --joint JOINT_FOLDER --base PUBLISHER_FOLDER --extension EXTENSION_FOLDER --out next-fit --steps 1`. Each example must include an earlier camera context, current features and a measured vertical displacement. Use `next-fit` as the extension for prediction. To resume the optimizer, use the same examples, `--extension next-fit` and a new output folder. The supplied examples come from fitting participants. A successful update verifies the training path. Improvement on other people needs a separate test.
