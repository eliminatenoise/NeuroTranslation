# Grasp forecasts · Simple edition

## Read a recorded grasp

Choose a recording and leave the first three settings on Brain and body, Chosen on tuning recordings and Wrist displacement. The green trace shows where the wrist has been. The orange line points from its present position to where the forecast places it one tenth of a second later. A millimetre is one thousandth of a metre. The three numbers give movement along the recording system’s X, Y and Z axes.

Select Reveal measurement. The blue ring marks the wrist displacement actually measured later. Difference gives the straight-line distance between the predicted and measured endpoints. It has the same value when you rotate the view. Choose Next to move the starting time forward by one tenth of a second and hide the answer again. Axis length changes the drawing scale. Neither control changes the recording.

Choose Grip force to follow how hard the person squeezed an instrumented object. The display uses newtons and shows squeezing as positive. The force comes from the object’s sensors. Choose Muscle activity to see electricity measured at a muscle. An electrical reading can help predict movement, but force also depends on posture, load and which other muscles are active. A missing later reading appears as Unavailable.

## Change what the forecast can see

Brain signals gives the model only the recent electrical readings from the head or cortex. Body signals gives it earlier muscle readings and, for people, earlier wrist movements and grip force. Brain and body offers both. The model never gets to read the later answer when it issues its forecast.

The small tiles show how the current signal on one electrode compares with its own recent readings. Select a tile to see its eight earlier values. Tiles follow the listed channels. They show the recorded signals even when you choose a body-only forecast, so you can compare what happened with what the model used.

The people wore a cap with 32 electrodes that pick up voltage at the scalp. The macaques had 64 recorded cortical channels in these files. An event on one of those channels can reflect activity from several nearby cells. Next Neuron Prediction is the programme’s broader name for forecasting neural activity. Here its measured target is the number of events on an electrode over the next 40 milliseconds.

## Compare a guess with a measurement

Five short examples come from three people and two macaques. Each shows the second recorded trial of that individual’s first held-out recording, in time order. In the human wrist example, Continue wrist velocity assumes that the wrist keeps moving in the same direction and at the same speed. Keep the last reading assumes the wrist stays where it is. For force and muscle signals, keeping the last reading means predicting the same level one tenth of a second later.

The compact model learns patterns from the recent signals. The Research Edition also reads a summary of earlier trials from the same recording. In the first trial it has no earlier trial to draw on. The method labelled Chosen on tuning recordings was picked using separate practice recordings before any final scores were calculated. It can choose a simple rule for one measurement and a trained model for another. The line under the numbers identifies the choice.

Across the three people used for the final comparison, the selected wrist forecast missed by 2.92 mm on average. Continuing at the last velocity missed by 3.89 mm and keeping the wrist still missed by 9.30 mm. The result for grip force went the other way. Keeping the last reading missed by 0.228 newtons. The selected statistical forecast missed by 0.241 newtons. The selected method used earlier body signals for both human outcomes.

## Recognize a useful comparison

A forecast can look convincing just because movements take time. Imagine a hand already travelling steadily to the right. A rule that carries the current wrist speed forward can place the hand close to its next position without using a single brain measurement. That is the reason for the velocity choice in the menu. Compare it with the compact model on the same person, at the same instant. Try again near a change in direction. One example lets you see how the two guesses behave. A fair overall comparison includes all the later readings that the recordings allow.

The object and the wrist give different kinds of answers. The wrist can move while the person holds the object with roughly steady pressure. On those stretches, repeating the last force can work very well. An apparently small improvement in where the wrist lands cannot tell you whether a model has improved its force forecast too. Each measurement has its own score.

Muscle electrical signals have a further complication. A typical reading on one muscle or in one recording can be much larger than another. For the combined muscle score, the study measures an error against the ordinary size of the fluctuations in that channel’s training readings. This lets several muscles contribute without letting the largest voltages dominate. A smaller number means a closer forecast. You can still see the individual muscle’s value in its recorded scale when you reveal it.

## Read the limits of the experiment

The study issued 53,251 forecasts and could score 51,440 against later measurements. It used 27 recordings from the three held-out people and nine recording days from the two macaques. Predicting muscle electricity from recent body signals beat keeping the last muscle value in each person and on every one of those nine animal days. Mixing up electrode labels made the brain-only compact forecasts worse in all five individuals. The correct electrode identities carried useful information. That observation alone cannot locate the cause of a movement.

The macaque recordings included cortex and muscle readings but no continuous wrist position or object force for this study. Their released muscle signals were processed using a filter that can draw on later samples. A live user would need a separately tested real-time signal path. A scalp cap can also pick up movement and muscle artefacts. The two animal groups each contain one individual, so the results cannot establish transfer to a new animal or a new species.

The muscle-error numbers put a size on that improvement. In macaque L, holding the last muscle reading scored 0.413. The chosen method scored 0.308. In macaque X the corresponding errors were 0.320 and 0.223. For people they were 0.326 and 0.280. These numbers use the training variation of each muscle as the measuring unit described above.

Predicting the next electrical events in the macaques gave a different result. In L, both the chosen method and repeating the latest count missed by 0.875 events per electrode on average. In X, the chosen method missed by 0.308 and repeating the count missed by 0.306. Fractions make sense here because the score is an average over many occasions. Each actual count was a whole number.

To build the compact model, five people supplied fitting recordings (participants 1, 2, 4, 6 and 7). A sixth person, participant 12, supplied the recordings used to choose methods. Participants 3, 8 and 10 supplied the final comparisons. Participants 5, 9 and 11 were kept aside throughout. For each animal, the first two full days supplied the fitting data, the third day was used to choose methods, and the fourth day and later public calibration days supplied the final comparisons. The two animals had their own electrode identities. The experiment therefore tests prediction on a later day for a familiar animal.

The compact model has 76,098 adjustable numbers. Its chosen version came after 6,400 of 7,200 training updates. The Research Edition learned from up to eight earlier trials in the same recording and could reuse that information as the current trial unfolded. It tried one, three, five and seven passes through its repeated section. The initial comparison gave the same best validation score at each depth, so the supplied version uses one pass. The later training run made 24 updates and retained the sixth. Comparing the saved weights with their starting values found 128,967 changes in 48 arrays inside the original model. Those changes produced small gains on some comparisons and losses on others.

## Open the study on another computer

The viewer works in a modern browser. In either version of NeuroSurge, press F, type show grasp signals and press Enter. The recorded study opens over the game. Close it to return. In the Interoceptomics stage guide, open the movement-model stage, select Grasp forecasts and choose Open here.

For an offline copy, download the viewer ZIP, extract every file into one folder and use the launcher for Windows, macOS or Linux. The launcher uses Node.js and opens a local page. Once installed, it can play the five recordings without a connection. Open Simple guide or Technical guide from that page to read either edition offline.

The compact model can also make a new forecast from a file on your computer. Install the Python dependencies listed in the technical guide, open a terminal in the model folder and run `python grasp_forecast.py example.json --mode combined --method compact`. The output names each muscle and gives wrist displacement and object grip in their measurement units. INPUTS.md explains how to replace the example with your own compatible sensor readings.

The separate Research Edition download runs on compatible 64-bit Linux systems with at least 64 GiB of available memory. It includes the project’s trained changes and a recorded example. Get the four original base files listed in published/checkpoint.json from the pinned publisher revision in the technical guide. Keep them together and run `./launch-linux.sh --base FOLDER` from the extracted Research Edition, replacing FOLDER with their location. The model checks the files before loading. The ordinary browser viewer plays saved forecasts and requires none of those large files. [Recording collection](https://doi.org/10.6084/m9.figshare.988376) · [FALCON recordings](https://snel-repo.github.io/falcon/datasets.html)
