# NeuroTranslate 0.0 joint alpha

One checkpoint reads a short history and forecasts the next measurement. Choose the task, change a channel and run the model again. The task specifies what each channel measures and which units come out. An input layer and a readout belong to each task. All tasks update the same temporal encoder during training.

**Start with the demo.** Extract the entire ZIP. Use Python 3.10 or later with NumPy installed in the same Python environment. Run `python -m pip install numpy` if needed. Open **Demo on Windows.cmd**, **Demo on macOS.command** or **Demo on Linux.sh**. If your desktop opens the launcher as text, run `python joint_demo.py` in the extracted folder. Use the Python that has NumPy installed, for example `py -3` on Windows or `python3` on macOS and Linux. After setup the demo runs offline. Keep its terminal open while you try the model.

The demo starts with invented readings. In the **Command box**, enter “Predict the next movement of the tracked point.” If the task changes, choose **Load invented example and forecast**. Five camera frames describe the point. The example asks how far it will move horizontally and vertically in 120 milliseconds. The signs give the directions along the camera axes. One unit is the body radius, calculated from the spread of the tracked points in the last frame.

The [camera tests](joint_alpha/README.md#what-held-recordings-showed) asked for movement 120 milliseconds ahead in 13 animal recordings and 200 milliseconds ahead in one separate locust recording. Each comparison used the nearest later frame within 40 milliseconds of the requested time. Neither test measured accuracy for a human wrist. The demo has no later measurement to check the forecast against.

To try the game, enter “Raise the avatar’s left hand above its left shoulder” to propose an action in the separately mounted game. The local phrase matcher distinguishes these requests. The command box asks before changing tasks. Choosing a task from the menu loads its invented example immediately. Save any edits first. The [optional 22,713,216-parameter sentence encoder](joint_alpha/TEXT-INPUT.md) can propose the same task locally. Its separate language weights are downloaded only if you choose to install them. Paste its JSON output under **Use a local language-model proposal**. The seven-task model uses its 21,445 trained parameters to make the forecast. A simulated hand goal opens in a separately supplied [compatible local game](joint_alpha/GAME.md).

For a terminal forecast run `python predict.py` or choose a task with `python predict.py --example TASK`. Run `python predict.py --list-joint` for the channel order and units. In **Use your own input**, choose **Save this input as JSON**. The file keeps the input values without their source. When you load it again, a match means the readings and any candidate choices equal the invented example. Equal values cannot tell you how someone obtained them.

Run `python predict.py your-input.json` to replay a Demo input. The Touch study also accepts Demo inputs. To repeat a Touch study forecast, run `python predict.py --touch your-input.json` even if the file began in Demo. Compare the printed checkpoint fingerprint with the one below the browser forecast. [Measured results, comparison fits and training recipe](joint_alpha/README.md) · [First-use guide](https://eliminatenoise.github.io/NeuroTranslation/joint-alpha/).

## Walking force

Give the model a fifth of a second of readings from named muscles and a plate in the floor. It estimates whether that plate will start carrying load in the next tenth of a second. It also estimates the sum of the vertical force readings over that interval, multiplied by the time between readings. These two new outputs are available alongside the joint model’s existing tasks. Try them with the invented readings before bringing your own. [Run the walking force experiment](recorded-force/README.md)

## Fingertip touch

Open **Touch study** for your operating system. A plate slides under a fingertip. Give the model earlier plate forces and spike counts from one sensory nerve fibre to forecast the number of spikes 20–40 ms ahead. The example in the demo is invented. All eight tasks use one checkpoint in this edition. The original seven-task demo opens with the **Demo** launcher.

Run `python predict.py --touch --example human_touch_afferent` in a terminal to try the same forecast. [Study results](https://eliminatenoise.github.io/NeuroTranslation/touch-feedback/) · [Source data and model](joint_alpha/touch/README.md)

## Earlier movement and spike forecasts

A camera can follow a paw, a wing or a line of points along a worm. Where will those points go next? Run `python predict.py first_use_body/example.json` with the saved mixed-species fit. One frame holds a visible point still. Five frames can forecast movement. [Use your own points](first_use_body/README.md)

Which recorded neuron fires next? Run `python predict.py next_neuron_prediction/example.json` on a counted spike history. Each local unit gets a probability, including units that have not yet fired. The coefficients were fitted on one rat and replayed on a second. [Use your own spike counts](next_neuron_prediction/README.md)

Install Python 3 and NumPy (`python -m pip install numpy` in your Python environment). Open the **Run forecasts** launcher for a joint example, or pass it a study’s input file from a terminal. The existing **Open** launchers open the results page. [Linux](Run%20forecasts%20on%20Linux.sh) · [macOS](Run%20forecasts%20on%20macOS.command) · [Windows](Run%20forecasts%20on%20Windows.cmd)

Which wrist should a model follow when the annotated reach switches sides? Give it fifteen earlier frames of both arms. It builds a frame from the shoulders, forecasts each wrist eight and fifteen frames ahead, and puts the points back into the original camera image. Run `python predict.py cross_person_wrist/example.json` on an invented reach. Compare the linear forecast with a Transformer that can see both arms, block the other arm, or replace it with an earlier one. [Use the cross-person wrist model](cross_person_wrist/README.md)

Where will the two wrists go in the next half-second? Feed the model fifteen earlier camera frames and eight earlier voltage traces. Run `python predict.py bilateral_wrist/example.json` for both forecasts in image pixels. The public weights and histories come entirely from simulated movements. The same command accepts a locally fitted AJILE12 model and case. [Run the model, understand its limits and reproduce the example](bilateral_wrist/README.md)

What does one rule learn from wrist motion and pelvis motion? Compare shared and study-specific forecasts, then rotate the same history to explore how its axes affect the answer. [Open the cross-limb controls](cross_limb/index.html) · [Inputs and fitting instructions](cross_limb/README.md)

Does a walking forecast carry over to standing? Compare leg-muscle amplitudes and all 32 future pelvis positions. [Try the training-data controls](muscle_motion/index.html) · [Use measured inputs and reproduce training](muscle_motion/README.md)

A visual scene rotates during walking. Compare how motion, scalp voltage, eye and muscle signals forecast the next 125 ms at the sacrum and head. [Try the signal controls](visual_balance/index.html) · [Use measured inputs](visual_balance/README.md)

Turn an invented walk in the laboratory, switch its instruction and compare pelvis and heel forecasts. [Try the walking directions reader](walking_cues/index.html) · [Use your own measurements](walking_cues/README.md)

Where will the heel go, and what will the floor plate read? Try a 100 ms walking forecast, then see what happened when four outputs had to share two learned numbers. [Open the offline model](heel_force/index.html) · [Methods and measurements](heel_force/README.md)

Does shin muscle voltage improve a forecast from a fixed pedal? Test invented signals and compare the three supported groups of original recordings. The planned two-person test remains incomplete. [Try the model](pedal_load/index.html) · [Measurements and source](pedal_load/README.md)

Forecast the change in a muscle bundle’s tracked length over ten tracking steps. In 4 new people, adding the bundle’s angle changed mean absolute error from 0.226 mm to 0.219 mm. [Try the ultrasound model](muscle_tracking/index.html) · [Read the methods and original sources](muscle_tracking/README.md)

How far will a sensor strapped to the back turn in the next tenth of a second? In the three new people with four documented orientation components, the shared encoder’s mean absolute error was 0.376° using motion and 0.385° after adding both back electrode arrays. [Try the model](back_rotation/index.html) · [Study and source](back_rotation/README.md)

Can a voltage at the axilla improve a forecast from a neck electrode? In six people outside training, the latest neck reading missed by 8.09 µV on average. A model using the neck, scalp, thumb and heart readings missed by 7.77 µV. Adding the axillary recording gave 9.65 µV. [Run the electrical forecast](cervical/index.html) · [Read the methods and results](cervical/README.md)

Can early scalp signals improve a forecast of right-arm movement? In 210 new trials from five people, adding six scalp sites to a correction based on the arm lowered scaled error from 0.49777 to 0.49628. Substituting another repeat’s scalp readings gave 0.49675. The extra scalp information missed both prespecified tests. [Try the corrections](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/#early-signals) · [Run the model and read the full comparisons](scalp-residual/README.md)

The right-arm model now has a fit from seven people and a separate first-run correction for a new person. On five people kept out of fitting, the group model cut the original one-person model’s average error by 36%. A simple group median for each instruction did better still. [Try the transfer study](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/#arm-transfer) · [Full scores and local program](arm-transfer/README.md)

Choose one of seven right-arm instructions and see how the model expects an elbow sensor, a forearm sensor and a glove to change. Across three runs from one person, knowing the instruction improved the shared model’s forecast. The cue alone gave the closest prediction on average. [Try a cued movement](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/#cued-arm) · [Compare the measurements and fits](cued-arm/README.md)

Follow one spot on the body for 400 milliseconds. A new forecast uses its last nine positions to estimate where it moves over the next 200 milliseconds. On 46 body locations withheld during fitting, its average miss was 31.00 mm. Continuing the last velocity missed by 43.29 mm. The strongest comparison reached 28.73 mm. [Try the point forecast](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/#point-motion) · [Measurements and code](point-motion/README.md)

When the right heel lands on a force plate, how much load will that plate record ten camera frames later? On 16 test walks from eight people, adding leg-electrode readings to the shared movement model reduced its average error from 93.93 to 85.18 newtons. The uncertainty includes no improvement. A simple linear model using the same measurements reached 82.04 newtons. All test targets came from loaded plates. [Try the right-foot forecast](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/#right-plate) · [Run it locally and inspect the results](right-plate/README.md)

The same checkpoint now forecasts the turning moment about both knees from four seconds of joint angles. A new task-trained calculation improved average error, though the advantage varied across three test walkers. [Try the knee-moment reader](https://eliminatenoise.github.io/NeuroTranslation/knee-moment/) · [Model, units and results](load/README.md)

Give the model four seconds of knee angles from one walker, a short wrist history or a movement record from a rat. Choose the input to match the measurement you have. The same checkpoint supplies all three tasks. For the knees, reusing the trained encoder gave 3.465° of error. Training a separate Transformer to correct stride replay gave 2.679° on the same previously studied walkers. [Compare both knee forecasts](https://eliminatenoise.github.io/NeuroTranslation/knee-stride/) · [Run the knee model](knee/README.md)

## Can a model that forecasts distance also forecast a wrist angle?

A person steers a cursor by bending their right wrist up or down and tilting it from side to side. Two encoders on the pointing device measure those angles. Given the last half-second of wrist motion, where will it be a quarter-second later? Do electrodes on the forearm or scalp help?

The same computer model already forecasts the straight-line displacement of a human wrist or a tracked rat. We kept the part that reads changes over time and taught it to accept the pointing recordings and return two angles in degrees. The original wrist and rat settings still return a single straight-line distance in centimetres. The three experiments have different subjects, instruments and targets. They share model weights. [Frozen study plan](protocol.json)

## Does the timing of a rat’s firing sharpen a distance forecast?

In three other rats we paired the camera with spike counts from the hippocampus and prefrontal cortex. Giving the shared model correctly timed firing lowered its average error from 2.805 to 2.778 cm. Only one rat beat both movement alone and the same model with firing taken from an earlier trip. A scrambled encoder reached 2.763 cm with the same fitting procedure. Run a real example with `python predict.py population/example.json`. The result is a distance in centimetres. The new comparison uses three animals already seen in an earlier benchmark. [Rat results, example and reproduction](population/README.md)

## What if we correct the forecast?

First forecast the wrist angles from motion alone. Then use the forearm recordings to correct the shared model’s estimate. Error fell from 4.503° to 4.054°. A matched correction using only wrist motion scored 4.175°. The earlier wrist-specific convolutional network with its own forearm correction still led at 3.549°. The comparison covered the same six previously studied people. Try the fitted correction with `python predict.py forearm/example.json`. [How the forearm correction was tested](forearm/README.md) · [Scores and participant sensitivity](forearm/results.json)

## What the six people showed

We fitted a new input and output for each set of measurements. In turn, five people supplied the fitting examples and the sixth supplied every test example. Each person counts equally in the error below. A smaller error means a closer forecast.

| What the wrist model gets | Earlier distance-trained weights | One set of random weights |
| --- | ---: | ---: |
| Wrist angles and time since the cue | 4.503° | 4.268° |
| Wrist angles, cue and forearm EMG | 4.291° | 4.282° |
| Wrist angles, cue, forearm EMG and scalp EEG | 4.491° | 4.391° |

Adding both electrical recordings changed the earlier model’s error by just **−0.012°**. Three people improved. When we left one person at a time out of the summary, the difference ranged from −0.087° to +0.069°. The forearm alone had more to offer. Adding it reduced error by 0.212° and helped five of the six people. Adding the scalp channels to that fit raised error by 0.200° and hurt all six. [Errors by axis and paired comparisons](results.json)

Now keep the wrist history fixed and give the fitted model forearm measurements from a different trial at the same point after the cue. Its forecast moved by 2.723° on average in the root-mean-square sense. Its error against the real wrist rose by 0.815°. Swapping the scalp signal in the full model moved its forecast by 1.278° and raised error by 0.096°. Both streams affected the answer. Each could carry movement or contact artifacts along with electrical activity. This experiment cannot identify which component helped. [Signal-swap results](results.json)

The closest forecasts on these same rows came from an earlier wrist-specific convolutional network. Its motion forecast scored **3.618°**, falling to **3.549°** with a forearm-based correction. Repeating the last wrist angles scored 7.216°. The earlier models had different training procedures. The matched random control in the table had the same training opportunity as the distance-trained model in each row and beat it in all three comparisons. One random initialization and six previously studied people give us no evidence here that learning the two distance tasks improved the angle forecast. [Prior wrist model and fit](https://github.com/eliminatenoise/NeuroTranslation/tree/0ff78bbbd6723e49a72eeb29d93e8765079a2d40/benchmarks/wrist-forearm-correction)

## Run the models

Open the launcher for Windows, macOS or Linux to read the results offline. With Python 3 and NumPy installed, these two commands use the same packaged weights and run on a CPU. Both examples have invented inputs.

```sh
python predict.py angular-example.json
python predict.py spatial-example.json
```

The wrist-angle example should give 7.464° extension and 0.098° of tilt towards the thumb. The spatial examples should give 0.524 cm for the human wrist and 1.010 cm for the rat. To enter your own admitted measurements, follow the channel order and clock rules. [Input and reproduction guide](REPRODUCE.md) · [Sample angular input](angular-example.json) · [NumPy reader](predict.py)

## Where the numbers come from

Three sources contributed separate recordings. Human optical tracking supplied three-dimensional wrist positions for the distance task. A camera supplied two-dimensional rat positions for its distance task. The human pointing study supplied 1,879 usable trials across six people, with the two wrist encoders, four pairs of forearm electrodes and eight scalp electrodes all on the same recording clock. The old spatial predictions stayed numerically identical on the 583 human and 106 rat test windows checked. The angular model has one shared temporal block and separately fitted inputs and outputs. [Data sources and permissions](NOTICE.md)

The wrist recording stores 512 rows each second. A nominal 250-ms forecast spans 128 rows. The encoders refresh at about 100 Hz, so successive stored rows can repeat an angle. Physical acquisition delay is unknown. Six overlapping predictions per trial yield 11,274 rows. Each trial had to have all six eligible windows. An online system would have less information about which future observations will be usable. All six people previously contributed to method development. The original six reserved for independent confirmation and the separate three previously explored people stayed outside this extension. [Window construction and eligibility](wrist-source/README.md)
