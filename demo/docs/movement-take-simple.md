# Movement take playback

## Simple

1. In NeuroSurge, open **Named takes** and choose **Open in NeuroTranslator**. You can also download the take and choose **Import recordings** in the viewer.
2. Move **Take time** to the instant you want to check. Every graph moves to that same instant. You can read the elbow and knee values together, even when their graphs are far apart.
3. If the take includes leg angles, open **View the legs in 3D**. The time slider moves the bones and the graphs together. Drag the view to turn it. Choose **Pan** to move the view sideways or up and down. **Reset view** brings back the starting view.
4. Choose **Play movement take** to watch the trace markers move. Playback follows the saved timing, including shorter and longer intervals between samples.
5. Choose **Save session** to keep the recording and your place. Older saves open at the first saved frame.

The graphs show how the game’s tracker estimated the pose. If the tracker missed a joint in the selected frame, that joint shows **Missing in take**. The graph leaves a gap in place of that value.

The bones come from an anatomy atlas. The model uses the angles saved in the take to turn them around the hips, knees and ankles. The pelvis stays fixed. Grey bones show where the atlas supplies a reference position because an angle is missing. If the tracker saved no leg angles at that instant, the model clears the pose.

The skeleton also has limits on how far its joints can move together. If the view limits an angle, it names the joint and gives the angle it used. Read the original estimate in the graph.
