# Simple

## Run a recorded forecast

Extract the model ZIP, open a terminal in the extracted folder and install the listed Python packages. The sample shows the right hand during a soft-toy grasp. The second command makes all three forecasts from its nine recorded images. In the output, slot 5 gives the estimated average force across the five fingertips, in newtons. If you work from the Git repository, add --fetch-vision once to obtain the verified image weights included in the complete model ZIP.

The tested computer ran Linux with Python 3.13.15. Use Python 3.12 or later with compatible packages. The launcher named for your operating system runs the same example. You can open the visual study in a browser without installing the training software.

On Linux or Windows with Python 3.13, first install the CPU build with the command below. On a Mac with Apple silicon and macOS 14 or later, the same index provides a native wheel. Then install the remaining requirements and run the example. Windows can use py -3.13 in place of python. The recorded viewer also opens on computers without a compatible training wheel.

~~~sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.14.1
~~~

~~~sh
python -m pip install -r requirements.txt
python predict.py --file example.npz --source gala --side right --mode rgb
~~~

## Refit the model

The numerical training ZIP contains fitting and development data. The command verifies its fingerprint, selects the number of passes using development recordings and writes the new weights to the chosen working directory. The next command runs that fit’s attention prediction. The shipped blend is specific to its released weights. Keep each fit in a separate folder.

~~~sh
python train.py --fetch --work training-run --variant dino-low --threads 2
python predict.py --fit-dir training-run/model/fits/dino-low --file example.npz --source gala --mode rgb
~~~

For a local training ZIP, replace --fetch with --data PATH/NeuroTranslate-Camera-Contact-Training.zip. [Input columns](INPUTS.md) and the [machine-readable schema](input-columns.json) give the original feature, units and missing-data convention for every slot.

## Try the recording

Choose a video and press Play. Open Follow an image point and select a small spot near a clear edge, such as the corner of the glove. The cross shows the last accepted match. The numbers tell you how far it moved across the image compared with the starting point. If the spot disappears, choose it again when it becomes visible. Stop the video to replay the accepted positions.

Choose a hand and a time in the excerpt. Camera image only makes a forecast from earlier frames and the name of the hand. Reveal the later sensor reading to see how hard that volunteer was pressing three tenths of a second later. Try repeating the last touch reading, or include earlier readings from the sensors. The model sees touch values only in the modes that include them.

Selecting a forecast pauses the video on its camera frame. The glove publisher estimates that the camera and glove clocks may differ by one or two tenths of a second. For the soft toy and shirt, each fingertip wore a sensor that measured the force pressing straight into it. The displayed number is the average of those five forces, in newtons. The tabletop recording used a glove with 80 small sensing cells on each hand. Its number is the average reading across those cells, in the instrument’s own units.

## Follow a point with your camera

In NeuroSurge Full or Lite, press C and open Follow an image point. You can also press F and choose Follow an image point. Start the camera or play a local video. Once the picture is moving, select a spot with the mouse or touch. For a keyboard selection, focus the point view, move the cross with the arrow keys and press Enter. Shift makes the arrows move farther.

The tracker compares the light and dark pattern around the spot in consecutive images. It checks that it can follow the match back toward the starting position. It stops showing a measurement when the match is lost. Horizontal and vertical distances are percentages of the displayed image. They depend on camera movement and distance as well as on the body. After stopping the source you can replay the point positions, including by typing “replay my point trace” in F. The game keeps the current trace in memory.

In a separate test the computer was given exact starting coordinates on ten people’s hand recordings. After four tenths of a second, 1,690 of 3,314 eligible points were still being followed. Keeping the last accepted location when tracking failed gave an average error of 27.43 pixels, compared with 41.14 pixels for leaving the point at its start. The improvement averaged 13.72 pixels, with a 95% range of 11.11 to 16.12 across people. We scaled the long edge to 640 pixels for comparison. All ten people improved. Three points gave poor estimates of index-finger bend, with 34.61 degrees of error compared with 14.77 for keeping the starting angle. Among just the points the tracker could still find, the average error was 7.19 pixels. Your own starting click adds an error that this test did not measure. On the gloved volunteer in the videos, the ordinary hand detector found a hand in only two of 12,314 sampled frames. None of the 6,442 times set aside for checking force had enough consecutive hand readings.

## Read the model results

The study combined 72 OpenGraph recordings from two dates, 37 Galafinger recordings from one person, and 199 PsiBot SynData clips across eight tasks. PsiBot recorded 256 tactile channels per glove. We kept the original units and withheld readings when the file contained no tactile block, or when that block had yet to show a real signal in the current clip. Of 54,302 possible hand readings, 49,243 qualified. In 4,498 cases the file contained no sensor block. In 561 more, the block had yet to show a recorded signal. New tasks and dates test different kinds of change. They do not establish how well the model adapts to a new person.

The model uses nine images or sensor samples, one tenth of a second apart, and predicts 100, 300 and 600 milliseconds ahead. A previously trained image model, DINOv2-Small, describes each frame. The selected version passes the sequence through the same two attention blocks twice. It learned 95,572 weights for this part of the prediction. The input images were 96 pixels wide and 54 high. The encoder read them at 126 wide and 70 high. Resizing changes how the image is sampled. It adds no new camera detail. When choosing model settings, each usable reading counted within its recording. In the final test both hands had equal weight even when one supplied more readings. The development examples also determined when to combine the learned prediction with simpler ones.

For average touch in the five OpenGraph test recordings from the first date, the camera’s 300 ms error was 42.62 units. A typical reading from training gave 114.11. On the second date, across 44 recordings, the figures were 108.88 and 131.20. The camera model knew which hand was being studied. A typical training reading specific to each hand already scored 115.21 on the second date. Repeating an actual touch reading scored 28.04, better than the 35.29 from combining sensors and video.

On the unfamiliar Galafinger tasks, the camera error was 0.561 newtons compared with 0.472 for a typical training force. On PsiBot’s two unfamiliar tasks, the errors were 3.818 and 4.821 in that glove’s units. Repeating a touch reading there scored 0.595. The pictures helped more on some objects and instruments than on others.

A separate study recorded 21 people pressing an index finger against a pressure pad or moving it above the pad. We compared our camera score with the later measured force on the pad. Out of 2,550 scheduled forecasts in 126 recordings, 2,479 had a matching reading and 719 were at or above one newton. In each of the 84 recordings that crossed the threshold, we counted how often a high reading scored ahead of a low one. We averaged the scores for each hand and then across people. The result was 54%, with a 95% range of 51% to 57%. A simple rule based on how still the image was got about 65% right on the same comparison. The model scored about 11.4 percentage points below stillness, with a 95% range of 5.2 to 16.5 points below. A different comparison grouped each person’s recordings for the same hand before scoring. The scores were then 53.0% and 54.8%, respectively. Grouping this way allows comparisons across separate trials. The personal camera therefore displays point motion. The load values you can reveal come from the recorded studies.

## Rotate the digital hands

The second view plays four seconds from one of the reserved PsiBot tasks. Drag to rotate the two digital glove mechanisms. You can also use the arrow keys, move the time slider and hide either hand. The source maps a volunteer’s movement to 30 moving joints on each digital hand. We checked the ten digital fingertip positions against the positions supplied by the source at every displayed time.

The model shows what the recorded glove mechanism did. It has no information about tension in an individual muscle. The study download contains the compact 3D model. A higher-detail version with the same movement is available on the release page.

[Open the study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/camera-contact/) · [Sources and licences](NOTICE.md)
