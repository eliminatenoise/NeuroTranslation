# Reading a finger forecast

[Forecast when part of the hand is out of view](partial/SIMPLE.md)

Twenty people wore an eight-electrode band on the forearm and moved their fingers freely. The camera tracked one hand per person. The authors’ acquisition software selected the right hand by default. Software used points on the fingers to estimate how far each joint bent. The band recorded electrical signals at eight skin locations. The wrist device also recorded changes in acceleration and rotation.

## Compare the large model's forecasts

The full model can run its middle layers several times before it predicts a hand position. Its original expert weights were trained using four- and eight-bit numbers. The local loader expands them for calculation. Open a saved forecast to try the comparison with an ordinary browser.

[Open the hand comparison](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/recurrence.html) · [Simple guide to fitting and running the full model](recurrence/SIMPLE.md) · [Publisher's model description](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

## Follow a finger through the recording

Choose **Finger angles from video** and **Blend using recent errors** in the finger viewer. Move the time slider. One hand drawing shows the forecast and the other shows the angle recorded three tenths of a second later. Change the selected finger joint to see where the forecast missed.

The blend uses three ways to predict the next position. One keeps the finger still. Another uses a straight-line calculation fitted to earlier recordings. The third uses the small attention model and adjusts to movements seen during the current recording. When the later camera reading arrives, the blend checks which method was closer for each joint. Each finger can give the three methods different weights.

Twelve people supplied the recordings used to set the starting weights. The fit tried weights in steps of five percentage points and shared two percent of the starting weight evenly among the three methods. Recordings from three other people helped choose how quickly the model should change its mind. Recent mistakes count most, with an eight-second memory setting. The 0.5° setting controls how strongly a difference in recent errors changes the weight for a joint.

Five more people supplied the test recordings. Earlier work had already examined these five. Holding the latest position missed by **11.12°** on average. The existing personalized forecast missed by **10.84°**. Keeping the three starting weights fixed throughout the recording gave **10.81°**. Letting those weights change as each new movement arrived gave **10.74°**. Every method used the same 44,694 times.

The gain over the existing personalized forecast averaged 0.097°. To estimate how much that number depends on the people included, we sampled the five people again, allowing the same person to be drawn more than once. The middle 95% of those estimates ran from a 0.085° to a 0.112° improvement. This describes these recordings. A home camera or a different group can give different results.

Press **C**, choose one or both hands, then select **Start camera**. Your browser asks for permission. If a fingertip slips out of the picture, the other joint controls can keep following your hand. The tracker can inspect a smaller part of the same camera image to find your fingers again. Your view of the game stays in place.

To compare a prediction with your movement, enable **Predict finger bends 0.30 s ahead**. The usual option is **Personalized forecast**. Choose **Blend using recent errors** to try the new model. Enable **Use the forecast on the virtual hand** to see it drive the player and mirror. The game needs observations spanning at least 0.35 seconds for its first forecast. Visible joints can continue through a partial view. It uses the positions on either side of each sample time to estimate eight equally spaced positions. A gap longer than 0.15 seconds starts a fresh history. If one hand disappears, tracking and forecasting can continue on the other. When it returns, the game collects fresh readings for that hand.

To try the recorded example, press **F** and type **play left blended finger forecast from recording 19**. This moves a virtual hand using an existing recording. Live tracking starts separately with **Start camera**.

The tracker needs to recognize which hand it sees. It accepts a single identification for that side with a score of at least 0.85 on a scale up to one. One hand has 14 joint controls in the game. The model also follows a fifteenth angle at the base of the thumb. The complete-hand method uses all 15 bends. For a partly visible hand, the panel offers holding or the trained partial-hand model.

**Record take** saves the joint movements the camera tracked, even when you choose to drive the virtual hand with a prediction. A complete take uses the original file format, version 1. A take with only some finger joints in a frame uses version 2. During replay, those gaps leave the missing joints available to the ordinary controls.

Run the example from the model folder. Each row contains 15 angles sampled every 50 ms for one hand. A `null` row means the hand was unavailable. The example contains a short artificial gap.

```sh
python blend_forecast.py forecast stream-example.json
```

To run the five-person comparison, download the prepared fitting and test data linked at the start of this guide. Extract the ZIP. Its folder is named `NeuroTranslate-Finger-Data`. Put that folder next to the script or change the path below to its location. The first command scores the published weights. The second learns the weights again and saves them in `fitted-blend.json`. The third uses your saved weights on the short example.

```sh
python blend_forecast.py score --data NeuroTranslate-Finger-Data
python blend_forecast.py fit --data NeuroTranslate-Finger-Data --output fitted-blend.json
python blend_forecast.py forecast stream-example.json --config fitted-blend.json
```

[Download the prepared fitting and test data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) · [Original finger recordings](https://doi.org/10.5281/zenodo.19453843)

## Read the two hands

1. Choose a recording and press **Play**. Twelve people supplied recordings for fitting the model and three others helped choose its settings. The five examples here come from the remaining five people. Choosing Left or Right displays those same recorded angles on the selected virtual hand.

2. The left image draws the hand from angles estimated in a later camera frame. The right image draws the hand from a forecast made 0.30 seconds earlier. Pause and choose a joint to see the difference in degrees. Drag either hand to turn it, or focus it and use the arrow keys.

3. Choose **Hold the last reading** to see what happens if the fingers stay where they are. The personalized method starts with movements learned from other people. Once a later reading arrives, it uses the error in its earlier forecast to adjust the next one. Each four-second example starts a fresh comparison.

4. Choose **Forearm electrodes** to see how much finger movement the model can predict using only the band. All eight positions refer to contacts on the band. Their readings combine electrical signals from surrounding tissue. A value of 2 × means twice the amplitude used as a reference near the beginning of that recording.

## Read a single prediction

Pause at any time and choose **Index middle**. This is the middle joint of the index finger. “At issue” gives its angle when the model made the forecast. “Recorded 0.30 s later” gives the angle the camera software estimated at the time the model was trying to predict. An error of 8° means the forecast missed that later estimate by eight degrees, in either direction.

Changing the model input leaves the original recording visible. For example, select the wrist device and the camera readings still show what happened to the fingers. The model in that setting receives only wrist movement information. Select one of the eight forearm contacts to see what its signal did at the same time. The median in the row below is the middle value across the available contacts.

The solid line follows the later camera estimate through the recording. The dashed line follows the forecast for those same times. The vertical line marks your current position. In Wrist motion, choose one of the three rotation or acceleration axes. Each number is scaled against that axis near the beginning of the recording.

## The result

The model issued 45,112 forecasts in the five held-out recordings. The camera software filled the gaps between video frames. A check on changes in those estimated angles left 44,694 forecast times for the main comparison.

Across those five people, copying the last camera reading missed the later finger angle by 11.12° on average. The personalized camera forecast missed by 10.84°. It improved on copying for four of the five people. The average gain was 0.28°. Repeatedly drawing five people from these same five gave a 95% interval from 0.06° to 0.42° for that gain. The fixed motion model already averaged 10.91°. Updating it from later frames added a further 0.069° on average, with an interval from 0.026° to 0.108°. The average still covered errors across fifteen joints. An individual joint or a fast movement can have a much larger error.

The hand drawings use reference bones. They illustrate fourteen joint rotations. The base of the thumb has a numerical reading, and the four other base joints use an approximate reference angle for drawing. The authors report a timing offset of about 0.30 seconds between the band and camera. This recording leaves the order of muscle and finger events uncertain.

Using only the forearm electrodes, the small attention model missed by 22.86°. Using the finger angles typical of the training participants missed by 24.33°. The estimated gain ranged from a 2.95° disadvantage to a 4.20° advantage in the participant resampling. With five people, either direction remains plausible.

The large model was also tested on a smaller sample of sixty forecast times. With camera angles alone, it missed by 14.64° on average. The small attention model missed by 12.53° on those same times. These figures describe those sixty examples. The five-person result above uses many more times from each person.

## Use the game

Press `F` and choose **Compare finger motion**. The recording can move either virtual hand. For live input, press `C`, choose a hand and select **Start camera**. Enable the finger forecast to compare each prediction with a later camera observation. The webcam supplies finger angles. Forearm readings in this study come from the original band.

## Fit a model from these recordings

Download and extract the [viewer and model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/partial-hand-2026-11-29/NeuroTranslate-Finger-Forecasts.zip)  and the [prepared data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) . Put the data folder beside the folder containing train.py. Open a terminal in the folder containing train.py. Install the required packages with python -m pip install -r requirements.txt.

Run python train.py --data ../NeuroTranslate-Finger-Data --output reproduced-fit --variant recurrent --threads 8. This reads the twelve fitting participants, checks progress on the three development participants and saves the selected weights in a new folder. Then run python forecast.py --fit-dir reproduced-fit for an example and python score.py --data ../NeuroTranslate-Finger-Data --fit-dir reproduced-fit --output refit-scores.json for the five held participants. Running the scoring command without --fit-dir reproduced-fit also compares the published ridge and camera corrections. Replace the data path if you extracted it elsewhere.

A variant is a different arrangement of the same small model. For example, substituting fresh for recurrent fits a model that starts without the earlier grip-model weights and uses one pass through the attention blocks. Give it a new output folder, then use that folder after --fit-dir to run the new model.[Technical guide](TECHNICAL.md) [Original recordings and data licence](https://doi.org/10.5281/zenodo.19453843)

## Run it on your computer

1. Extract the viewer download. Open the file named for Windows, macOS or Linux. It starts a small local server and opens the viewer in your browser. Node.js 18 or later is required. The viewer includes five short recordings and the compact model.
2. To forecast your own eight-frame history, open a terminal in the model folder. Install the packages with `python -m pip install -r requirements.txt`, then run `python forecast.py` for the supplied example. The first fifteen numbers are angles and the final two fields describe the same predicted forearm amplitude on two scales.
3. To repeat the study, extract the separate data download. It contains the signals used for all twenty people and the extra forearm recordings. From the model folder run `python score.py --data ../NeuroTranslate-Finger-Data --output my-scores.json`, replacing the data path with the extracted folder. The program prints the average misses for the camera methods. The JSON file also gives a separate result for each of the five people.
4. The larger Research Edition uses another package of original weights, runs five internal passes and needs much more memory. Across the three new development participants, the 24 attempted internal updates did not improve its selection score. Its released finger forecast therefore uses the earlier internal weights with a new layer that reads out finger and forearm predictions. The technical guide links its three dependencies and gives the command.
