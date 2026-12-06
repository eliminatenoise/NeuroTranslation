# Movement take playback

## Technical

A NeuroSurge take stores estimated game poses. It assigns each frame an elapsed time from the start of capture. The viewer prepares one time selector when every channel has the same stored frame times.

**Take time** selects an original frame index across the traces. Playback uses the original frame intervals. A missing estimate retains its missing value and appears as **Missing in take**. **Save session** stores the source samples and the selected frame. Earlier session files open at the first frame.
