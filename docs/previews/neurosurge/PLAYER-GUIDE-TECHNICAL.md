# NeuroSurge player guide

**Technical**

In Full or Lite, **Command** accepts **replay forward jump** for the recorded markers and **generate walk** for the generated trajectory. Enter **forecast in 3D**, choose **Open the recorded 3D study**, select a recording and point, then choose **Reveal later measurement** to compare the 120 ms forecast with the later optical measurement. Advance with **Play recording** or the time slider. Point, click, tap or use the landmark menu to inspect XYZ coordinates in millimetres. Labels distinguish recorded positions, forecasts, generated trajectories and the simulated walking example. Drag to rotate and use **Pan** to translate the projection.

The point ring pulses independently of the camera, frame index and source coordinates. Switch off **Pulse selected point** in the optical study or **Marker glow** in the replay, word-motion and four standalone viewers for a steady marker. Reduced-motion settings also suppress the pulse. Click or tap a word to underline it and press Escape to clear the mark. When the specimen is still, its examination light changes slowly.

The whole-body HTML file runs offline. Extract the stride-continuation, walking-landmarks or word-motion ZIP and open its page for the corresponding offline viewer. The optical study is included in Full and Lite. For its independent package, download and extract [NeuroTranslate-Spatial-Motion.zip](https://github.com/eliminatenoise/NeuroTranslation/releases/download/recorded-viewer-controls-20261203/NeuroTranslate-Spatial-Motion.zip) and open its operating-system launcher with Node.js 18 or later installed. The archive supplies the browser viewer, forecast model, recordings and source notices.

The game now loads the glove and grasp camera comparison when a player requests it. A temporary failure of that file leaves the game and the ordinary motion recorder available. In Chromium on Linux, a test server returned HTTP 503 on the first comparison request. **Retry comparison** loaded the recorded four-finger target at 300 ms without reloading the game or starting the camera. The portrait layout keeps movement controls available alongside the selected motor area’s information. In first person on a portrait screen up to 440 CSS pixels wide, the game uses the selected hand’s projected position to place the information card, including at the opening angle and during a grip. The left hand starts higher and closer to the eye. The camera retains the same eye position and lens. On a desktop, open Touch controls if the panel is closed. With keyboard focus on Grip, Space and Enter can each hold it down. If you hold both, the grip ends when you release the second key. Tabbing away from Grip also releases the keyboard hold. The left wrist follows a line angled 9° higher than in the previous release. In the tested rig, the distance from the shoulder joint to the wrist joint ranges from about 102 to 620 mm. The palm centre follows a different path as the wrist bends near the body. Explicit wrist commands stay between 60° of extension and 70° of flexion. Game menu gathers the secondary actions at the lower left. Touch controls stays available when the menu is closed. In portrait view, screens 312 to 440 CSS pixels wide show the six main controls in one or two rows at the bottom. At 320 × 568 CSS pixels with standard text, Aim and Out sit on the left, with In and Grip on the right. Activate sits above In and More above Grip. The four limb selectors sit one row higher. At 390 × 780 with standard text, Aim, Out, In, Activate, Grip and More share one row. Game menu and Touch controls sit beside the limb selectors. When the compact layout is no wider than 17 times the root text size, the two menu buttons fill the row above the six controls. The four limb selectors sit together on the left above the menu row. The area to their right stays open for touch. The menu labels and the actions inside More follow the root text size. The primary actions keep their 13-pixel labels. More opens a panel above the selectors. Close More to reach anatomy behind the panel. Each primary target is at least 44 CSS pixels wide and high. Hold Grip and tap More with a different finger, or open More first and then hold Grip. The six primary controls stay in place. If you close the panel while a direction is held, that direction stays active until its finger lifts. Dragging across More leaves the panel as it was. The same applies when the browser reports that the touch was cancelled. Holding a control delays the switch between narrow and wide layouts. Releasing the control or hiding the page lets the layout change. Hiding the page also closes More. On a wide display, the limb selector moves to the top right in first person and returns to its usual position in the outside view.

At 568 × 320 CSS pixels, the first tutorial instruction sits to the left of the ring for the left toes. Scroll inside a long instruction to read the rest. Its text returns to the top at the next step. The game hides extra labels when they would cover a target or a control.

Press **F**, type **bend my right knee then straighten my right knee** and press **Enter**. Holding Enter or the numeric keypad Enter sends the command once. Press **W** to interrupt the sequence. At 568 × 320, the step message sits beside **Game menu** and leaves **Left** and **Right** available. At 200% root text size, the two messages needed 132 and 164 CSS pixels of height in a scrolling box only 44 pixels high.

We tested both editions in desktop Chromium with simulated touch. During text composition, pressing Escape left the draft in **Command**. In ordinary typing, Escape closed the box.

We sent two simulated browser events. A pagehide event closed **More** and released the old button hold after a screen rotation. A pointercancel event for the mouse press on the first ring prevented a later release from moving the toes. Physical devices, operating system input methods and actual interruptions still need testing.

Full and Lite run the same tutorial, camera, motor-area selection, movement simulation and grasp controls. Graphics settings change how the scene is drawn. The lightweight anatomy retains all 611 sets of source coordinates in order, the joint rig and all 142 arm and brain surfaces from the detailed arm-and-brain pack. The five lightweight packs contain 349,454 triangles. The detailed packs contain 1,048,620. The packs, index and rig total 4,205,636 bytes for lightweight graphics and 5,995,969 bytes for detailed graphics. Those sizes exclude scripts, studies and the optional local camera tracker.

When an arm blocks inward leg travel, the game tries a small thigh rotation and checks the new pose against the joint ranges, contact rules and ankle alignment. The check applies during keyboard, touch and controller movement.

On phones and tablets, the drawing buffer follows the canvas size in CSS pixels multiplied by the browser’s device pixel ratio. For example, a 390 by 844 canvas at a ratio of 3 draws 1,170 by 2,532 pixels. Both lightweight WebGL and software drawing use this rule after a rotation. Mobile rendering reduces surface and lighting detail. The camera tracker has a separate input image size. **Software drawing** projects the same posed scene onto a 2D canvas with simpler shading and textures. It starts on iPhones, iPads and devices reporting 4 GB of memory or less. Other mobile browsers also use it when WebGL reports a recognized software driver such as SwiftShader. Motor-area selection and held objects use the shared game's geometry in either mode. Both downloads include the tracker for local camera input. Choose **Start camera** to use it. The Full ZIP adds the detailed mesh set for offline use. Physical iOS Safari and Android devices remain unverified.

The recorded whole-body and generated walk and run panels support orbit, screen-plane pan and magnification. Drag to orbit, Shift-drag to pan, and use the wheel to zoom. With the canvas focused, use the arrow keys to orbit, Shift plus the arrow keys to pan, plus and minus to zoom, and Home to reset the view. Camera navigation preserves the selected frame and marker coordinates.

Full and Lite show exposed anatomy with directional muscle fibres and cortical shading under a surgical lamp in a dim operating theatre. Press **F**, enter **bend my left elbow** and press **Enter** to activate a movement. The camera rotates in place as you turn. Yaw stops at the view limits and responds immediately when you reverse direction. Each visible motor-area-to-muscle connection has one lightning channel. With reduced motion off, short branches split from the advancing channel and spread from the selected tissue. The 3D renderer lights nearby surfaces from the two strike contacts. The eyes light more faintly. A grasp triggers short fingertip and toe sparks. Animation follows game time. Reduced motion keeps the connecting strands and steadier tissue light. It suppresses the local forks, grasp sparks and room glow.

Open **C · Follow movement** in Full or Lite. Choose **Full body (live)**, select a listed camera if available and choose **Start camera**. Keep the shoulders, wrists, hips and feet in frame. To calibrate each knee, hold it bent until two consecutive frames show at least 45° of flexion in the camera image. The local tracker estimates shoulder, elbow and hip motion from visible landmarks and knee flexion from calibrated image angles. Those estimates move the corresponding joints on the avatar. Full body (live) estimates each ankle’s pitch from the visible shin, heel and forefoot in a torso-relative plane and applies the rig’s −50° to +20° range.

Press **C** to open the motion recorder. Select **Left fingers**, **Right fingers** or **Fingers on both hands** under **Follow**. The tracker estimates which hand it sees. If the wrist and bases of the fingers in the full image give a clear orientation, the finger status reports which surface faces the camera. Edge-on or ambiguous views can leave the surface label blank. A partly hidden hand can give a wrong result. A file already mirrored by the camera can reverse left and right. The game displays this estimate for live camera and recorded video. Forearm rotation remains a manual control.

Body and fingers (live) estimates body landmarks and finger bends from the same captured image. With worker graphics available, a second worker can process one cropped hand while the first processes the other. The game can also check the crops in sequence. A saved take keeps the frame times and joint estimates. Open it with Import recordings in NeuroTranslate to inspect the saved angles on the same timeline.

The avatar holds the last angle for a knee the camera can no longer track. Tracking continues independently on the other side. The gap starts at the first frame without a usable knee estimate. Follow movement times the gap between image grabs. The Movement mirror panel uses the time attached to each video frame. For a frame the tracker still accepts, the processing delay does not change the 600 ms decision. Below 600 ms, the tracker applies the first angle it can estimate. At 600 ms or longer, a calibrated knee can return at any angle, including straight. The first usable frame shows **Checking knee position**. The next consecutive usable frame restores **Following** and updates the avatar. An unusable frame restarts the count. The Movement mirror and the other live knee selections require the original two-frame bend after a gap of 600 ms or more. Starting a new full-body camera session also requires the initial bend.

When the browser lists another camera and omits the selected device, **Start camera** is disabled for that choice. A blank list keeps the previous choices. Selecting another camera or reconnecting the same one leaves capture off until you select **Start camera**.

The game checks WebGL inside its pose worker. Where that context is unavailable, a page on the same site uses the same MediaPipe weights and sends the game the resulting pose estimates. Frames stay on the device. The fallback page has camera and microphone access disabled. The main game requests video after Start camera and releases the camera and tracker on Stop camera. Recorded video and timed pictures can use the fallback without opening a camera. The left-arm tracker estimates a direction and an elbow angle. When the arm leaves view or capture stops, manual control starts from the hand position the game last drew. Tracking speed depends on the browser and graphics hardware.

The optional WebAssembly kernel draws each eligible opaque triangle in one call. Ordinary Canvas drawing remains available. In matched desktop WebKit camera tests, median Lite frame time fell from 187 to 139 ms at 780 × 1,560 pixels. The 95th percentile fell from 282 to 207 ms. These tests used recorded input on Linux. Physical mobile Safari remains untested.

Pressing F during capture uses the same sample requirements as Finish take before it closes the video stream. A saved take contains tracked poses and their times. Choose Stop camera to cancel an unfinished take.

If live tracking fails, the recorder applies the same sample requirements as Finish take before closing the video stream. A usable take keeps the estimated joint positions and their times in the current tab. Use Replay take, or enter “replay my take” in the Command box. Choosing Stop camera cancels the take in progress.

If camera permission arrives while the window is out of focus, the motion recorder and Movement Forecast keep the video track disabled and unattached. Both enable and attach the track if focus returns within 15 seconds. If the wait expires, they release the track. Hiding the tab, closing Movement Forecast, or choosing **Stop** or **Stop camera** cancels setup. The game closes a stream that arrives after cancellation.

Once the video feed is active, losing window focus or hiding the tab stops the video track. The recorder applies the same sample requirements as Finish take. The usable recording stays in the current tab. Select Start camera to start another session.

**Hide camera setup** restores touch controls and keeps the live stream and a small preview active. Drag **Aim** to steer the selected limb. **Show camera setup** restores tracking feedback by limb. A full-body take stores up to eight seconds of estimated joint movement and frame times. Two accepted samples of one tracked region are enough to save a take. After **Record take**, **Finish take** stops the stream and keeps the take. **Stop camera** discards an unfinished take. When the browser reports that the camera has disconnected or its video stream has ended, the recorder keeps the poses already accepted if the take meets the same minimum sample requirement. The camera stops. Open Command with F and enter **replay my take**. Use **Named takes** to download it. In Command, enter **replay my full-body take**. Under **Named takes**, enter a name, choose **Save last take**, then choose **Download** next to it. To play that file again, choose **Open a take file** and enter **replay take named** followed by its name. Earlier camera tests used recorded colour video in Chromium on Linux at emulated phone sizes with WebGL and software drawing. Physical built-in, USB and phone cameras remain unverified.

In **Named takes**, choose **Open in NeuroTranslator**. The new tab uses the same reader as file import. It preserves the take’s elapsed clock, signed pose estimates and missing samples. The tabs exchange the take on this device. The address carries a temporary connection code. The game keeps the original take. **Download** remains available for opening a file later or in an offline copy.

The compact model issues 300 ms forecasts from eight 50 ms observations. The camera option adjusts the forecast after a later frame supplies the earlier target. The offline recording also includes eight electrical channels and wrist movement. Right and left hands retain separate finger rotations in saved takes. [Open the finger viewer](scene/src/joint/fingers/index.html).

[Open Full online](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html) · [Play Lite](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html?edition=lite) · [Simple](PLAYER-GUIDE.md)



## Touch a screen target and compare pad pressure

F → Recordings and forecasts → Touch a screen target opens the opt-in point tracker with an adjustable virtual target. An observed point must enter from outside and stay for at least 150 ms. A tracking gap or a hidden page interrupts the attempt. Replaying a trace adds no hits. F → Recordings and forecasts → Compare pad pressure opens recorded camera and pad forecasts using four elapsed 3 Hz observations. The camera layout and the later sensor map belong to the selected physical trial.

[Open the pressure-pad recordings](scene/src/joint/pressure-pad/)

## Camera movement and touch

Press F, open **Recordings and forecasts**, then choose Compare camera and touch for recorded 300 ms contact forecasts. C → Follow an image point tracks a selected 2D patch on the active camera or video. Select it by touch, mouse or arrow keys and Enter. The readout gives displacement as a percentage of image width and height. Stop the source to replay the numeric positions. Contact measurements in the study belong to the recorded glove.

[Open the recordings](scene/src/joint/camera-contact/)

## Finger movement and grip force

Press F, open **Recordings and forecasts**, then choose Compare grasp loads. Select an object, a sensor input and a forecast time. Reveal the later fingertip forces and the change in bottle height. You can replay the movement on the matching virtual hand.

[Compare a recorded grasp](scene/src/joint/grasp-load/)

## Finger movement and pressing force

Press F, open **Recordings and forecasts**, then choose Compare finger movement and force. Select the issue time and sensor inputs, compare a 100, 300 or 600 ms forecast with the later measured angles, and replay the selected movement. The pressing exercise has six calibrated sensors and a separate 14-person summary. F accepts “forecast my left hand”, “forecast my right hand” and “forecast both hands”. C starts optical input only on request. The default holds the most recent visible angle. Optional forecasts and subsequent camera estimates can be replayed on the virtual hand after capture ends.

[Open the hand comparison](scene/src/joint/untimed-hand/)

## Hand instructions and finger bends

Press F, open **Recordings and forecasts**, then choose Compare glove movement. Each retained example contains twelve calibrated joint-angle changes at 100, 300 and 600 ms. Compare archived estimates from the signal model and the text-only test, recompute the word estimate, or play the prediction and later glove samples on the virtual right hand.

[Open the glove study](scene/src/joint/glove/)

## Scalp signals and movement cues

F → Recordings and forecasts → Compare movement cues opens PhysioNet EEG at 1, 2 and 3 s after the cue. Recalculate from this EEG runs the fitted 22-electrode model. Play the model’s choice uses the recalculated probability. Revealing the task label enables a separate instruction-based rehearsal. Both actions animate the virtual hands or toes. The opt-in C hand exercise measures threshold crossings in camera-estimated bends and accepts a live camera or recorded video.

[Open the cue study](scene/src/joint/cues/)

## Wrist and ankle paths

F → Recordings and forecasts → Compare limb paths opens recorded 3D trajectories with separate 100, 200 and 300 ms endpoints. Show later measurements displays interval and endpoint errors in millimetres. Choose the recurrent checkpoint, fixed linear filter, continued recent velocity or held position.

In C, enable Show the tracked path and forecast for a wrist or ankle. Up to 24 earlier camera outcomes set a separate weight for each endpoint. Compared with holding, mean 300 ms optical endpoint errors fell by 0.265 px on MoVi and 0.121 px on SUMediPose. MoVi ankle error increased by 0.356 px.

[Open the recorded paths](scene/src/joint/paths/)

## Finger forecast ranges

Press F and enter “compare hand ranges” for the recorded example. Press C for a live camera or local video, select a hand, enable the finger forecast and then “Show the range for a camera estimate”. The compact model uses eight 50 ms samples. The centre is the current angle plus 25% of its predicted change at 300 ms. The separate virtual-hand drive uses its selected forecast method.

The range is issued once per second for ten middle or distal joints, including the thumb knuckle. Its initial joint-specific radius uses errors from three EMG-FK development participants. From the fourth returned angle onwards, the empirical 80th percentile uses eight development quantiles and up to 24 recent absolute camera errors. Outcomes enter only after their timestamp. A tracking gap above 150 ms, complete hand loss, source change or video seek clears the history. Video uses its media clock. Takes use the tracked observations.

On the previously held HOT3D head-mounted object-handling clips, the complete-hand history admitted 58 of 480 scheduled issues across eight of ten people. All 58 had an independent optical target. On the 44 with both later estimates, equal-participant mean coverage was 78.1% against the game camera and 60.3% against optical tracking, at a mean interval width of 37.3°. Mean absolute point error was 9.85° and 22.59° respectively.

The optical-minus-camera coverage difference was −17.8 percentage points (paired participant bootstrap 95% interval −28.1 to −6.6). Across all 58 optical targets coverage was 58.5%. One forecast from one participant accumulated four returns. These short clips provide little evidence about adaptation at the one-second cadence.

[HOT3D recordings and optical tracking](https://facebookresearch.github.io/hot3d/) · [EMG-Finger-Kinematics recordings](https://doi.org/10.5281/zenodo.19453843)

## Mouse and electrical activity

A virtual activation starts a light wave on the motor region and corresponding muscle surfaces. The lit area grows toward the edge and then shrinks toward its starting point. Each new press starts a fresh wave. The game draws the connection between the activated region and the corresponding muscle. With reduced motion enabled, the glow brightens and fades in place.

Pointer motion, the touch **Aim** pad and the right stick steer the selected limb. The camera turns from a fixed point in each view. The tutorial marks the next touch control in gold. On narrow screens it marks More when the button you need is hidden. Opening the extra row moves the outline to that button. Turning the screen updates the cue without starting the lesson again. In first person, the camera uses perspective. At a given screen size the lens stays fixed as you turn. In the outside view, the game uses parallel projection for the body. Each visible body receives one main electrical channel with smaller branches. The return stroke and the light at the muscle show where the channel lands. Full and Lite use the same controls and scene layout.

## Replay a camera take

Press C, choose Right arm and select Start camera. Select Record take and then Finish take. Press F, type ‘replay my right arm take’ and press Enter. While waiting for a new result, a pose expires at its capture time plus 1,200 ms. The saved take keeps that expiry when an overdue result arrives before or after the expiry callback. Accepted frames keep their original capture timestamps.

## Finding a hand the camera missed

Select a hand in the live camera or recorded-video controls. Enable “Search smaller image regions for missing hands” to run up to two additional detector passes on a frame. The tracker must locate the same wrist in a second frame before adding the estimate. It searches copies of the camera image inside the tracker. Both games keep the player’s chosen view.

In 48 held clips from ten HOT3D participants handling objects, the search retained all 1,791 original estimates. It added 161 hand-frames. Independent optical references placed 152 on the expected side, five on the wrong side and four too close to call. The colour device accounted for all five wrong assignments. Median processing time per clip increased by 45% on the test computer. The optical reference establishes side and position. A reported bend can still be an estimate of a hidden joint. [HOT3D recordings and reference system](https://facebookresearch.github.io/hot3d/)

## Forecast with a partly visible hand

Press F and enter “compare missing fingers” to open the recording. Press C, choose a hand and enable the finger forecast to try a camera. When only part of the hand is visible, the game holds each available bend. Choose “Try the partial-hand forecast” to compare the trained estimate. The panel shows the time remaining until each forecast is due and the recent error for the selected joint.

## Hand tracking and forecast sources

Live capture accepts finite hand landmarks inside the image after a unique left or right identification at a score of at least 0.85. Each available segment contributes its supported joint controls. The wrist and palm references must be available for the controls that use them. The virtual hand has 14 directly driven rotations. The complete-hand methods use 15 bend measurements, including the numerical thumb-base angle. The partial-hand method uses the available measurements and marks the missing ones. Live observations are interpolated to eight 50 ms grid times spanning 350 ms. Gaps longer than 150 ms reset the history for that hand. Wrist-guided crops and crops located from recent motion run the hand detector again on the current image. A missing hand clears its forecast history, delayed comparisons and recent errors.

Ordinary complete takes retain file version 1. Version 2 records the observed subset of hand controls at each frame. Gaps release the affected controls. The camera recorder stores tracking estimates before optional model output moves the game bodies. Full and Lite run the same code.

In either edition press **C**, select the hand or hands and choose **Start camera**. Enable **Predict finger bends 0.30 s ahead** and select **Blend using recent errors**. **Use the forecast on the virtual hand** controls whether the estimate drives the player and mirror. Press **F** and type **play left blended finger forecast from recording 19** for a camera-free recorded example.

The recent-error blend combines persistence, ridge regression and the personalized recurrent correction. The mean absolute errors on 44,694 eligible forecast times in five previously examined test people were 10.744°, 10.814°, 10.842° and 11.122° for the recent blend, fixed blend, previous personalized forecast and persistence respectively. The paired 95% interval for the recent blend minus the existing personalized forecast was −0.112° to −0.085°.

## Replay a hand grip

Press F and enter `replay thumb and ring finger with biceps` to move the player and mirror on the recorded clock. In the Command Box, open **Recordings and forecasts**, then choose **Compare recorded hand grips** to choose the electrode that colours the virtual limb. The biceps electrode covers both heads of the upper-arm muscle. **Stop grip replay** returns control immediately. [View the three recordings](scene/src/joint/grips/index.html)

## Replay a recorded movement

Press F and enter `replay phone high knees` to move the player and mirror. In the Command Box, open **Recordings and forecasts**, then choose **Replay elbow and knee movement** to compare the measured version with a model estimate. In the C recorder, **Show estimate** reads a visible bend locally. **Start camera** opens the camera when you choose it. [Replay and instructions](scene/src/joint/movement/bends/index.html)

## Compare recorded knee motion

Press **F** and type `compare knee movement`. Choose a recording, rotate the optical marker view, then reveal the measured knee displacement. The same study opens from **Compare recordings** under **Recordings and forecasts**. **Return to game** resumes play. [Phone and optical motion](scene/src/joint/movement/phone/index.html)

## Compare recordings

Press **F**, open **Recordings and forecasts**, then choose **Compare recordings**, then select a human, macaque or zebra finch recording. Choose the signals, run a forecast and reveal the later measurement. **Return to game** restores your view. [Open movement forecasts](scene/src/joint/movement/index.html)

## Birdsong forecasts

Press **F**, open **Recordings and forecasts**, then choose **Show birdsong**, or type **show birdsong** and press Enter. Choose electrodes, sound or both, run a forecast and reveal the later recording. **Return to game** closes the model. [Open the birdsong viewer](scene/src/joint/birdsong/index.html)

## Grasp signals

Press **F**, open **Recordings and forecasts**, then choose **Show grasp signals** or type **show grasp signals** and press Enter. Pick a recording, compare the forecast with the next measurement, then select **Return to game**. [Open the recorded study](scene/src/joint/grasp/index.html)

## Forecast in three dimensions

Press **F**, enter **forecast in 3D** and press Enter. You can also press **C**, select **Forecast a tracked point** and expand **3D motion forecast**. Choose **Start camera** only when ready. The live panel estimates movement relative to the hips. It begins with the last position. The trained model is selectable. In the four-view, two-person optical comparison the trained model had 130.65 mm endpoint error and the last-position baseline had 119.65 mm. [Open the recorded 3D study](scene/src/joint/spatial/index.html)

## Forecast a body point

Press **C** and choose **Forecast a tracked point** in the idle live-camera recorder, or press **F** and type **forecast a tracked point**. Choose a body point and a forecast method. The two human motion options use five earlier poses. The later frame scores the result. [Marker viewer and model comparison](https://eliminatenoise.github.io/NeuroTranslation/camera-motion/)

## Keyboard focus and aiming

Full and Lite use the same game controls. Lite loads reduced body surfaces and uses the same joint rig and motor targets. Both ZIPs include the local launcher and their edition’s mesh packs. Extract the ZIP and use Node.js 18 or later. Run the launcher for Windows, macOS or Linux from `full` for Full or `lite` for Lite.

With the game canvas focused, **Left Arrow** and **Right Arrow** select neighbouring motor areas. **Up Arrow** and **Down Arrow** change the selected limb’s vertical aim. The selected shoulder or hip moves within its available range.

Press **Tab** until the region information card has a focus outline. While it has focus, the vertical arrows scroll the text and **R** cycles from the short card to more detail, then hidden, then back to the short card. Entering the card releases held gameplay input. Select the canvas to resume keyboard aiming. To carry the mirror body, point at its head or trunk and hold **Space**. Release it to finish the hold.

The operating theatre has tiled walls, round observation windows, a surgical lamp and a trolley with a bedside monitor. The brain and mirror body begin on the same centreline as the player. The anatomy, regional markers and their hit tests use the same projection in each view. The viewport size determines the initial frame. A layout change such as turning a phone can refit it.

Press **E** to switch between first person and the outside view. Each view has its own fixed camera position. Bringing the hand closer increases its apparent size in first person. In the outside view, depth alone does not change the projected size. The information cards and limb buttons use the space available on the screen.

[Play Full](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html) · [Play Lite](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/example/preview.html?edition=lite) · [Download Lite for offline play](https://github.com/eliminatenoise/NeuroTranslation/releases/download/neurosurge-touch-guidance-20261213/NeuroSurge-Lite.zip) · [Download Full for offline play](https://github.com/eliminatenoise/NeuroTranslation/releases/download/neurosurge-touch-guidance-20261213/NeuroSurge-Full.zip)

## Input and movement

- **Resume** uses a free pointer. Drag empty space to aim on touch. **Capture mouse** enables pointer lock for relative aim. Press **Escape** to release it.

- The central aiming mark picks a motor area. Click the motor area to activate the movement. Click again to repeat it. Left and Right Arrow step across motor areas.
- **1–4** select the left arm, left leg, right leg and right arm. **W/S** move the wrist or ankle along its line to the shoulder or hip. The elbow or knee bends or straightens. **A/D** swing the line sideways. The game checks joint limits and contact. For the left wrist it also shortens a key step that would cross the edge of the aiming area. The step keeps its direction. The wrist can stop before the arm reaches full extension.
- Space grips or carries the targeted object. Drag an object to turn it or a limb to move its joint. Shift selects the item behind the default target.
- **E** switches views. The game uses the first-person eye position to guide left wrist motion in both views. When you aim down from the opening pose, the wrist stays closer to the shoulder. To keep it visible, the game sets a margin of up to 155 mm between the shoulder centre and the line of sight to the wrist. A starting pose with less clearance reduces the margin. This visual setting cannot guarantee a clear view. Curled fingers can still overlap. A move can stop when a joint reaches its limit, or when the raised limb contacts another body part.
- R changes the information shown. Activating a motor area or muscle highlights its mapped brain region and muscle. The visible connection illustrates the simulated movement mapping.
- Press Escape and open **View tutorial** to review its steps or resume or restart the sequence. Markers identify game regions or joints in view.
- Step 4 checks for at least 2.5 cm of wrist or ankle displacement relative to the shoulder or hip. The check runs while you aim and for up to 0.35 seconds of game time after the last aiming movement.

Use **Escape → Reset brain view** to restore the brain’s starting placement after moving it. A brain marker in the tutorial indicates where a Space press can take hold.

Extra sharing parameters leave the selected edition intact. An unrecognized edition opens the address error panel. It offers the default game address through **Start the game**. Dragging to aim a limb leaves motor-area taps available. With the information visible, the ring in the limb drag step appears when a press at its centre can select the chosen limb.

## Touch and controller controls

Out and In control reach. Left and Right swing the selected limb along the same axes as WASD. The selected limb is shown in the limb chips. Drag **Aim** or an empty part of the canvas to steer the limb. Tap a motor area or use Prev or Next and **Activate**. The room places the brain and the reflected body ahead of the player. The reflection uses the avatar’s model scale. Taps on the brain and reflected muscles use the displayed positions. If the screen rotates while you hold Aim, the first new touch position sets the drag origin. Your next movement changes the aim. In first person, upward aim rotates the view farther around the same eye position. The lens stays fixed. The screen edge can limit a left wrist movement before the joint reaches its limit. In portrait touch views up to 440 CSS pixels wide, the first two lessons show a ring on the named motor area. A tap that starts and ends inside the 44-pixel tutorial ring activates the cortical region at its centre. The diameter uses CSS pixels, so the physical size depends on the display. A drag or cancelled touch does not activate the ring. A tap outside the circle uses the surface under the finger. Use Tab to focus the ring and Enter or Space to activate the named region. The ordinary Activate control also counts toward these steps. Dragging across a motor area can move the body without advancing either lesson. Holding **Grip** takes hold at the aiming mark. Lifting the finger releases it. **View** changes the view mode and **Pause** opens the game menu.

The second activation can use the same motor area or a different one that moves a body part. Switch to another named limb. Long touch instructions scroll within the lesson card. Swipe the words, or press Tab to focus them and use the arrow keys to scroll. In first person, drag vertically on Aim or empty space. The wrist or ankle must move at least 2.5 cm relative to the shoulder or hip. The game checks displacement during the drag and for up to 0.35 seconds of game time after the last aiming movement.

Hold In or Out to change reach. Release it, then hold Left or Right to swing the limb. Tap More to find hidden controls. Each axis counts once the hand or foot moves at least 3 cm from its starting position for that press.

For the left arm in first-person practice, a single touch on a direction button starts slowly on an axis you have yet to complete. The target speed stays at 0.1 metres per second for 0.6 seconds of game time, then rises linearly to 0.6 metres per second at one second. Combining controls ends the slowdown. Joint limits can restrict actual travel.

Drag an arm or leg. If a square appears, start at its centre. The game checks that a touch there can select the indicated limb. The lesson counts the requested bend and turn in one drag. Their sum must reach at least 12 degrees. Joint limits can reduce the visible movement.

In first person, leave camera tracking off for the left arm and hand. Drag up on the left upper arm to raise the hand at the shoulder. The game checks the projected outlines of the hand and finger bones along the shoulder arc, allowing 6 mm for soft tissue. It can shorten the turn when a fingertip approaches the edge, even while the wrist remains in view. Drag down to bring the hand back. Use View to change the angle.

Drag Aim to put the + on the brain. Hold Grip with one finger and hold In or Out with another. Release Grip at the prompt. This step counts on release after at least 0.2 metres of accumulated carry in the simulation.

Alternatively, hold Grip and drag Aim with a second finger. At release, the combined change in yaw and pitch from the start of the hold must reach 0.12 radians, about 7 degrees. The game combines those two angle changes by taking the square root of the sum of their squares. On the next card, drag the released brain itself to turn it.

After you release Grip, the tutorial looks for a place to draw the turn ring. On a narrow portrait screen, the hand can cover the target. If the hand overlaps the brain, the tutorial can highlight Aim at least 400 milliseconds after an unsuccessful search. Drag Aim down slightly and lift your finger. The view turns about a fixed eye position. When the ring appears, drag inside it to rotate the brain. With enlarged text, the card can stack 8/10 above Skip step to the right of the instruction.

With camera tracking off for the left arm, use the W, A, S and D keys or the direction buttons to move the left hand. The game checks the wrist and points on the outlines of the hand and finger bones against all four edges of the first-person view, even in the outside view. It allows 6 mm for soft tissue and can shorten the step along its original line. Press the opposite direction to move back. The check uses the current pose. Bending or rotating a finger can still carry it out of view.

Tap View for the outside view, wait at least one second of game time and switch back. On the last card, tap Info to expand the display. Subsequent taps hide it, restore the brief display and expand it again.

On the compact touch layout, swipe up in the status panel near the top of the screen for the colour key and sources. The area details on the right scroll independently. Press Tab until the game view has focus, then Tab once more to focus the expanded status panel. Up Arrow and Down Arrow scroll it. Shift+Tab returns control to the game.

To skip the current lesson, tap Skip step on the card, or open Pause, choose View tutorial, then tap Skip step.

Vertical aim raises or lowers the selected limb at the shoulder or hip, within its available joint range. Press E to switch between first person and the outside view. A click on your own named muscle selects its limb and issues one mapped action. A click on a motor area or a mirror muscle issues the action while preserving the selected limb. The linked sites show the simulated movement.

An ordinary tap on your own hand selects the arm. A tap on a muscle also triggers its mapped contraction. The game uses the first point of contact. Where two fingers overlap, the nearer surface takes the tap. Rotate the hand to expose the other finger.

The game sums the lengths of the movements during a press. A total of 5 CSS pixels starts a drag. Release below that threshold to tap. The threshold uses page coordinates, so it stays at 5 CSS pixels when the device draws more than one physical pixel per CSS pixel.

On a phone or tablet using software graphics, the game tests the simplified triangles it draws for the left arm and its reflection. The two views can use different levels of detail.

Manual elbow flexion is limited to 150° and knee flexion to 140° in both editions. Angles are measured from straight. The available bend depends on the pose, including the hip angle. Camera tracking uses its own limits. [CDC joint range of motion study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index_1704899060.html)

Space starts the grasp on key-down. A short first tap keeps the hold until the next single press is released. Holding the first press ends the grasp on release. A double tap turns each limb once from its current side. Holding the second press for 250 ms starts continuous turns at half speed. Release freezes the current angles. Touch uses separate Grip and Turn buttons. Grip works while held. Turn starts one turn on press and switches to the same half-speed motion after 250 ms.

For a controller with the browser’s standard mapping, the left stick moves the selected limb and the right stick aims. Each stick ignores values within 20% of its centre. Use the bumpers to choose a limb, the direction pad left or right to step between motor areas, and up or down to change the vertical aim. A uses the aiming mark until you step to a motor area. Press A to activate the displayed selection. An aim or view change returns A to the aiming mark. The right trigger grips until released. Y switches views. X opens the Command box. The View or Back button opens the recorder, while Start pauses or resumes. B closes a panel or pauses play.

After a controller reconnects or another takes its place, the game waits for both sticks to return to centre and all buttons to be released. Do the same when returning from a panel or bringing the game back into focus. Disconnecting a controller releases its trigger grip. A grip still held through keyboard Space or touch remains active. Keyboard movement and mouse or touch look continue. The existing focus and game safety releases still apply. On the touch panel, **Command** opens the Command box and **Recorder** opens motion capture. Video requires a separate **Start camera** action.

## Command box and camera

During play, **F** and **C** work on the game canvas and toolbar buttons. Text fields, selectors, links and other dialogs keep their keyboard controls. During text composition, the input method handles Escape. Once composition ends, **Escape** dismisses the Command box. Escape also dismisses the recorder. Closing either panel returns focus to the canvas.

In the motion recorder, choose **Left arm from the side** or **Right arm from the side** for forward or backward arm movement. Face sideways with the chosen arm nearer the lens. The local tracker checks the face direction, torso width, landmark visibility and image detail. It measures elbow bend and the direction of the upper arm relative to the shoulder-to-hip line in the image. The virtual right shoulder uses a target from −60° to 180°, with 0° pointing down. The virtual left arm uses the upper-arm and wrist directions in the same picture plane. Live capture, video and timed pictures use the same estimate. Press **F** and enter **replay my take** or **replay my left arm take** after saving. The left comparison shows the signed image angle. Its rate uses the shorter turn across the overhead boundary. The right comparison shows the avatar target. The wrist-path study uses front-view arm takes.

- Press **F** or tap **Command** to open the Command box. Type a movement or use **Browse movements** to choose a body area, side and a movement from the game’s body map. The choice fills the editable field. Choose **Move** or press **Enter** to submit. The Command box wraps text and scrolls vertically when it fills. Finish composing any accented text before pressing Enter to submit.
- Full and Lite prefer the browser’s local US English recognizer. If the browser cannot supply local English dictation, the Command box offers the bundled Vosk recognizer where on-device audio capture and processing are supported. **Set up English voice** prepares it locally. The website loads about 44 MB from its own host. The offline archive includes these files for the supplied launcher. Native English setup can require a separate browser download. **Check voice again** rechecks readiness if offered. **Use voice** requests microphone access and places the local transcript in the editable draft. **Move** or **Enter** submits it. Typing remains available, and **Cancel** closes the box.
- **Both** applies a supported movement to the left and right joints. Enter `point both feet down`. You can also name an individual finger, thumb, big toe or the group of small toes on one foot.
- **While** starts compatible joint movements in the same simulation update. Enter `raise both arms while bending both knees`. The player and mirror use the same joint commands, and the selected motor-strip regions light up. If two movements use the same joint control, use **then**.
- **Then** joins up to four steps in order. A later step waits for the preceding movements to end. A new command or a direct movement input ends the queued sequence.
- **Repeat last virtual command** runs the last submitted virtual movement or sequence from the current pose. Its steps use the same timing and joint controls. Closing or reloading the page clears the command. **Replay my take** plays a saved recording.
- **C** opens the motion recorder in the hosted Full and Lite game. **Movement forecast** opens the Movement mirror. You can also open it in the **F** Command box with “forecast a tracked point”. In the motion recorder, the **Follow** chooser is available before **Start camera**. Arrow-key changes leave focus in the chooser. Before capture, **Tab** moves to **Start camera**, which requests video only. The local tracker estimates arm and knee positions and drives the selected joints while the player controls the view. Use **Stop** in the Movement mirror or **Stop camera** in the recorder to release video. **Close** or **Escape** closes the Movement mirror. Once live video starts, leaving the window or hiding its tab stops the camera. Choose **Start camera** to resume. You can also load a video file or timed pictures.
- In the game’s Movement mirror, **Body follows** selects the body targets and **Point to forecast** selects the image point to predict 120 ms ahead. The default is both arms and knees. The recorder’s single-arm, knee, pair, side-arm, hip and whole-leg choices are available. For a side view, face sideways with the selected limb nearer the camera. Keep the required body points and forecast point visible. Across camera, local video and timestamped images, a side-view knee needs two consecutive accepted bends of at least 45°. Other available targets can follow while it waits.
- Each picture supplies both joint estimates and forecast coordinates. Wrist coordinates retain the same visibility and image-detail checks across body choices. Open **Controls** in compact view. Changing **Body follows** preserves the forecast history. Switching between front and side choices releases the old pose until a fresh picture is ready. Changing **Point to forecast** starts a fresh forecast window while body following continues. **Forecast only** returns body control to the player. Video pause, seek or end and the end of a picture sequence release the tracked joints. The point forecast can continue when tracking supplies too few joint readings to save the take. A side-leg take needs two accepted samples of the same joint. **Save take** retains the readable targets and timing for playback from **F** with the camera off.
- In the Movement mirror, **Save take** keeps up to eight seconds of selected pose estimates and available arm marker positions on the source clock. It accepts live camera, decoded video and timestamped stills. Video uses the current playback position. Stills retain their assigned spacing, including time before the first usable pose within the saved interval. Pause or source end retains the eligible window. Source, file, limb and seek changes clear the unsaved window. **Stop** and closing the mirror discard unsaved values. Changing the forecast point preserves the take window.
- **Open Command box** stops capture and opens the same **F** interface as the game. Use **replay my take** or **Named takes**. The snapshot is held in this tab and contains movement values and times. Full and Lite use the same capture and replay controls.
- A video pause, seek or ending releases tracked joint control. The still sequence releases it at the end. The last matched forecast comparison can remain on screen. The separate virtual goal continues to drive its own simulated arm.
- The recorder reports **Following** for an accepted limb, **Show a bend** for a visible knee waiting for a clear starting bend, and **Bring into view** when tracking cannot return an accepted image estimate for that limb. Green lines join the estimated shoulder, elbow and wrist or the estimated hip, knee and ankle for accepted limbs. The image is mirrored. Labels refer to the player’s own sides.
- Live tracking in the recorder and Movement mirror starts each knee after two consecutive accepted images with at least 45° of estimated bend. A missing knee releases its control. After 600 ms without a usable estimate, the Movement mirror and other live knee choices require the two-frame starting bend again. In **Full body (live)**, a calibrated knee can return straight. The first usable frame shows **Checking knee position**. The second consecutive usable frame restores **Following**. Visible arms can keep moving independently. Movement mirror forecasts still use the tracked image positions and their capture times.
- The Movement mirror predicts the selected point 120 ms after the last of its five input frames. It compares the forecast with the nearest usable point within 40 ms either side of the target on the same source clock. The scores give pixel distance for the forecast and the stay-put guess against the same matched position. The display names the last input frame. It indicates when the matching frame was processed before the reply. A missing comparison is shown as unavailable. Virtual movement is scored against simulated points. Source, point and clock resets clear prior comparisons and cancel pending requests.
- Live camera markers expire at input time plus 120 ms. The browser's reported capture timestamp sets the input time if it is valid. Otherwise the game uses its tracker copy time and reports **Tracker input time**. That interval omits camera delay before the copy. A late result remains eligible for the later-point score. The image and hip-relative 3D overlays clear on the next browser redraw at or after the cutoff. Replay, still-image and simulated forecasts use their source clocks.
- The recorder submits one image at a time. Frame callbacks identify new images and space grabs at least 50 ms apart. Polling waits 90 ms after a result or unsuccessful check and uses the displayed-frame count where available. With either frame API, a gap releases tracking, hides the overlay and shows **Camera on. Waiting for video.** after 1.2 seconds. A gap of about 15 seconds stops the camera. A stationary limb still tracks if new images arrive. Clock-only browsers may retain tracking on a held image. Use **Stop camera** and **Start camera** to recover. Manual movement stays available.
- A take retains time-stamped pose samples in the current tab. In the motion recorder, select **Record take** and choose **Finish take** before changing limbs to keep the take. A limb change cancels an unfinished recording. Use **F** and **replay my take** to replay the saved poses with video off.
- The browser runs the original 32-channel, four-head attention block with the stored FP32 weights for landmark movement and next-unit probabilities. Point forecasts use a model fitted to optical animal tracks. [The recorded-image test](technical.html#camera-test) scores predictions against projected optical joint positions. Type **raise my right hand above my shoulder** for a virtual goal, or use **Virtual brain** to score invented spike histories. The separate fingertip task uses the [local model launcher](START.html#local-model). The camera estimates positions in the image plane and the game simulates its brain and muscle activity. [Checkpoint and source details](scene/src/joint/model/NOTICE.html)

### Side-view leg tracking

In **C**, select **Left leg from the side** or **Right leg from the side**. Turn the selected leg towards the camera and keep the face, hips, knee, heel and forefoot visible. Start camera capture. The projection uses the nose and ears to find forward and the shoulder and hip width to require a side view. It measures thigh relative to torso, shin relative to thigh, and heel-to-forefoot relative to shin. The target ranges are −30° to 120° at the hip, −135° to 0° at the knee, and −50° to 20° at the ankle. Zero ankle target corresponds to a 90° angle between shin and foot.

Image detail and landmark checks gate each target. The knee starts after two consecutive accepted bends of at least 45°. The hip and ankle can follow independently of that starting check. Read **Tracking by limb** for each joint. A missing foot can release the ankle while the hip stays visible. The game view stays under player control.

Before opening the recorder, select the game leg with **2** or **3** if you plan to use manual movement keys. While **W**, **A**, **S** or **D** is held, it takes precedence for that leg. Capture resumes joint control on the next accepted frame after release.

Local video and timed pictures use the same projection. **Finish take**, **Save video take** and **Save picture take** require two samples of at least one common joint for a side-leg take. The take stores accepted angles and sample times. The source images stay on the device. Use **F** and **replay my left leg take** or **replay my right leg take** to replay the last saved take when its side matches. Playback keeps capture off. Use **Named takes** to retain earlier recordings in the tab.

In six SUMediPose walking recordings set aside for evaluation, the near-left side view supplied 630 eligible images. Before the game’s two-picture knee readiness check, the per-image tracker returned all three targets on 150. On the 203 matched images with an ankle target, mean absolute error was 7.04° against independent optical markers projected into the image and limited to the game’s target range, compared with 15.69° for a constant 0° ankle target. These averages weight each person equally. The forefoot reference marker was over the second metatarsal head, at the ball of the foot. Right-side testing used recorded footage to check game response. [Walking recordings and marker setup](https://doi.org/10.7910/DVN/GRRROM)

### Follow an arm and leg together

Select **Left arm and leg from the side** or **Right arm and leg from the side** in **C → Follow** or **Movement forecast → Body follows**. Frame the near side with the face, shoulder, elbow, wrist, hips, knee and foot visible. Select **Start camera** and approve access for a live source. The modes reuse the arm and whole-leg image-plane estimates from one pose detection. The knee starts after two consecutive accepted bends of at least 45°. It releases on loss and needs a new starting bend after 600 ms out of view. Each accepted shoulder and elbow, hip, knee or ankle target can follow independently across camera, video or timed pictures. **Point to forecast** remains independent and predicts 120 ms ahead. **Forecast only** releases body control.

A take needs two accepted observations of any one selected part. It keeps per-part counts and preserves side-view arm directions during replay. In the recorder, use **Record take** and **Finish take**, **Save video take**, or **Track pictures** then **Save picture take**. The Movement mirror uses **Save take**. Use **F → replay my take** or **replay my left arm and leg take** with the camera off. Compare only angles present in both takes. In a 37-image recorded check, 34 left and four right selections returned an arm and at least one leg target. Sample by sample, the returned targets matched the separate choices and the 74 coordinate sets for point forecasting matched the default mode. The check compares integration outputs on recorded images.

## Follow recorded video

- Press **C**. Set **Source** to **Recorded video**, choose limbs under **Follow**, select **Local video**, then choose **Play video**. The browser must decode the file and provide video-frame callbacks. The file limit is 512 MiB (536,870,912 bytes). Tracking runs locally.
- Playback uses each presented image's time from the decoder and processes one image at a time. The recorder displays the stored orientation and estimates two-dimensional joint positions. **Following** and a green line mark an accepted limb. **Waiting for a bend** marks a visible knee awaiting a clear starting bend. **No usable pose** means the image yielded no accepted estimate for that limb.
- A result 1.2 seconds or more behind playback is discarded. Pause, seek, end or changing the selected limbs clears tracking. **Stop video** closes playback and retains the selected file for a new start. **F** stops playback and opens the Command box.
- **Save video take** keeps pose estimates and projected arm points from the last eight media seconds up to the playback position. It uses the source frame times and includes tracking gaps in its duration. A gap longer than 1.2 seconds releases the pose at that limit. Save while playing, paused, stopped or ended. A single limb needs two accepted samples. The paired modes require two per side. **Both arms and knees** requires two from any one limb and keeps the other visible limbs where available.
- A seek, limb change or new file clears the unsaved window. An explicit save replaces the latest take. Press **F** and enter **replay my take**, or use **Named takes** and **Save last take** to replay it by name. The take retains projected data. Picture and sound stay in the source file.
- Select **Start camera** under **Live camera** to grant video access. **Movement forecast** opens the Movement mirror, which also accepts video and timed pictures. Electrical activity is simulated.

## Make a take from timed pictures

- Press **C** and select **Timed pictures**. Select 2–256 local images up to 32 MiB each. Enter one distinct time in seconds per listed file or give each file a numeric name such as `1.25.jpg`. Times must be zero or positive. The images are processed in time order within an eight-second span. Replay time starts at the earliest assigned time.
- Choose **Track pictures**, then **Save picture take**. One limb needs two accepted poses. The paired modes need two per side. **Both arms and knees** needs two from at least one tracked limb. A knee first needs two consecutive visible bends of at least 45° to calibrate. The second bend can count toward the two accepted poses.
- Press **F** and enter **replay my take**. Use **Named takes** to save a name. Replay blends joint angles and left-arm directions between adjacent accepted poses on the render clock. An absent limb releases at its stated image time. The stored poses and times used for comparisons or forecasts come from the individual images. An unsaved take clears when its inputs change. The local images remain on the device and the saved poses remain in tab memory.

## Shared engine and assets

Both editions use the original simulation, joint rig, motor-area selection and tutorial. On mobile devices, the lightweight setting simplifies the body mesh and lighting at the browser’s full pixel density. [Pack checks and local launchers](lite/README.md).

Joint and muscle behaviour approximates the displayed anatomy. The electrical activity is illustrative and unitless. It comes from the simulation and is not a recorded brain signal. [Credits and licences](CREDITS-AND-LICENCES.md).
