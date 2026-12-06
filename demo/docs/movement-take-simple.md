# Movement take playback

## Simple

1. In NeuroSurge, open **Named takes** and choose **Open in NeuroTranslator**. If you already downloaded a take, choose **Import recordings** in NeuroTranslator and select the file.
2. Move **Take time** to inspect a saved frame. All the graphs show the estimates from that instant. If the tracker missed a joint, its graph leaves a gap and the readout says **Missing in take**.
3. Open **View the saved pose in 3D** and choose a **Body area**. A full-body take can show the pelvis and legs or either arm and hand. A finger take can show the recorded bends on one or both sides. You can switch areas without leaving the selected time. If you have several takes open, remove the others to use this shared time control.
4. Drag the skeleton to turn it. Select **Pan** and drag to move it across the view. Use **Frame pose** to bring an arm or hand closer, or **Zoom in** to see smaller bones. **Reset view** returns to the starting position.
5. Choose **Play movement take** to see the pose and graph markers move together. Playback follows the time between saved frames, including the gaps. **Save session** keeps the take and the current frame. Older saves open at the first frame.

The bones come from an anatomy atlas. The take supplies movement estimates made by the game’s tracker. For example, an arm take may tell the viewer how the elbow bent and which way the arm reached. The skeleton uses its own proportions to draw the movement. The pelvis stays fixed in the leg view and the wrists use a reference orientation. Grey shows bones that need a fixed position or a reference angle. A frame with no angles for the selected area clears the skeleton.

Some right-hand takes have one bend estimate for each finger. The game can use that estimate to move the joints of the finger when a separate estimate is missing. When the skeleton limits an angle, the view names the joint and gives the angle it drew. For instance, if the tracker saved a 55° thumb bend and the skeleton draws 50°, the graph still shows 55°. The view reproduces movement on a reference body. It gives no measurements of the person’s bone positions or muscle force.
