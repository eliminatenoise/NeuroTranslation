# Reading a hand grip

[Seven-person muscle forecast comparison](held-muscle/SIMPLE.md). The fixed checkpoint was evaluated on 1,302 trials, with mean error 0.3288 for the recurrent update, 0.3335 for compact and 0.3096 for the last reading.



## Read a muscle on the virtual arm

A sensor on the skin picked up electrical signals from each named muscle. Choose Biceps under Muscle electrode, then press Play. Watch the front of the upper arm and the number beside Muscle reading. Two times the resting signal means that the signal in those 50 milliseconds was twice its usual size before the go light.

Choose Compact model forecast to see its estimate for the next fifth of a second. The line under the number gives the time when the model made the estimate and the time it predicts. Choose Reveal later recording to see what the electrode actually measured for that forecast. The colour reaches its deepest orange at six times the resting signal. The number can go higher.

For one instant you can compare six ways to forecast the same recording. Choose either research model under Show on the arm. The clock moves to 1.20 seconds after the light. All six methods predict the muscle signal at 1.40 seconds. The six numbers in the comparison were calculated in advance. Above them, a separate compact model runs in your browser when you change its inputs. One research version learned how to read the large model’s output. The other also changed weights inside that model. The blend compresses the signal sizes with a logarithm, then combines three parts of the last reading with one part of a linear forecast that uses both scalp and muscle electrodes. It converts the result back to multiples of the resting signal for display. Two further forecasts use the muscles alone. One holds the last reading steady. The other uses a linear model fitted to the recent muscle readings. Use Show recording at 1.40 s to see how close they came.

The same electrode can cover several parts of one muscle. Choosing Biceps colours its two heads together. Choosing First dorsal interosseous gives you a number. The atlas combines this hand muscle with its neighbours, so they stay grey. The shape comes from a separate reference body. The recordings give the size of the electrical signal. They cannot tell us exactly how much force the person applied.

In NeuroSurge, press F and enter “replay whole hand with biceps”. The player and mirror replay the grip and show the current reading on the selected muscle. To choose from all 13 electrodes, enter “show recorded grips”, select a muscle and press Replay on player and mirror. The source hand stays in the caption when you choose a different virtual hand. Use Stop grip replay to take control again.

Choose a grip and press **Play**. A person saw a light, reached for a target and pulled it a short way up a rail. This viewer places the readings from that one action on a common clock. The three examples come from three people whose recordings were kept for testing. [Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grips/)

## Follow the two switches

Start with **Thumb and ring finger**. The light comes on at zero seconds. This participant first touched the target 0.978 seconds later. At 1.262 seconds, the target reached the top of the rail. A pressure sensor recorded the first event. A switch at the far end of the rail recorded the second. Choose **First contact** or **Top of rail** to jump to the first displayed sample at or after the event. The source line gives the exact time in milliseconds.

The fingers on screen illustrate the grip. The experimenters knew which grip the participant used, but they did not track individual finger joints. To illustrate a pinch, we bend the thumb and the chosen finger toward opposite sides of a virtual target. The narrow square insert on the original apparatus was 45 mm across. The whole-hand target was 95 mm across. Real hand shape, finger posture and force can differ even when two people touch the same object.

## Read one scalp site and one muscle

The dots mark 62 places on a reference head where scalp electrodes can be positioned. Select a site, then drag the head or focus it and press an arrow key to turn it. Blue indicates a voltage below that electrode's quiet level. Orange indicates a voltage above it. The colour reaches its strongest shade at three times the usual size of the electrode's quiet fluctuations. The trace gives the value even when the colour has reached that limit.

Select **FDI · First dorsal interosseous** to follow a muscle between the thumb and index finger. One large electrical reading can cover many rapid voltage changes. We square those changes, average them over 50 milliseconds and take the square root. That gives a measure called RMS. A reading of two means twice that channel's quiet RMS level. It does not tell us how much force the muscle exerted. The experiment also recorded two electrodes near the eyes. Select **Eye electrodes** under Model input to test what those signals tell the model.

## Read a forecast

Set the time to 1.20 seconds. The model reads the preceding 0.40 seconds and estimates what will happen by 1.40 seconds. The event percentages apply while the corresponding event is still ahead. Once the switch has closed, the viewer shows that it has closed. You can choose a grip in the event menu to see how that assumption changes the two event estimates. The three percentages under **Inferred grip** are calculated from the selected sensors without that assumption.

Choose a muscle, then **Reveal measurement**. The two numbers compare the model with the later recording for that same muscle. Both use a logarithm to keep unusually large signals from dominating the scale. The graph above them keeps the easier-to-read ratio to baseline.

## Use either hand in NeuroSurge

In Full or Lite, press **F** and enter `replay thumb and ring finger`. The player and mirror perform the illustrated grip on the recording's clock. Enter `replay left precision grip` to choose the other virtual hand. A small readout follows the original recording even when you switch the illustrated hand. **Compare recorded hand grips** in the command box opens the viewer. Choose a grip and a hand, then **Replay on player and mirror** to return to play. The **C** controls open the separate live-motion interface. Select **Start camera** when you want to use your own motion.

## Run a saved model or fit your own

For the browser, open the online viewer or extract the viewer ZIP and use the launcher named for your computer. The launcher uses Node.js and prints a local address. For the Python model, open a terminal at the top of that extracted folder, type `cd model` and press Enter. Install the listed packages with `python -m pip install -r requirements.txt`. Type `python forecast.py` to run the included sample. A new input file has eight rows of earlier sensor readings, a laboratory number and a forecast time in milliseconds. The included `example.npz` is a working example.

To fit the model, extract the separate training download. From the same model folder run `python train.py --packets /path/to/NeuroTranslate-Grip-Training --out my-fit.safetensors`. Use the path to the folder containing `INDEX.json`. Training writes the fitted values and a small record beside them. Run `python forecast.py --weights my-fit.safetensors` to try your own copy. The directly downloaded GitHub model folder already contains `forecast.py`, so you can run the Python commands there.

The output gives muscle values in a common list of 15 slots. The first study records the first 13. The second records five, and an unreliable channel can be marked unavailable for an individual. The output lists each source muscle and its slot. The second study has no recorded three-way grip category.

## Read the test results

In the new study, four people supplied 420 test trials. At 1.2 seconds, muscle readings identified the performed grip with 57.8% accuracy after giving each person and grip equal weight. Scalp readings gave 33.5%. Using both gave 57.8%. A simpler linear model reading the muscles gave 60.6%. With three equally weighted choices, guessing gives 33.3% on average. Of the 361 trials with contact times, the hand had already touched the target in 236 by 1.2 seconds. These percentages describe the four-person test, including trials where the contact switch time was missing. They do not establish what someone intended before moving.

The switch on the object was particularly informative. Once we included the time since contact, a simple forecast beat the combined scalp and muscle model for arrival at the top of the rail. A different laboratory also tracked the wrist. On its three test participants the compact model, using the earlier movement and grip-force readings, missed the wrist's position 0.2 seconds later by 9.79 mm on average. Guessing that the wrist stayed still missed by 25.29 mm. That experiment recorded the start of the lift from a support. The end of the rail belongs to the first experiment.

The compact model has 60,657 values that it can adjust during training. It takes eight readings spaced 50 milliseconds apart and learns which earlier readings to attend to. It also compares two bands of scalp activity, 8–13 and 15–30 cycles per second. They describe the signal recorded at an electrode. They cannot locate an individual neuron. Thirteen people in the two laboratories supplied 2,368 trials for learning. Three different people supplied another 534 trials for choosing a model. The seven test people took no part in those fits. Three of them had appeared in earlier WAY tests of other tasks.

Adding signals can make a forecast worse. The mixed-signal grip result was 58.5% when scalp readings came from the wrong trial of the same person, and 57.8% with the correct trial. The contact switch also gave a smaller lift error than either the clock or the combined muscle and scalp signals. On the usual probability-error scale, the switch scored 0.0708, the clock 0.0917 and the combined signals 0.0788. We count an event only while it is still ahead and only when its time is known.

The full recurrent model made a separate muscle forecast on 126 trials. This model can pass the same observations through its internal layers more than once. We tried one, three, five and seven passes. Five worked best among those options on the development recordings. Keeping its internal weights fixed and fitting an output gave 0.3754 error on the held trials, compared with 0.3510 for the compact model. For WAY grip force the mechanical forecast missed by 0.530 newtons, compared with 0.546 when repeating the last force. Using all recorded signals gave 12.25 mm wrist error and 0.604 newtons force error. These comparisons keep each reading paired with its own trial. The technical guide gives the precise scoring rules. [Technical guide](TECHNICAL.md) · [Recording and anatomy sources](NOTICE.md)
