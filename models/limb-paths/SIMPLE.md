# Wrist and ankle paths · Simple

## Follow one recorded movement

Choose a recording and a wrist or ankle. The blue line joins the positions a sensor has already seen. The dashed line shows where the model expects the point to go over the next three tenths of a second. Drag to rotate the view. The grey links in the motion-capture examples join twelve markers on the person. The grasp examples show the single wrist sensor available in those recordings.

Select Show later measurements. The green dots show where the sensor subsequently found the point. Change Time ahead to compare one, two or three tenths of a second. The interval error checks how far and in which direction the point moved during the chosen tenth. The endpoint error checks where it ended up after all the movement since the forecast began. Changing the viewing angle only rotates the drawing.

Choose Hold the last position to see what happens if the point stays still. Continue recent velocity carries the average of the last three measured steps forward. The linear filter learns a fixed contribution for each past step. The recurrent model can change those contributions when the earlier movement changes direction.

## What the model learned

For each forecast the model reads nine positions covering 0.32 seconds. It learns from eight changes between those positions. Each example supplies a separate answer for each of the next three tenths of a second. A combined model learned from people grasping an object and from people moving with reflective markers attached to their bodies.

On right-wrist recordings from three people kept aside during training, the combined model missed each successive movement by an average of 2.98, 5.20 and 6.10 millimetres. Holding still missed the last movement by 7.64 mm. Training on grasp recordings alone gave 5.93 mm there. On the separate motion-capture test the combined model averaged 41.37 mm for the last movement and a model trained only on that type of recording reached 39.08 mm. A second source helped cover a wider range of movements. Each specialist still had an advantage on its own task.

## Which recordings counted

The motion-capture test started with 10,292 opportunities across 37 clips from ten recording groups. Five clips lacked the necessary marker sites. Across the remaining 32 clips from nine groups there were 9,424 opportunities. Complete earlier movement supported 9,328 forecasts. Some forecasts lacked a later measurement for a particular interval. The average gives each contributing group equal weight. With so few groups, the uncertainty included the possibility that holding still was as accurate on this test.

The model has 39,075 adjustable numbers. It compares the length and direction of each earlier step with every other earlier step. It reads that pattern repeatedly, then chooses how much of each step to carry forward. Turning the coordinate axes or switching all the lengths from millimetres to centimetres also turns or rescales its answer. A camera looking from another angle can change what is visible and how large nearby objects appear.

## Use the camera in NeuroSurge

In Full or Lite press F and choose Compare limb paths to open these recordings. To follow your own movement, press C, choose a camera or a local video, and select an arm, a leg or a group that includes one. Enable Show the tracked path and forecast. Use the camera start control or play the selected file. The picture shows a solid trail where the tracker saw the joint and three forecast points. The camera panel also reports how far the last forecast landed from a later camera reading, in pixels.

Use earlier camera errors starts by keeping the point still. As later readings arrive, it checks whether earlier predictions went too far or in the wrong direction. It uses those comparisons to shorten or lengthen the next forecast. Losing the point clears this record. This is feedback inside the software. Measuring whether a person changed their movement in response would require another experiment.

Camera estimates can jump even while a wrist or ankle moves smoothly. We checked the forecast against a separate motion-capture system. At three tenths of a second the feedback setting improved the average endpoint by about a quarter of a pixel across 86 people in MoVi and about an eighth of a pixel across 19 people in SUMediPose, relative to holding the last position. On MoVi it helped the wrists and made the ankle estimate worse by about a third of a pixel. The short SUMediPose clips offered few chances to use past errors. The overlay starts switched off.

## How large the camera effect was

To make the first comparison, we used 86 people in MoVi. A separate optical system could check 42,378 forecasts at three tenths of a second. Holding the last camera position missed the later optical point by 19.02 pixels on average. Moving the point by the full model forecast raised the error to 26.31. Using recent camera errors to decide how much to move it brought the error to 18.76. Wrist error fell by 0.89 pixels and ankle error rose by 0.36. Resampling whole people gave a 95% interval for the overall benefit of 0.20 to 0.34 pixels.

Those MoVi results helped shape the rule. We specified the second check before scoring SUMediPose. Its separate optical system could check 2,986 forecasts from 19 people. Holding still missed by 32.06 pixels, moving by the full prediction missed by 33.15 and adjusting the prediction missed by 31.94. The corresponding interval for the benefit ran from 0.07 to 0.18 pixels. Only 319 of those optically scored forecasts used a positive share of the predicted movement. These are small differences averaged across people at the image size of each test.

## Use muscle and scalp recordings

The downloadable model also accepts synchronized recordings from a right-hand grasp. Its optional calculation estimates wrist movement, five muscle electrical signals and grip force. Grip force in this study came from a sensor in the object. Watching the wrist alone cannot tell you how hard that person squeezed it.

Using current body measurements improved the first wrist forecast from 2.98 to 2.74 mm on average. For the second and third tenths it missed by 5.18 and 6.57 mm. With information from the full Research Edition those three errors were 2.75, 5.21 and 6.60 mm. The additional scalp measurements also gave a larger third-interval wrist error. The full model kept its existing weights while we trained the new part that produces these forecasts. Three test participants and one type of grasp limit how far the result can travel.

## Run the model

Use Python 3.12 or later in an environment with PyTorch, NumPy and safetensors. The file requirements.txt lists the versions used for this release. In the model folder run the following commands.

```sh
python -m pip install -r requirements.txt
python forecast.py example.json --out forecast.json
```

The Windows, macOS and Linux launchers run the same example with a configured Python installation. Supply your own JSON file with the same fields. Give nine ordered positions in two or three dimensions, all in the same units, a 40 ms spacing, and one of left wrist, right wrist, left ankle or right ankle. The file forecast.json contains the three movement increments and the endpoints in those units.

## Run the optional recorded-signal forecast

```sh
python wrist_signals.py signals-example.json --mode body --out body.json
python wrist_signals.py signals-example.json --mode combined --out combined.json
```

The example has invented values. Supply one WAY-format recording per invocation, with eight bins ending at −280, −240, −200, −160, −120, −80, −40 and 0 ms. Each body row has 22 slots. The five muscle RMS readings use slots 2, 16, 17, 6 and 9 in that order (anterior deltoid, brachioradialis, flexor digitorum, common extensor digitorum and first dorsal interosseous). Slot 18 holds the signed source grip force in newtons. Slots 19–21 hold the three wrist displacements in millimetres per 40 ms. Use null for a missing channel. Combined mode uses two numbers from each of 32 scalp electrodes per 40 ms bin. Supply the 32 mean voltages first, then the 32 root-mean-square changes between consecutive samples in the same electrode order. The second number describes how rapidly the signal varied. The ordered names and source units are in [the input layout](input-layout.json). The returned force includes both the signed source reading and positive compression, with opposite signs. Wrist predictions concern a full 100 ms interval. Each electrical or force target summarizes the final 40 ms of that interval.

For the full five-pass output, download and unpack the [Joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip) and the [publisher’s TML-d24-varloop-research base](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Keep the full publisher files together in one folder. Follow the Research archive’s README and published/requirements.txt to install its additional dependencies. The full path was tested on Linux x86-64 with Python 3.13. Add both `--research-folder PATH_TO_JOINT_RESEARCH --base PATH_TO_PUBLISHER_MODEL` to the signal command. These weights require substantially more memory than the compact checkpoint. The release calculation holds the existing backbone fixed and learns a new mapping from its context and current measured signals.

## Reproduce the compact checkpoint

Unpack the training data ZIP beside the model folder. From the model folder run:

```sh
python train.py --data ../NeuroTranslate-Limb-Path-Data --output ../refit --source pooled --threads 4
```

Use a fresh output directory. The portable program checks the fitting and development file hashes before use. It initializes the temporal blocks from the released finger checkpoint and chooses the training epoch using development recordings. The test files stay separate. The released pooled model reached the selected epoch at 13, and stopped after epoch 21. Use the fitted weights with `python forecast.py example.json --weights ../refit/pooled.safetensors --out refit-forecast.json`. The command also accepts way or cmu for the initial single-source fits. The reported CMU specialist used an additional lower-rate development-only training pass.

To score the published model on the two reserved sets, run the evaluation command below. It returns the error for each consecutive 100 ms movement and lists how many people or recording groups contribute.

```sh
python evaluate.py --data ../NeuroTranslate-Limb-Path-Data --out test-scores.json
```

[WAY grasp-and-lift recordings](https://doi.org/10.6084/m9.figshare.988376) · [WAY study and methods](https://doi.org/10.1038/sdata.2014.47) · [CMU motion capture and terms](https://mocap.cs.cmu.edu/faqs.php) · [MoVi recordings](https://doi.org/10.5683/SP2/JRHDRN) · [SUMediPose recordings](https://doi.org/10.7910/DVN/GRRROM)
