# Simple

## Run the model

Extract the ZIP into a folder. The CPU version was tested on Linux with Python 3.13.15. Two required packages, NumPy and SciPy, need Python 3.12 or later and a build for your system. Open a terminal in the extracted folder, install the packages with the first command and use the launcher for your system. It reads nine consecutive measurements from the included right-hand bottle example. In each output row, the first five numbers are bends in degrees. The next five are fingertip forces in newtons.

```sh
python -m pip install -r requirements.txt
python forecast.py --file example.npz --source brml --mode paired --method blend
```

## Input columns

[Input columns](INPUTS.md) lists all thirty slots in the order the model reads them. It gives the original instrument labels and units, the treatment of missing sensors and how to prepare each time interval. The same table is available to software in [input-columns.json](input-columns.json).

Slots 0–4 hold five bends from thumb through little finger. Slots 5–9 hold the corresponding local fingertip loads for BRML, four usable relative touch channels for Reach&Grasp, or the first two platform counts for HANDdata. Slots 10–19 hold that source’s extra geometry or glove channels. Slots 20–29 hold the ten Reach&Grasp bipolar muscle measurements. Mark unavailable inputs with NaN. A missing output channel is printed as null. Use the same instrument, mapping and units as the selected source.

## Refit the model

Download the matched numerical training ZIP with the following command. The released training set and the original study splits are identified by their fingerprints. Place each new fit in its own working directory. The command trains the recurrent attention model. The supplied linear and combined forecast weights are already fitted.

```sh
python train.py --fetch --work training-run --variant autoregressive --threads 3
python forecast.py --fit-dir training-run/model/fits/autoregressive --file example.npz --source brml
```

The second command uses the new fit’s selected weights, architecture, sensor scales and number of passes. Its output is the attention forecast. The combined forecast in the shipped model has separate weights chosen on development data for that particular checkpoint. Repeating a three-thread fit selected the same two passes on this computer, with slightly different learned weights. The included weight file is the reference for the reported forecasts.

## Follow one grasp

Open the viewer and choose a full bottle. The volunteer wore a small force sensor on each fingertip. Cameras followed markers attached to the same hand. Both instruments recorded the same grasp at the same times. A second set of markers followed the bottle itself.

Move the time slider to any part of the grasp. For Inputs, choose Finger bends. Leave the object description off. For Time ahead, choose 300 ms, about a third of a second. The hand on the right shows the model’s forecast. The measured hand on the left shows the start of that interval. The table lets you read values for a finger even when another finger blocks your view.

Select Reveal later measurements. The left-hand picture and the last column of each group now show what the instruments recorded at the forecast time. Switch the Inputs menu to Bends and load. The later measurements are hidden again so you can make the same comparison with the extra information. The force readings visible in the table enter the model only when the selected inputs include them.

## Read the fingers and the bottle separately

Finger bend is the change in direction along three markers on a finger. A straighter finger has a smaller angle. One marker chain gives an approximate bend to display on one joint of the reference hand. The optical view shows the actual recorded positions. An empty part of a marker chain means that a required marker was out of view.

Each fingertip force is measured in newtons. It tells you how strongly the volunteer pressed straight into that finger’s sensor. The thumb and the fingertips can press in opposite directions while keeping the bottle still. Adding the five readings cannot tell you the upward force on the bottle or the tension inside an individual muscle.

The bottle section gives a separate check. Choose Earlier bottle height to use only the bottle’s movements up to the slider time. Then add the earlier finger bends and forces. Reveal the later height to see how far the tracked bottle markers actually rose above their starting position. The percentage is the model’s estimate of the chance that the bottle will be at least 20 mm above its starting height.

## Compare the predictions

Last measurement or fitting median is the simplest comparison. If the chosen inputs include a fingertip sensor, it repeats that finger’s last reading exactly. If the force is hidden, it uses that finger’s middle value from training. The separate range-limited version caps extreme inputs before using them. The two can give different answers.

The original collection contained 1,083 grasps from 31 people. Sixteen people supplied examples for fitting the model. Five different people helped the researchers choose the settings. The final ten people provided 280 trials with four familiar objects and 70 trials with the soft object, which the model had never seen.

The model has 46,926 adjustable numbers. It reads nine consecutive 50 ms intervals to build eight short descriptions of the hand. It passes those descriptions through the same two sets of calculations twice. Four attention heads let it compare parts of the short history in four ways. At each decision, spaced a quarter of a second apart, it predicts 100, 300 and 600 ms ahead in sequence. Giving it the object description tells it what the person was about to grasp.

The model was assessed on ten people whose recordings had been kept out of training and model selection. For four objects like those used in training, the average fingertip force error was 0.648 N using bends alone, 0.442 N using the earlier force readings alone and 0.440 N using both. Adding bends to an available force reading made little difference here.

A soft oval object was kept out of every stage of training. On that object, simply carrying forward the last measured force gave a smaller error (0.142 N) than the combined forecast (0.164 N). Finger motion on its own also did worse than using a fixed typical force from training. A model that works with one object can miss what matters when the material changes.

The combined inputs helped with a different question. Across 140 bottle grasps by the ten test volunteers, 2,507 forecast times had a usable later bottle height at 300 ms. Earlier bottle height alone gave an average error of 6.01 mm. Adding the fingers’ bends and contact forces reduced it to 4.90 mm. Nine of the ten people had a smaller error.

We also looked for moments when the same person held a full bottle and a half-full bottle with nearly the same hand shape. We chose the moments using finger geometry and independently tracked bottle height, before looking at the forces. In 51 pairs from nine people, the full bottle registered an average of 6.64 N more across the five fingertip sensors. Similar-looking hands can hold very different loads.

To estimate how much the comparisons vary from person to person, the analysis repeatedly sampled whole participants. On familiar objects, the 95% range for adding bends to earlier fingertip force ran from 0.0093 N less error to 0.0061 N more, around an average reduction of 0.0024 N. On the soft object, the force error from bends alone was 0.261 N. The fixed typical force from training scored 0.205 N.

For bottle height, the same calculation put the average error reduction between 0.30 and 1.78 mm. For the matched postures, it put the extra summed fingertip force on the full bottle between 3.03 and 10.41 N. These ranges describe variation across the participants in each comparison. Thousands of readings from one person would still represent one person.

## Read the other instruments in their own units

HANDdata contributed 5,800 lifts from 29 people. Its two load sensors sit under the objects. The hand glove and the platform report instrument counts. Two separately timed USB recordings can disagree about the exact moment of contact. Reach&Grasp provided 158 usable recordings from ten people. Its glove measures finger bends and relative touch. A failed ring-finger touch sensor left four usable fingertip sites. Ten electrode channels measured electrical activity over muscles. That signal and the pressure on the glove describe different parts of the movement.

Galafinger contributed an independent comparison for both hands of one person in 37 recordings. Its glove estimates joint bends from one bend sensor on each finger, and measures local force separately. The authors put the possible timing difference between the glove and video at 100 to 200 ms. Neither the ordinary tracking mode nor the option to search smaller regions found enough usable finger movement in these videos for a force forecast.

## Use the three word flows

Form → Function → Feature starts with the fingers, the grasp they perform and a feature you can measure, such as a bend. Representation → Context → Grounding starts with the short history of recorded bends. The person, object, instrument and time give it meaning. The next sensor reading lets you check the prediction.

NeuroTranslate → NeuroReplay → NeuroTransfer describes the longer programme. You can translate earlier readings into a forecast here and replay a recorded movement on a virtual hand. To test whether teaching transfers to a person, the learner would also need to retain the skill after guidance ends and use it on an unfamiliar task. This study tested predictions on new people and a new object. It included no training of human learners.

Revealing the later measurement lets you judge this fixed forecast. A loop closes when the measured result arrives in time to change what the model predicts or what someone does on the next attempt.

## Use it in NeuroSurge

In the Full or Lite game, press F and choose Compare grasp loads. You can also type “show the half-full bottle grasp” or “show the left hand grasp”. Select Play the forecast to display the predicted change on the virtual hand. Reveal the later measurements first to replay the recorded change.

To try the visible movement yourself, reveal the recording and choose Compare my hand movement. Start your camera or play a local video, show the four long fingers of the selected hand and choose Set my starting posture. The game compares how far the fingers bend. Your camera supplies no measured force.

[Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grasp-load/) · [Sources and licences](NOTICE.md)
