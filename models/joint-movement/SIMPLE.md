# Movement forecasts · Simple edition

## Run a forecast

Open Movement forecasts in a browser. In NeuroSurge Full or Lite, press F and choose Compare recordings. In the Interoceptomics stage guide, open Movement model, choose Compare recorded movements and select Open here.

Choose a recording. Each case contains measurements taken from one person or animal. The two macaque recordings pair activity measured near nerve cells in the brain with signals from muscles in the arm and hand. The human recording pairs scalp electrodes with muscle readings, grip force and a moving wrist. The two bird studies pair brain electrodes with a microphone.

Use Signals available to choose what the model gets to see. For example, choose Microphone only to make a forecast from earlier sound, or Electrodes only to make a forecast from earlier electrical activity. The controls use the sensor names for your recording. A channel is one stream of values from an instrument.

Choose the shared transformer. It reads eight short intervals covering the previous 320 milliseconds, or just under a third of a second. It compares those intervals to decide which earlier changes matter for the next reading. The same main model serves all five recording systems. Its input and output connections allow for the different instruments.

Choose a measurement and a channel. The model can forecast energy in a band of sound frequencies, for example, or how far a wrist will travel. Select Next or move Forecast time to choose another moment. Reveal measurement shows the value recorded afterward. Absolute error gives the size of the difference. Unscored means the source excluded that value or the trial ended too soon.

Open the human wrist example to see movement in three dimensions. The path ends at the wrist position when the forecast was issued. Rotate wrist view changes only the viewing angle. The forecast shows the next displacement in millimetres. With scalp electrodes alone, the earlier wrist path stays hidden. Return to game restores the view you were using.

## Read the alternatives

Linear forecast applies weights to earlier readings and adds them. Fitting average always gives the average from the recordings used to train the model. Time in the task uses the usual value at the same point after the start of the movement or song. It needs that start time to be known.

The shared transformer, linear model, clock and average run on your device when you change a recording or upload a compatible file. Research Edition shows the forecast already calculated by the five-pass model for the chosen moment. Lowest tuning error shows the method chosen separately for each outcome using different recordings. That choice can use the microphone for song energy and a different set of signals for neural activity.

Electrical activity, muscle voltage, force, movement and sound have different units. Grip force is measured in newtons. Wrist travel is measured in millimetres. Muscle recordings do not directly measure how much force a muscle produces. An electrode event is an electrical event counted by the recording system. Its meaning depends on the instrument and the local cells.

For a scalp-only example, choose the human recording and then Scalp electrodes only. Select Wrist displacement. The orange line shows where the model expects the wrist to move from its position at the forecast time. Reveal the later measurement to add the measured direction and distance. You can inspect X, Y and Z separately. The overall error reported in the study is the straight-line distance between the forecast and the measured endpoint.

For the new bird, select Sound energy and one frequency band. A microphone records air-pressure fluctuations, but this recording has no calibration to absolute pressure. The model predicts how much signal energy the recording will contain at pitches in the chosen range. It makes a separate prediction for each of eight ranges. Those eight numbers cannot reproduce the exact sound that the microphone heard. The earlier Birdsong forecasts study includes clips you can listen to.

To test whether another type of recording helped, both models were given the same examples from the system being tested and the same number of updates. One model also learned from the other systems through shared weights. Compare the Shared and Single system columns for the same measurement. A smaller number in the first column means that combining training sources helped on that measurement. A larger number means the model trained separately did better.

During training, the researchers checked the model on different recordings before deciding which version to keep. The shared compact model had its lowest overall error on that check before any new joint training. The Shared transformer button lets you try the best version that had actually received joint updates, after 750 updates. Each update is one change to the model based on its training examples. Both the starting weights and the updated weights are included, so you can compare them.

The Research Edition can read the observations several times before it makes a forecast. The study tested one, three, five and seven passes over the evidence. Five passes came close enough to the best result on the selection recordings. The saved version comes from update 18 of 24. In a separate test we trained it for one more update, saved it, resumed for a second update and reopened the new weights. That changed its forecast. Whether the extra updates improve accuracy on another animal is an open question.

You can also run the compact model with ONNX Runtime. ONNX stores the calculations and the learned weights together. This version works without installing PyTorch. From the model folder, install the two packages listed in requirements-onnx.txt and run `python predict_onnx.py examples/WAY.json examples/HVC.json`. It can read several compatible recordings in the same command.

We also trained the shared compact model again from its starting weights. Some numbers stored inside the attention calculation differed slightly between runs. The largest difference was in values that add the same offset to every candidate in a comparison. That offset cancels when the model weighs the candidates. Across all checked evaluation recordings, the largest difference in the shared model’s forecasts from the two fits was about six millionths of a training standard deviation. The distributed weight file has a fingerprint so you can check that your copy is exact.

## What the measurements showed

The model issued 62,206 forecasts. The independent measurements could score 59,777. In the HVC study, birds z007 and z017 supplied fitting data and z020 supplied the tuning data. All 11 recordings from z028 were held for evaluation. Its 8,433 forecasts included 7,941 with later measurements that met the original timing limits. The other four evaluation cohorts had been examined in earlier studies.

On that bird, sound-energy error was 0.823 with the single shared transformer, 0.716 with the five-pass Research Edition, and 0.745 with the rule chosen on earlier recordings. The fitting average scored 0.863 and the song clock scored 0.893. Each number measures error relative to variation in the training recordings. Smaller is better.

Repeating the most recent sound reading scored 0.774 on the new bird. The updated Research Edition scored 0.716 for sound energy. For the twelve population measurements the order reversed. The last neural reading scored 0.194 and the Research Edition scored 0.228. Giving the Research Edition the microphone alone scored 0.719 for sound energy. Most of that forecast’s accuracy was already available from the earlier sound in this bird.

With equal training exposure, pooling the five recording systems reduced error on 2 of 11 output groups with both streams available. The two improvements were human muscle signals in WAY and electrode event counts in the B1 finch. Some differences were smaller than the table’s rounding precision. The summary uses the unrounded results.

On 7,324 comparable times in the new bird, giving the shared model the current neural history alone produced sound-energy error 0.830. Substituting a previous rendition from the same recording at the same time in the song gave 0.845. With microphone input alone the corresponding errors were 0.780 and 0.766. These comparisons keep the time in the motif fixed.

The table gives errors with both streams available. The shared and single-system columns use the matched 750-update run.

| Measurement | Shared | Single system | Frozen Research | Updated Research | Selected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Macaque A · muscle signal, training SD | 0.470 | 0.470 | 0.309 | 0.308 | 0.304 |
| Macaque A · events per electrode | 1.278 | 1.277 | 0.860 | 0.858 | 0.852 |
| Macaque B · muscle signal, training SD | 0.284 | 0.282 | 0.219 | 0.218 | 0.230 |
| Macaque B · events per electrode | 0.306 | 0.305 | 0.301 | 0.300 | 0.287 |
| Human lifting · muscle signal, training SD | 0.313 | 0.314 | 0.289 | 0.286 | 0.274 |
| Human lifting · grip, N | 0.338 | 0.337 | 0.288 | 0.267 | 0.211 |
| Human lifting · wrist, mm | 3.279 | 3.264 | 2.939 | 2.960 | 2.687 |
| Finch B1 · sound energy, training SD | 1.280 | 1.244 | 1.005 | 0.994 | 0.876 |
| Finch B1 · events per electrode | 3.142 | 3.164 | 3.073 | 3.069 | 3.073 |
| New HVC finch · sound energy, training SD | 0.823 | 0.812 | 0.728 | 0.716 | 0.745 |
| New HVC finch · cluster summary, training SD | 0.394 | 0.340 | 0.250 | 0.228 | 0.285 |

## What the study can establish

The new-bird test used all available scored recordings from one previously unused bird. Many overlapping forecasts can come from a single song. A large number of forecasts from one individual cannot show how reliably the model will adapt to the next individual.

The HVC collection uses units identified locally by the original spike sorter. Unit names do not carry over between animals. For that collection the model reads summaries such as the fraction of units with activity. No identified nerve cell was paired across birds. The microphone measures sound. Neither song study records individual muscle force or pressure inside the animal.

The macaque muscle files have an important timing limitation. The original authors smoothed the muscle signals using samples on both sides of each moment and scaled them using the whole recording session. An earlier value in those files can therefore contain information from later in the session. A device working live would need a new test with processing that uses only earlier samples. Scalp electrodes in the human study can also pick up movement and electrical signals from muscles.

## Use a different recording or run the model offline

To try your own recording, expand Use a local recording, download an example and preserve its source, time fields and units. Replace the history with measurements from compatible instruments. The browser reads the file locally. It cannot infer electrical activity from a camera image with this model. The game’s C motion recorder has a separate image-based forecaster for visible body landmarks.

For offline use, extract NeuroTranslate-Joint-Movement.zip and start Open movement forecasts for your operating system. Keep the launcher open while using the viewer. Node.js runs the local browser launcher. The shared weights and Python runner are in the model folder. From that folder run `python movement.py examples/HVC.json`. The output contains one forecast per supplied time.

For a training copy, extract NeuroTranslate-Joint-Training.zip and run `python training/train.py --output my-fit` from the extracted folder. The destination must be new. It keeps the joint weights and five separately fitted comparisons. For the original recurrent model, download NeuroTranslate-Joint-Research.zip and obtain the publisher model separately. Read Technical guide for the native training command and the tested software environment. [Publisher Research Edition](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

After a compact fit finishes, stay in the extracted Training folder. Run `python movement.py examples/HVC.json --compact-fit my-fit --method shared`. The result names the fingerprint of your newly fitted weights. Use --method isolated to try the model trained only on the recording system in your file. You can supply your own compatible recording in place of the example.
