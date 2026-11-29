# Finger and forearm forecasts

Colot and colleagues released twenty forearm recordings under CC BY 4.0. Each file contains eight surface electromyography channels, six wrist inertial channels and fifteen finger angles estimated from video. The source acquisition software selects a right-hand stream by default. Both virtual sides can replay those same fifteen angles. The released streams share a 500 Hz file clock. Video estimates are interpolated between exposures. The authors report approximately 300 ms of cross-instrument offset. The experiment preserves the deposited timing.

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

Download and extract the [viewer and model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Forecasts.zip)  and the [prepared data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) . Put the data folder beside the folder containing train.py. Open a terminal in the folder containing train.py. Install the required packages with python -m pip install -r requirements.txt.

Run python train.py --data ../NeuroTranslate-Finger-Data --output reproduced-fit --variant recurrent --threads 8. This reads the twelve fitting participants, checks progress on the three development participants and saves the selected weights in a new folder. Then run python forecast.py --fit-dir reproduced-fit for an example and python score.py --data ../NeuroTranslate-Finger-Data --fit-dir reproduced-fit --output refit-scores.json for the five held participants. Running the scoring command without --fit-dir reproduced-fit also compares the published ridge and camera corrections. Replace the data path if you extracted it elsewhere.[Simple guide](SIMPLE.md)

## Reproduce the model

Use `python -m pip install -r requirements.txt` in the extracted model folder. With the data package extracted beside it, `python score.py --data ../NeuroTranslate-Finger-Data --output scores.json` recomputes 26 compact and baseline comparisons on all five test participants. For a new fit, run `python train.py --data ../NeuroTranslate-Finger-Data --output reproduced-fit --variant recurrent --threads 8`. We used PyTorch on CPU with FP32 parameters and AdamW updates. The output directory must be new. Choose the fresh, transfer, pooled or anonymous variant to repeat another development comparison. Read `results.json` for the latency controls, participant intervals, trained variants' final comparisons and the full-model subsample.

Each original FIF recording can also be converted directly. Install MNE with `python -m pip install mne` and run `python prepare_recording.py Subject_05.fif prepared-05.npz`. The output contains a 46-column observation matrix and an interpolation flag for each frame. The study that supplied each measurement is identified in NOTICE.md.

## Full-size Research Edition

Download and extract the [joint research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [preceding recurrent grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), and the [original unquantized publisher weights](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Follow the joint package's requirements for its pinned full-model runtime. Give the program the three extracted paths.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research
```

This loads the 26.4-billion-parameter base once and evaluates the same example with camera, forearm band and all sensors. The released heads, previous internal update and source checkpoint are checked on loading. Compare its numerical outputs with `research-expected.json`. One full-size test process on this workstation reached about 50 GiB of resident memory. The compact model and browser viewer run independently.
