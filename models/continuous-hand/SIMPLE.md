# Finger movement and pressing force · Simple

[Open the hand study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/untimed-hand/) · [Sources](NOTICE.md)

## Run the model on your computer

Install Python 3.13 and open a terminal in the extracted compact model folder. In a Python environment, run `python -m pip install -r requirements.txt`. Open the **Run on Linux**, **Run on macOS** or **Run on Windows** launcher. You can also run `python forecast.py`. It prints the expected changes from a short invented recording. Use `python forecast.py --task force` for the pressing example. Neither example comes from a volunteer.

For your own data, save one recording as a NumPy NPZ file. Use one row for each consecutive 50 ms interval. The array named `values` contains twelve angles for movement or six calibrated levels for force. The finger order is index, middle, ring and little, with base, middle and tip for each finger. Optional `muscle` has the root mean square of up to sixteen forearm channels in each bin. Optional `inertial` contains the mean acceleration for each group of three axes. Choose a method and inputs with `--method` and `--mode`. An unavailable reading can be stored as NaN. If you supply an endpoint for each row, it must be finite and evenly spaced. Split the recording wherever its clock skips a bin. Without these timestamps, the program assumes each row follows the one before it by 50 ms. Keep separate recordings in separate files so that an outcome from one person cannot change the next person's first guess.

To predict using the first fifteen observations, run `python forecast.py --input recording.npz --through-bin 14 --output issued.npz`. Indices begin at zero. Forecasts are scheduled at 9, 14, 19 and every fifth bin after that. The output includes the issue times, times ahead, joint or sensor names, and changes. With an adaptive blend it also records the four weights and the number of earlier answers. A forecast at the end of your file can be saved even if the answer has yet to arrive.

## Open one volunteer’s recording before training

Run `python train.py prepare --db 2 --participant 5 --cache DATA --fetch` to download one person's original and calibration archives, verify their fingerprints and create 20 Hz records. To try the individual pressing exercise, run `python forecast.py --input DATA/streams/2/05-3.npz --task force --mode all --through-bin 29`. You can also supply existing original archives with `--archive-root DIRECTORY`, arranged as named in training/source/sources.json. The program keeps user-provided archives. Add `--keep-downloads` if you want to keep its fresh raw downloads.

To reproduce the full fit, first run `python train.py prepare --cache DATA --fetch` for all 77 participants. The network transfer is tens of gigabytes. Data are prepared one participant at a time. Then run `python train.py fit --cache DATA --variant inherited`. To use the weights you just trained, run `python forecast.py --method attention --refit training/model/fits/inherited`. The development selection in that folder chooses the number of passes. The published blend was selected for the published weights. A different fit needs its own development comparison before adaptive weights can be used with it.

## Read a forecast

Choose Hand postures or Object grasps, then move the slider to a moment in that recording. Each excerpt lasts 22 seconds and comes from the same volunteer. The clock shows when the forecast was issued. The hand on the left shows where the model expects the fingers to be. The hand on the right starts at their recorded position when the forecast was issued. The browser uses only readings up to the selected time to predict how the fingers will bend. Choose how far ahead to look, then select Reveal the later glove reading. The last column shows how many degrees each guess missed by. Drag a hand to rotate the reference bones. The thumb and wrist stay at their reference positions.

The glove recorded the base, middle and tip joints of the index, middle, ring and little fingers. Choose Four middle finger joints to hide the other eight joints from the model. The table always shows the same four joints, so you can compare the two input choices directly. In NeuroSurge, play either the forecast or the measured movement on the virtual right hand. Opening the study again restores your choices and hides the answer.

## Follow the measurement back to the model

A bend becomes numbers the program can use. That is representation. Which joint moved, when it moved and which instrument recorded it supply the context. The later glove reading grounds the prediction by letting you check how far it missed.

Every quarter of a second the model makes a new prediction, including when the person rests. Four guesses are available. The first keeps the finger where it is. The second carries the recent movement forward at a reduced speed. A linear model learns a weighted sum of earlier readings. An attention model learns which parts of the recent history deserve more weight.

The fixed blend combines these guesses in proportions chosen beforehand. The adaptive blend can change the proportions after seeing how earlier guesses turned out. At the start of an excerpt it has no personal comparisons. Watch the count as you move the slider. A prediction made 600 milliseconds ahead has to wait longer for its answer than one made 100 milliseconds ahead. The person in the recording gets no cues from this program.

## Check pressing force

Choose Pressing force under Recording type. These volunteers pressed against six sensors in a separate exercise. Each sensor had a reading at rest and a reference reading at maximum effort. Ten points means a tenth of the distance between those readings. The platform measured the load reaching a sensor. Estimating the pull of one muscle would need other evidence.

Choose a pressing task, a requested time from the cue and a forecast. The program takes the first scheduled forecast at or after that requested time. In these recordings the extra wait was between 0 and 200 milliseconds. The later measurement comes exactly 300 milliseconds after the actual forecast. Reveal measured force to see the average later reading for each sensor. The model made a separate forecast for each person using their own history. Each display entry averages repetitions within a person, then gives each of the 14 people equal weight. Feeding the displayed averages back into a model would be a different calculation. The source has no simultaneous glove angle for this exercise.

## Results on people reserved for testing

The three collections contained 77 participant records. The identifying codes are local to each collection, so a person cannot be linked across collections from those codes alone. Within the new collection of 40, 20 people supplied examples to fit the models, six helped choose settings and 14 supplied the final test. The older collections were used before. The 45,270-parameter attention model went through its short history twice. Its predictions cover a tenth, three tenths and six tenths of a second.

At three tenths of a second, 121,375 of 121,410 movement forecasts had a later reading. Giving each test participant equal weight, the adaptive physical rule missed by 2.172 degrees, the fixed blend by 2.171 and the adaptive four-way blend by 2.109. For force, 24,463 of 24,480 forecasts could be checked. Corresponding errors were 2.535, 2.544 and 2.473 points. The paired 95 percent intervals for the gain over a fixed blend were 0.051 to 0.073 degrees and 0.039 to 0.112 points. These intervals describe variation across these participants.

Extra pressing examples sometimes helped the angle forecast. A comparable model trained on the pooled movement data alone still came closer on that comparison. A force specialist also came closer on the pressing comparison. The larger Research Edition improved when trained internally, but the compact model still had smaller errors on the same additional set of DB2 test times.

The simple rule that always followed recent motion missed by 2.197 degrees and 2.622 force points. The separate large-model check used 224 sensor/time comparisons: movement with middle-joint inputs, movement with all sensors, force with prior force, and force with all sensors.

## Try your own tracked hand

In Full or Lite, press F for the Command box. Type “forecast my right hand”, “forecast my left hand” or “forecast both hands”. This opens the camera controls. Press Start camera when ready. You can also use C, choose the hand to follow, open Predict finger movement, choose Enable hand forecast and press Start camera. For a saved video, select Local video as the source, choose the file and enable the hand forecast for that source. Press Play video. Supported on-device voice recognition fills the same Command box. Confirm the words to run the command.

The display gives a forecast for each visible middle joint and checks the change against the tracker 300 milliseconds later. A finger that drops out of sight is marked out of view. Recording ends when you press Stop. You can then type “replay my right finger forecast” or “replay my right hand movement” to play the most recent completed comparison on the virtual hand. Substitute left to use a tracked left hand. Video stays on your device.

On 31 initial headset recordings, applying the glove model directly increased error on both devices. We trained a separate model by adding tracking-like disturbances to glove examples, then checked 44 further recordings from the same pool of people against separate optical measurements. On Aria the camera issued 226 forecasts in 828 opportunities. Of those, 206 could be checked for eight people. Holding the last angle missed by 5.30 degrees and the new mixture by 5.31. On Quest 3, 25 of 756 opportunities could be issued and checked for four people. The errors were 4.82 and 4.88 degrees. The default therefore keeps the last angle. All four joints were visible when each of the 251 forecasts was issued. Accuracy when only one joint is currently visible remains unmeasured. A later webcam reading checks the tracker against itself; the optical reference was available only in the research recordings.

The absolute angle reached is a separate measurement. It depends on how accurately the camera estimated the starting bend as well as the later change. On Aria the final-angle errors for holding and the new mixture were 23.25 and 22.76 degrees. The paired 95 percent interval ranged from 1.07 degrees better to 0.20 worse for the mixture. On Quest 3 they were 21.53 and 21.85 degrees, with the mixture 0.03 to 0.60 degrees worse over that interval. The camera default uses the advance test of movement between two times.

## Optional full Research model

Use the small model above to reproduce the main hand result. The optional Research download lets you repeat a separate comparison between the original output fit and changing parameters inside a much larger model. Keeping the original publisher weights separate avoids making a second copy for every movement study. The compact package already contains the smaller movement model, the prediction outputs for the Research model, and both invented input examples. You can use the browser study or the compact model without obtaining the larger model.

We tested one, three and five passes through the large model and chose three using separate development recordings. Training used full-precision working copies for the updated parameters and their optimizer. At the chosen training step, 120 of 138, 25,021,703 of 29,053,440 eligible parameter values differed from their initial values. On 224 sensor/time comparisons from the 14 reserved DB2 participants, changing the inside improved all four comparisons against an output-only update. The much smaller model still had smaller errors on those same examples. Each forecast was computed for a single history before checking its later measurement.

Acquire the [joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), [grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), [publisher weights at the tested revision](https://huggingface.co/thinkingmachines/TML-d24-varloop-research/tree/657b53ba5da7baefe9ff15dca5cd25f5bd3dbaa2) and [continuous hand Research update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/continuous-hand-2026-11-30/NeuroTranslate-Continuous-Hand-Research.zip). Keep each download in its own directory. The Python entry point and both example files are in the [compact hand package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/continuous-hand-2026-11-30/NeuroTranslate-Continuous-Hand.zip). Run the command below from that folder. It reads all native weights on a Linux x86-64 machine with Python 3.13 and at least 64 GiB available. Use the joint package's published Research runtime dependencies.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --update ../NeuroTranslate-Continuous-Hand-Research
```

Add `--input recording.npz --task force --mode all --bin 29` for an individual pressing forecast. Motion supports middle or all inputs; force supports body or all. The fixed and initial comparators take the [preceding glove update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/glove-trajectories-2026-11-30/NeuroTranslate-Glove-Research.zip) as their `--update` folder. Original publisher terms and modification notices accompany the updated weights.
