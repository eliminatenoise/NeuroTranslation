# Scalp signals and movement cues · Technical

## Recording and inference

PhysioNet task runs 3–14 specify either unilateral fist or bilateral fist/foot cues, under movement or imagery instructions. The 22-site common montage matches nominal electrode labels across PhysioNet and Graz. Each selected montage has its own common-average reference. Physical electrode geometry and hardware differ. Sixteen licensed PhysioNet excerpts represent both labels in all four conditions. Selection used coverage and time, independent of classification error.

Each 0.5 s bin contains log mean-squared voltage after a forward third-order Butterworth bandpass at the source sampling rate. Bands are 4–8, 8–13, 13–20, 20–30 and 30–40 Hz. Four pre-directional-cue bins precede the scored 1, 2 or 3 seconds of EEG. The two-second Graz baseline includes a fixation cross and an acoustic warning. The scalp display uses differences in average log band power expressed in dB. Its template coordinates and cranial geometry are illustrative.

The mixture combines covariance tangent-space logistic probabilities (weight 0.50), pooled attention (0.25), and one task-specific attention network (0.25). The two 48-wide, four-head attention blocks run twice. Scalers, model weights and mixture coefficients use fitting or development participants only. Attention uses FP32. Covariance transforms and logistic fits use FP64. Recalculate from this EEG evaluates the three fitted components from the stored power and covariance features. The hosted study, Lite game and standalone cue viewer include the complete checkpoint. The standard offline Stage Guide displays the sealed forecasts immediately and accepts the separate model weight file for recomputation.

## Held participants and comparators

At +2 s, 68/70 assigned fitting participants contributed 12,202/12,658 trials. Two 128 Hz filesets lacked a full two-second rest. Another 128 Hz fileset contributed all its trials. Development included 3,219/3,236 events in 18 people. All 3,780 trials from 21 test people were scorable, 945 per condition. Mean participant-balanced accuracy was 65.13% for unilateral movement, 64.01% for unilateral imagery, 70.09% for bilateral movement and 62.18% for bilateral imagery. A constant probability gives 50%. Before-cue logistic accuracy was 57.63%, 48.57%, 54.05% and 53.27% respectively. The front/back-only imagery hand-side decoder reached 64.2%. The target was the recorded cue identity. The design cannot isolate motor, visual, attentional or ocular contributions.

The independent Graz left/right imagery comparison used 2,592 trials in nine people over two days. Known hand-trial membership restricted the four-class archive to this pair. Fixed mixture accuracy was 72.07% (paired difference from chance +22.07 points, participant-resampled 95% interval +15.39 to +28.51). Tangent-space alone was 72.11%. Excluding author-flagged artifacts left 2,346 trials and 72.23% mixture accuracy. The arrow appeared for 1.25 s.

## Calibration, order and initialization

Earlier labels entered calibration only after the first repetition or recording day. Four, eight or all earlier labels were evaluated on the same later trials. The 1,296 Graz day-E trials gave 70.83% fixed and 71.06% after all 144 earlier hand labels per person. The paired difference was +0.23 points [−1.16, +1.77]. Mean probability loss improved in all nine people. First-use accuracy over both days has a different denominator.

A post hoc schedule check found identical 48-cue sequences in 30/54 paired runs (all six in five participants). Reusing the earlier hand-trial ordinal gave 78.24% on day E at the 144-label budget, and 50.54% with four earlier labels. At the original four-task ordinal, half credit for earlier non-hand cues gave 78.47% with all labels. Neither trial ordinal nor raw cue labels entered the fixed EEG model.

A post hoc matched three-seed test changed only the pooled network’s initialization. Inherited minus default initialization averaged −0.11 accuracy points on PhysioNet and −0.66 on Graz. Mean log loss was higher with inherited weights on each dataset at every seed. The originally selected mixture was frozen before either post hoc study.

## Game and camera

F → Compare movement cues opens the study in Full and Lite. After recalculation, Play the model’s choice sends the higher-probability option to the virtual body, without consulting the archived label. The game checks the probability against the sealed forecast for that recording and lead. Reopen the study, reveal the logged instruction and use Rehearse this cue in the game for the independently labelled illustration. Both actions use an authored two-second hand or toe sequence. For hand cues, Try this hand cue in C selects the hand and arms the exercise. Camera access requires Start camera. C also accepts a recorded video.

The exercise uses the median of at least three observed proximal interphalangeal bends among the four fingers. Open ≤35°, bent ≥65° and open ≤35° must each persist for 80 ms. Missing sites or a gap over 200 ms clear the active sequence. Bilateral practice requires both hands in the same threshold state. Elapsed time starts at the first usable frame of the continuous segment. Model-predicted poses do not enter this check.

On 48 previously examined HOT3D clips, 1,791/7,200 hand frames had both optical and camera estimates. Equal-person three-state agreement was 51.0% across nine supported people of ten. The optical reference produced one qualifying side sequence in 96 clip–side series. The camera produced zero. These object-handling clips provide no evidence of reliable whole-cycle recognition.

## Run the checkpoint

Extract the entire model ZIP. Use a Python environment with NumPy, SciPy, PyTorch and safetensors. requirements.txt gives the versions used for this evaluation. From the extracted model folder run:

```sh
python -m pip install -r requirements.txt
python classify.py example.npz --lead 2 --out cue-forecast.json
```

The Windows, macOS and Linux launchers run this same example. The output gives the two possible instructions and the probability of the second. PhysioNet rows carry the original run number. Graz rows carry the zero-based block index from the original MATLAB cell array and the T or E session. Graz cue times are seconds since the start of that block. Use the recording, block and time together to identify the trial. MODEL.json supplies the example’s recording and the expected first-use probabilities at one, two and three seconds.

Use an original PhysioNet task filename to supply its known cue pair and movement/imagery condition. S001R03.edf requests left or right fist movement. This command scores every non-rest cue with a complete history:

```sh
python classify.py S001R03.edf --out first-run.json
python classify.py S001R07.edf --support S001R03.edf --labels 8 --out later-run.json
```

Calibration requires a distinct earlier run of the same person and task. Select 4, 8 or all eligible earlier labels. A Graz file such as A01E.mat restricts the evaluation to known left/right hand trials. Use A01T.mat as earlier support for that person. Obtain these files from their sources. The fitted input covers the 22 electrodes listed in MODEL.json, in that order.

## Reproduce the fit

The original PhysioNet task data require about 3.4 GB, plus space for processed features and fitted models. Supply an existing raw source directory or add --fetch to download the checksum-verified files. A one-person run with --person 1 checks the data reader. The full fit needs every assigned fitting and development participant.

```sh
python prepare_data.py --work study --fetch
python train.py --work study --method all --threads 4
python classify.py example.npz --model-folder study/checkpoint --out refit.json
```

The complete run trains the linear comparisons and five attention candidates. It chooses a mixture and calibration rule on the development people and saves the exact selected checkpoint when those choices reproduce the published recipe. Intermediate fitted parameters stay in study/fit. The additional fits download includes all baseline and attention checkpoints, the earlier-label calibration, and the three-seed initialization controls.

[Interactive viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/cues/) · [All fitted comparisons](https://github.com/eliminatenoise/NeuroTranslation/releases/download/scalp-movement-cues-2026-11-30/NeuroTranslate-Motor-Cue-Fits.zip) · [PhysioNet recordings and task instructions](https://physionet.org/content/eegmmidb/1.0.0/) · [PhysioNet data licence](https://physionet.org/content/eegmmidb/view-license/1.0.0/) · [Graz recording protocol](https://lampz.tugraz.at/~bci/database/001-2014/description.pdf) · [Graz data and reuse terms](https://bnci-horizon-2020.eu/database/data-sets) · [HOT3D hand tracking](https://facebookresearch.github.io/hot3d/) · [BodyParts3D atlas](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html) · [Grasping Box electrode reference](https://doi.org/10.17605/OSF.IO/RSV4Z)
