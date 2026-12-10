# NeuroSurge Lite

Press F, open **Recordings and forecasts**, then choose Compare finger motion to replay a recording or its forecast on either virtual hand. Press C, choose a hand, then select Start camera. Enable Predict finger bends 0.30 s ahead to check predictions against later camera frames. [Open the finger viewer](../scene/src/joint/fingers/index.html).

[Play Lite](../scene/example/preview.html?edition=lite) · [Download the offline preview](https://github.com/eliminatenoise/NeuroTranslation/releases/download/neurosurge-mobile-controls-and-hand-tracking-20261211/NeuroSurge-Lite.zip) · [Open Full online](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html) · [Technical](technical.html) · [Simple](simple.html)

Both editions run the same game. On phones and tablets, both editions draw at the browser’s full pixel density. They use simpler body surfaces and lighting to reduce drawing work. The body rig, brain targets, movement controls and tutorial come from the same source.

To play offline, extract **NeuroSurge-Lite.zip**. It includes the game and one set of packs. With Node.js 18 or later installed, open the Windows or macOS launcher in `lite`. On Linux, run `sh "Play NeuroSurge Lite on Linux.sh"` from that directory. You can also run `node lite/launch.mjs` from the extracted folder. If the browser stays closed, use the printed local address in a current browser. Choose **Play Lite**. Keep the terminal open during play and press **Ctrl+C** there to stop it. [Simple player guide](../PLAYER-GUIDE.html) · [Technical player guide](../PLAYER-GUIDE-TECHNICAL.html)

The lightweight profile preserves all 611 anatomical mesh identities and their original positions. Its five mesh packs, index and body rig occupy 4,205,636 bytes. The [asset attribution index](../ASSET-ATTRIBUTION-INDEX.md), [credits and licences](../CREDITS-AND-LICENCES.md) and [decoder licence](PAKO-THIRD-PARTY.txt) identify the original work.



## Browse movements

Press **F** while playing or tap **Command**. Open **Browse movements** and choose an area, a side and a movement. Your choice fills the Command box. You can edit the words before you choose **Move** or press **Enter** to make the body move.

When you activate a motor area, the light starts at the active point and spreads outward. It fades at the edges first and then disappears at the centre. Click again to start it again. With reduced motion enabled, the glow brightens and fades in place. The game draws this effect to show simulated activity.

## Touch a screen target and compare pad pressure

Press F, open **Recordings and forecasts**, then choose Touch a screen target. Start a camera or play a local video, then select a spot with a clear edge outside the ring. Move it into the ring and keep it there for at least 150 milliseconds. A hit counts once. Move the spot outside before trying again. A saved replay shows the path with hit scoring off. The number of hits describes movement on your screen. To see how hard someone actually pressed, press F, open **Recordings and forecasts**, then choose Compare pad pressure. Choose a recorded action and camera, then reveal the later pad measurement.

[Open the pressure-pad recordings](../scene/src/joint/pressure-pad/)

## Camera movement and touch

Press F, open **Recordings and forecasts**, then choose Compare camera and touch to play one of three recorded grasps. Select the hand and the forecast inputs, then reveal the later glove reading. To follow a spot in your own video, press C, start the camera or play a local clip, and open Follow an image point. Select a spot with a clear edge. The cross shows its position. Stop the video to replay its path. If the match is lost, select a fresh point.

[Open the recordings](../scene/src/joint/camera-contact/)

## Finger movement and grip force

Press F, open **Recordings and forecasts**, then choose Compare grasp loads. Select an object, a sensor input and a forecast time. Reveal the later fingertip forces and the change in bottle height. You can replay the movement on the matching virtual hand. To compare your movement, first reveal the later recording. Choose Compare my hand movement and start a camera or local video. With the four long fingers of the selected hand visible, choose Set my starting posture. The comparison uses the change in finger bend. The forces shown belong to the recorded volunteer.

[Compare a recorded grasp](../scene/src/joint/grasp-load/)

## Finger movement and pressing force

Press F, open **Recordings and forecasts**, then select Compare finger movement and force. Move the time slider before looking at the answer. The first hand shows the prediction. Reveal the later glove reading to see how the volunteer actually moved. You can play either movement on the virtual hand. For your own hand, type “forecast my right hand” in the Command box or choose a hand in C. Enable hand forecast, then start your camera or play a local video. After stopping, “replay my right finger forecast” and “replay my right hand movement” play the most recent completed comparison. Substitute left for a left-hand recording.

[Open the hand comparison](../scene/src/joint/untimed-hand/)

## Hand instructions and finger bends

Press F, open **Recordings and forecasts**, then choose Compare glove movement. The volunteer followed a video. Select a forecast for the fingers, then reveal how far the glove actually bent. You can play either movement on the virtual right hand. To compare your own hand, reveal the recording, select the camera comparison and start your camera or local video.

[Open the glove study](../scene/src/joint/glove/)

## Scalp signals and movement cues

Press F, open **Recordings and forecasts**, then choose Compare movement cues. Read a forecast from a recorded scalp signal, then reveal the instruction the person saw. Use Play the model’s choice after recalculating to move the avatar before revealing the answer. Rehearse this cue in the game illustrates the recorded instruction. For a hand cue, Try this hand cue in C opens the camera controls. You choose when to start the camera. The camera exercise follows estimated finger bends.

[Open the cue study](../scene/src/joint/cues/)

## Wrist and ankle paths

Press F, open **Recordings and forecasts**, then choose Compare limb paths. Pick a wrist or ankle, inspect the dashed forecast, then select Show later measurements. The green path comes from the sensor. Each point is one tenth of a second apart.

For your own movement, press C, choose an arm or leg and enable Show the tracked path and forecast. Start the camera or play a local video. Use earlier camera errors checks completed predictions and adjusts the next one. In two camera studies this improved average endpoint accuracy by less than one pixel. On one system it made ankle estimates worse.

[Open the recorded paths](../scene/src/joint/paths/)

## Finger forecast ranges

Press F, open **Recordings and forecasts**, then choose Compare hand ranges to try a recording. Choose a finger joint, reveal the later angle, then advance one forecast. The five excerpts open directly in the game.

For your own movement, press C, choose a hand or both hands, and start the camera or play a local video. Turn on “Predict finger bends 0.30 s ahead” and “Show the range for a camera estimate”. Choose a middle joint, a fingertip or the thumb knuckle. Hold the whole hand in view. The range has its own forecast once a second. The optional virtual-hand control follows the method selected above it.

The model uses eight earlier camera readings to predict a bend three tenths of a second ahead. After four checked predictions for that joint, the range can use the hand’s recent errors. Losing the whole hand clears those checks. A pause or seek in a video starts a fresh history. Saved takes contain the tracked movement.

The range aims to contain eight of ten later camera estimates. In a test of people handling objects, 58 of 480 scheduled hand forecasts had enough camera history. Eight of the ten people contributed a forecast. A separate optical system could check all 58. The game camera could also check 44 of them.

On the same 44 forecasts, the range contained the later camera estimate about 78 times in 100 and the independent optical estimate about 60 times in 100. The predicted angle missed by about 10° against the game camera and 23° against the optical system. Across all 58 forecasts the optical estimate fell inside about 58 times in 100. Only one forecast came after four earlier checks, too few to tell how reliably the range adapts in these short clips.

The average coverage difference across the eight people was about 18 percentage points. Repeatedly sampling those people gave a 95% interval from 7 to 28 points lower against the optical tracker. The figures describe this group of recordings. The on-screen range estimates what the camera will report for one bend.

[HOT3D recordings and optical tracking](https://facebookresearch.github.io/hot3d/) · [EMG-Finger-Kinematics recordings](https://doi.org/10.5281/zenodo.19453843)

## Finding a hand the camera missed

Press C, choose Live camera or Recorded video, then choose one or both hands. Select Start camera or Play video. If the tracker loses a hand, you can turn on “Search smaller image regions for missing hands” while you play. The game checks smaller areas inside the same picture. It checks the next frame before accepting a new hand estimate. This takes extra time. Your view of the game keeps the framing you chose.

We tested 48 clips of ten people handling objects. Count one hand in one frame as one estimate. The search kept all 1,791 estimates the game already had and added 161. A separate motion-capture system placed 152 of the additions on the expected hand. Five were on the wrong hand, all from the colour camera. Four were too uncertain to classify. On the test computer a typical clip took 45% longer to process, using the median across clips. An object can still hide a finger even when the game shows a bend estimate for it. [HOT3D recordings and reference system](https://facebookresearch.github.io/hot3d/)

## Follow one or both hands

Press **C**, choose one or both hands, then select **Start camera**. Your browser asks for permission. If a fingertip slips out of the picture, the other joint controls can keep following your hand. The tracker can inspect a smaller part of the same camera image to find your fingers again. Your view of the game stays in place.

To compare a prediction with your movement, enable **Predict finger bends 0.30 s ahead**. The usual option is **Personalized forecast**. Choose **Blend using recent errors** to try the new model. Enable **Use the forecast on the virtual hand** to see it drive the player and mirror. The game needs observations spanning at least 0.35 seconds for its first forecast. Visible joints can continue through a partial view. It uses the positions on either side of each sample time to estimate eight equally spaced positions. A gap longer than 0.15 seconds starts a fresh history. If one hand disappears, tracking and forecasting can continue on the other. When it returns, the game collects fresh readings for that hand.

To try the recorded example, press **F** and type **play left blended finger forecast from recording 19**. This moves a virtual hand using an existing recording. Live tracking starts separately with **Start camera**.

The tracker needs to recognize which hand it sees. It accepts a single identification for that side with a score of at least 0.85 on a scale up to one. One hand has 14 joint controls in the game. The model also follows a fifteenth angle at the base of the thumb. The complete-hand method uses all 15 bends. For a partly visible hand, the panel offers holding or the trained partial-hand model.

**Record take** saves the joint movements the camera tracked, even when you choose to drive the virtual hand with a prediction. A complete take uses the original file format, version 1. A take with only some finger joints in a frame uses version 2. During replay, those gaps leave the missing joints available to the ordinary controls.

## Replay a hand grip

Press F and enter `replay thumb and ring finger with biceps` to move the player and mirror on the recorded clock. In the Command Box, open **Recordings and forecasts**, then choose **Compare recorded hand grips** to choose the electrode that colours the virtual limb. The biceps electrode covers both heads of the upper-arm muscle. **Stop grip replay** returns control immediately. [View the three recordings](../scene/src/joint/grips/index.html)

## Replay a recorded movement

Press F and enter `replay phone high knees` to move the player and mirror. In the Command Box, open **Recordings and forecasts**, then choose **Replay elbow and knee movement** to compare the measured version with a model estimate. In the C recorder, **Show estimate** reads a visible bend locally. **Start camera** opens the camera when you choose it. [Replay and instructions](../scene/src/joint/movement/bends/index.html)

## Compare recorded knee motion

Press **F** and type `compare knee movement`. Choose a recording, rotate the optical marker view, then reveal the measured knee displacement. The same study opens from **Compare recordings** under **Recordings and forecasts**. **Return to game** resumes play. [Phone and optical motion](../scene/src/joint/movement/phone/index.html)

## Compare recordings

Press **F**, open **Recordings and forecasts**, then choose **Compare recordings**, then select a human, macaque or zebra finch recording. Choose the signals, run a forecast and reveal the later measurement. **Return to game** restores your view. [Open movement forecasts](../scene/src/joint/movement/index.html)

## Birdsong forecasts

Press **F**, open **Recordings and forecasts**, then choose **Show birdsong**, or type **show birdsong** and press Enter. Choose electrodes, sound or both, run a forecast and reveal the later recording. **Return to game** closes the model. [Open the birdsong viewer](../scene/src/joint/birdsong/index.html)

## Grasp signals

Press **F**, open **Recordings and forecasts**, then choose **Show grasp signals** or type **show grasp signals** and press Enter. Pick a recording, compare the forecast with the next measurement, then select **Return to game**. [Open the recorded study](../scene/src/joint/grasp/index.html)

## Forecast in three dimensions

Press **F**, enter **forecast in 3D** and press Enter. You can also press **C**, select **Forecast a tracked point** and expand **3D motion forecast**. Choose **Start camera** only when ready. The live panel estimates movement relative to the hips. It begins with the last position. The trained model is selectable. [Open the recorded 3D study](../scene/src/joint/spatial/index.html)

## Forecast a body point

Press **C** and choose **Forecast a tracked point** in the idle live-camera recorder, or press **F** and type **forecast a tracked point**. Choose a body point and a forecast method. The two human motion options use five earlier poses. The later frame scores the result. [Marker viewer and model comparison](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/)
