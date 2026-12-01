# Finger and forearm forecasts

[Forecast when part of the hand is out of view](partial/TECHNICAL.md)

Colot and colleagues released twenty forearm recordings under CC BY 4.0. Each file contains eight surface electromyography channels, six wrist inertial channels and fifteen finger angles estimated from video. The source acquisition software selects a right-hand stream by default. Both virtual sides can replay those same fifteen angles. The released streams share a 500 Hz file clock. Video estimates are interpolated between exposures. The authors report approximately 300 ms of cross-instrument offset. The experiment preserves the deposited timing.

## Research Edition depth and precision

The publisher trained and released this checkpoint with NVFP4 experts in the first twenty decoder layers and MXFP8 experts in the last four. The Linux CPU loader expands the expert values for BF16 computation. Output heads are stored in FP32 and their least-squares fit uses float64. [Publisher model card](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

[Depth comparison and reproducible commands](recurrence/TECHNICAL.md) · [Open the five- and eight-pass forecasts](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/recurrence.html)

## Fit and score the finger forecast blend

The blend forecasts 15 unsigned finger bends 300 ms ahead. Three component forecasts enter each joint’s weighted mean. They are persistence, the released ridge regression and the personalized correction to the compact recurrent model. Initial weights minimize mean absolute error on up to 1,024 eligible windows from each of 12 fitting participants. The weight grid has 0.05 spacing, followed by 0.02 uniform smoothing. Three development participants selected per-joint error tracking with an eight-second memory and a 0.5° temperature. A smaller temperature gives more weight to a component with a lower recent error. Each update compares an earlier forecast with a target that has already arrived.

On five withheld EMG-FK participants, mean absolute errors averaged equally across people were 10.744° for the recent-error blend, 10.814° for the fixed blend, 10.842° for the existing personalized forecast and 11.122° for persistence. All used the same 44,694 camera-eligible windows. The recent-error blend minus the existing forecast was −0.097° (paired participant-bootstrap 95% interval −0.112° to −0.085°). This was a follow-up on previously examined test participants. The blend changes the finger forecasts only. The recurrent model supplies the forearm estimate in the recorded viewer.

Live capture accepts finite hand landmarks inside the image after a unique left or right identification at a score of at least 0.85. Each available segment contributes its supported joint controls. The wrist and palm references must be available for the controls that use them. The virtual hand has 14 directly driven rotations. The complete-hand methods use 15 bend measurements, including the numerical thumb-base angle. The partial-hand method uses the available measurements and marks the missing ones. Live observations are interpolated to eight 50 ms grid times spanning 350 ms. Gaps longer than 150 ms reset the history for that hand. Wrist-guided crops and crops located from recent motion run the hand detector again on the current image. A missing hand clears its forecast history, delayed comparisons and recent errors.

Ordinary complete takes retain file version 1. Version 2 records the observed subset of hand controls at each frame. Gaps release the affected controls. The camera recorder stores tracking estimates before optional model output moves the game bodies. Full and Lite run the same code.

In either edition press **C**, select the hand or hands and choose **Start camera**. Enable **Predict finger bends 0.30 s ahead** and select **Blend using recent errors**. **Use the forecast on the virtual hand** controls whether the estimate drives the player and mirror. Press **F** and type **play left blended finger forecast from recording 19** for a camera-free recorded example.

From the model folder, point `--data` at the extracted `NeuroTranslate-Finger-Data` directory containing `recordings.json`.

```sh
python blend_forecast.py score --data NeuroTranslate-Finger-Data
python blend_forecast.py fit --data NeuroTranslate-Finger-Data --output fitted-blend.json
python blend_forecast.py forecast stream-example.json --config fitted-blend.json
```

The fit uses only the fitting and development partitions. Pass a list of positive values to `--memory` or `--temperature` to test a different range. The score command uses the held participants. One input file for the forecast command represents one hand. Use a separate stream for the other hand.

[Original study archive](https://doi.org/10.5281/zenodo.19453843)

## Training and assessment

Twelve participants supplied fitting data, three supplied development data for model selection and five formed the final test. Inputs are eight consecutive 50 ms frames. At each step the model forecasts fifteen bends in degrees and one log-relative forearm amplitude 300 ms after the last input. The voltage reference is the standard deviation of each contact during the first eight seconds. The signal target is log(1 + median relative root-mean-square amplitude). Its amplitude reference may include movement.

The selected compact model has 42,160 trainable parameters. Two passes share the same pair of attention blocks, each with four heads and a width of 48. The model takes explicit input-availability flags. Missing live band and wrist channels remain masked. Supplemental fitting recordings contribute forearm amplitude features and targets. All paired finger-angle targets come from the twenty-person study.

The personalized camera method combines four recent angle increments with the recurrent model's predicted change. Five coefficients per joint are fitted across training participants. The live estimate updates those coefficients by regularized least squares once the later camera measurement arrives. Evaluation issues forecasts at 200 ms intervals. Successive issues can overlap in time.

## Held-out result

Of 45,112 forecast times, 44,694 met the camera interpolation check for the primary angular measurement. The check required a change in interpolation slope within 100 ms after issue to leave at least 200 ms to the target. Absolute errors are averaged over joints and then over people with equal weights. The personalized camera method scored 10.84°, fixed coefficients scored 10.91°, holding scored 11.12°, and the recurrent model alone scored 11.17°. The paired difference between personalization and holding was −0.28° across five people. A participant bootstrap gave a 95% interval of −0.42° to −0.06°. Relative to fixed dynamics, the online update reduced error by a further 0.069° (personalized minus fixed −0.069°, 95% interval −0.108° to −0.026°).

Using only the forearm band, the recurrent model scored 22.86° against a 24.33° training-value reference. The band-only model minus the training-angle reference was −1.47° (95% participant interval −4.20° to 2.95°). A separate full-size five-pass model comparison used a smaller fixed sample. Development selection retained the previous internal weights after 24 trial updates. On 60 matched test windows, the camera-only full-size readout scored 14.64° and the compact attention forecast scored 12.53°. Both comparisons used the same five held participants.

## Sources

Colot, Simar, Cheron, Cebolla Alvarez and Bontempi supplied the finger and forearm data. The angle and signal excerpts are derived from their release. BodyParts3D, © The Database Center for Life Science, supplied the reference anatomy under CC BY 4.0. The viewer draws 25 right-hand bones with coordinates rounded to 0.1 mm and mirrors the reference for left-hand display. [Finger recordings](https://doi.org/10.5281/zenodo.19453843)  · [BodyParts3D](https://lifesciencedb.jp/bp3d/)

## Fit a model from these recordings

Download and extract the [viewer and model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/partial-hand-2026-11-29/NeuroTranslate-Finger-Forecasts.zip)  and the [prepared data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) . Put the data folder beside the folder containing train.py. Open a terminal in the folder containing train.py. Install the required packages with python -m pip install -r requirements.txt.

Run python train.py --data ../NeuroTranslate-Finger-Data --output reproduced-fit --variant recurrent --threads 8. This reads the twelve fitting participants, checks progress on the three development participants and saves the selected weights in a new folder. Then run python forecast.py --fit-dir reproduced-fit for an example and python score.py --data ../NeuroTranslate-Finger-Data --fit-dir reproduced-fit --output refit-scores.json for the five held participants. Running the scoring command without --fit-dir reproduced-fit also compares the published ridge and camera corrections. Replace the data path if you extracted it elsewhere.[Simple guide](SIMPLE.md)

## Reproduce the model

Use `python -m pip install -r requirements.txt` in the extracted model folder. With the data package extracted beside it, `python score.py --data ../NeuroTranslate-Finger-Data --output scores.json` recomputes 26 compact and baseline comparisons on all five test participants. For a new fit, run `python train.py --data ../NeuroTranslate-Finger-Data --output reproduced-fit --variant recurrent --threads 8`. We used PyTorch on CPU with FP32 parameters and AdamW updates. The output directory must be new. Choose the fresh, transfer, pooled or anonymous variant to repeat another development comparison. Read `results.json` for the latency controls, participant intervals, trained variants' final comparisons and the full-model subsample.

Each original FIF recording can also be converted directly. Install MNE with `python -m pip install mne` and run `python prepare_recording.py Subject_05.fif prepared-05.npz`. The output contains a 46-column observation matrix and an interpolation flag for each frame. The study that supplied each measurement is identified in NOTICE.md.

## Full-size Research Edition

Download and extract the [joint research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [preceding recurrent grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), and the [publisher’s native mixed-precision weights](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Follow the joint package's requirements for its pinned full-model runtime. Give the program the three extracted paths.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research
```

This loads the 26.4-billion-parameter base once and evaluates the same example with camera, forearm band and all sensors. The released heads, previous internal update and source checkpoint are checked on loading. Compare its numerical outputs with `research-expected.json`. One full-size test process on this workstation reached about 50 GiB of resident memory. The compact model and browser viewer run independently.
