# Movement take playback

## Technical

Open a named take from NeuroSurge or import its saved file. **Take time** selects one original frame across the plots and the optional 3D view. Playback uses the stored elapsed times. A missing sample remains absent. **Save session** retains the source and selected frame. Older sessions open at the first frame.

**View the saved pose in 3D** offers each area supported by the take. A reduced BodyParts3D mesh pack supplies the bones. The leg view uses the game’s hip, knee and ankle angles with a fixed pelvis. The left arm solver uses two stored directions and elbow flexion. The right rig applies stored shoulder and elbow angles directly. Individual finger angles drive the relevant joints. A single right-finger bend supplies the remaining bends when present.

Reference angles supply missing inputs and wrist orientation. Grey marks bones that rely on a reference angle or mount. The drawing clears when an area lacks angles for that frame. The view reports angle adjustments imposed by the rig. Plots retain the saved estimates in degrees and their original signs.

Rotation, pan and magnification affect the display. The camera stays fixed during playback. **Frame pose** fits the current arm or hand to the canvas. The initial view frames the hand closely when the take contains finger bends alone. Opening a region fetches its anatomy from the viewer. The result is a replay on reference anatomy. Personal joint locations, absolute body motion and forces require separate measurements.
