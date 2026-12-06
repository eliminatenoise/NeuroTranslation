# Movement take playback

## Technical

A NeuroSurge take stores estimated game poses. It assigns each frame an elapsed time from the start of capture. The viewer prepares one time selector when every channel has the same stored frame times.

**Take time** selects an original frame index across the traces. Playback uses the original frame intervals. A missing estimate retains its missing value and appears as **Missing in take**. **Save session** stores the source samples and the selected frame. Earlier session files open at the first frame.

The optional 3D view applies the saved hip flexion, hip abduction, knee and ankle angles to the NeuroSurge rig at that frame. The geometry comes from the game's reduced BodyParts3D mesh pack and uses the game's display shape and joint pivots. The pelvis is the fixed reference. Missing angles use the rig's reference alignment for that joint, and the affected bones appear grey. A frame without saved leg angles clears the drawing.

NeuroSurge limits individual joints and pairs of joints to the rig's movement ranges. The view lists each saved angle that the rig limits, with the value used to draw the pose. The graphs retain the original estimates and signs.

The camera controls change only the drawing. Opening the model loads the anatomy files from the viewer. The fitted position of a real person's pelvis, muscle forces and contact forces would require separate measurements.
