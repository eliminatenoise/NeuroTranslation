# Input fields

Supply a NumPy .npz file. Each row is one observation. The model uses exactly four elapsed rows. Set --index to the final row you want to use, or omit it to use the last row in the file. The four clock times must increase by one third of a second, within 0.015 s per interval. Give clock_s in seconds since the beginning of the recording. The camera-motion-and-time control uses that clock directly.

| Array | Shape | Contents |
| --- | --- | --- |
| clock_s | N | Finite seconds since recording began. |
| aligned_rgb and crop_rgb | N × 112 × 196 × 3 each | Unsigned 8-bit RGB. The first representation places the four pad corners at the limits of the central 80% of the image. The other uses an axis-aligned bounding rectangle with 12.5% added on each side. The example supplies both. |
| rgb and corners_xy | N × height × width × 3 and N × 4 × 2 | Alternative to precropped images. Supply RGB and the actual four pad corners in image pixel coordinates, in native pad order top right, bottom right, bottom left and top left. A fixed camera can use a single 4 × 2 set of corners. Labels such as top right refer to the pad coordinate axes, regardless of rotation on screen. |
| pad_grid_N | N × 5 × 8 | Nonnegative normal force in newtons per region. Required for pressure or both modes. Each region sums its original sensing cells. |

For a native array with 105 rows and 185 columns, split rows at 0, 21, 42, 63, 84, 105 and columns at 0, 23, 46, 69, 92, 115, 138, 161, 185. Sum the measured counts in each region and divide by 1,736 to obtain newtons. The mean regional pressure in kilopascals is its force divided by the number of sensels and by (0.00125 m)², then divided by 1,000.

Each output gives the estimated probability of total load reaching 1 N, expected total normal force and the forty regional force sums. The camera-only route includes a current-frame estimate. All three input modes can forecast one or three samples ahead. For raw images the four projected corners must form a convex pad that overlaps the image. A pad fully outside the image gives no forecast. A partly visible pad has fewer observed regions. The accuracy figures apply to the evaluated recordings. Preserve gaps in real inputs and select four valid elapsed samples. A high ranking score at one time ahead offers no calibration guarantee at another time or on a personal camera.
