# Scalp signals and movement cues · Simple

## Inspect one instruction

Choose a recording. The volunteer was asked either to move or to imagine moving. Some trials gave a choice of left or right fist. Others gave a choice of both fists or both feet. These two choices and the kind of task are supplied to the model.

The skull shows 22 places where volunteers wore scalp electrodes. The colours describe changes in the strength of a rhythm at the scalp. Select an electrode and a frequency band to read its change in decibels. Blue means the rhythm weakened compared with the two seconds before the cue. Orange means it strengthened. The skull and electrode positions illustrate a typical head.

## Check the forecast

Choose one, two or three seconds after the cue. The two percentages tell you how the model divides its estimate between the two possible instructions. Select Recalculate from this EEG to run the fitted model on the stored signal measurements. The game and standalone cue viewer include the weights. In the standard offline Stage Guide, choose motor-cues.safetensors from the model download when prompted. Show recorded instruction uncovers the answer from the task log. The archive has no camera, glove or force measurement that confirms what this volunteer did.

In NeuroSurge Full or Lite, press F and choose Compare movement cues, or type that phrase. After recalculating, Play the model’s choice moves the virtual body using the option with the higher probability. You can do this before revealing the answer. Reopen Compare movement cues to return to the same recording and time. Show recorded instruction and Rehearse this cue in the game let you compare what the model chose with what the screen asked. The player and mirror use an illustrated open-and-close movement. For both feet the game curls and releases the toes. The motion was written for the virtual body.

For a hand cue, Try this hand cue in C opens the recorder and selects the hand. You choose when to start the camera. You can also open C yourself, select a hand or both hands, choose the camera or a local video, and select Start hand cue. Follow Open, Bend and Open again. The camera needs at least three visible middle knuckles of the four fingers on each selected hand. It reports the time taken for estimated angles to cross all three thresholds. Those thresholds are specific to this exercise.

## Results in people held out of training

The first study supplied 1,308 recordings from 109 people. We assigned 70 people to fitting. Two had rest periods shorter than the two seconds the model needs, leaving 68 contributors and 12,202 usable trials out of 12,658. Eighteen different people helped choose the model, with 3,219 usable trials out of 3,236. The final test used 3,780 instructions from another 21 people.

Two seconds after the cue, the model identified about 65 in 100 left/right fist instructions during movement and 64 in 100 during imagery. For both fists versus both feet it scored 70 in 100 during movement and 62 in 100 during imagery. These averages give both choices and each person equal weight. A guess between the two choices gives 50 in 100. On the left/right movement trials, a model given only the earlier period before the cue still scored about 58 in 100. A model restricted to the front and back of the scalp scored about 64 in 100 on left/right imagery.

One part of the combined model compares how strongly different recording sites vary together. Two other parts use repeated attention steps to learn patterns over time. The study combined their probabilities using weights chosen before testing. We repeated training from three starting points. Borrowing weights from an earlier wrist model gave average scores 0.11 percentage points lower on PhysioNet and 0.66 points lower on Graz for the single pooled model. Its probabilities also had a higher average error, measured by log loss, for every starting point on both datasets. This comparison took place after the main test.

## Another recording system and a repeated cue list

The same model was tested on nine people in Graz. It scored 72.1 in 100 across 2,592 left/right hand imagery trials. The average gain over a 50-in-100 guess was 22.07 percentage points. Resampling the nine people gave a 95% uncertainty interval of 15.39 to 28.51 points for that gain. The Graz researchers marked some trials because they contained disturbances in the recordings. Removing them left 2,346 trials and a score of 72.23 in 100. The simpler calculation based on how electrodes varied together also scored 72.1 in 100. A directional arrow was visible for 1.25 seconds. Where people looked or directed attention could contribute to the result.

For the second day alone, the score was 70.83 in 100 on 1,296 trials. Using 144 earlier hand labels from each person changed it to 71.06. The estimated difference was 0.23 percentage points. A 95% uncertainty interval ran from 1.16 points worse to 1.77 points better.

After scoring the model, we checked the order of the instructions. Five of the nine people saw identical sequences in all six corresponding runs on the two days. Copying the earlier hand label at the same position reached 78.24 in 100 across all nine people. That rule used the whole earlier day and no EEG. With only four earlier hand labels, it reached 50.54 in 100. The EEG decoder did not receive the trial position.

## What the camera can check

The hand exercise looks for an estimated bend of at most 35 degrees, then at least 65 degrees, then at most 35 degrees. Each phase must last 80 milliseconds. A gap over 200 milliseconds or a missing hand restarts the sequence. The camera never supplies a scalp recording.

We checked this angle rule on 48 HOT3D clips of ten people handling objects. Separate optical tracking supplied a comparison in those scenes. The game tracker returned enough visible joints on 1,791 of 7,200 hand frames. Nine people had matched readings. The two systems agreed on open, bent or between on average 51 in 100 times for those people. One optical hand sequence crossed all three thresholds. The camera missed that sequence and registered none. A displayed angle sequence is a check on the video estimate. Its accuracy for grading someone’s fist movement remains unknown.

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
