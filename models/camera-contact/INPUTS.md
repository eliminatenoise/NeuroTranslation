# Input and output fields

Supply a NumPy archive with the millisecond clock clock_ms[N]. The selected nine observations must be 100 ms apart. A two-hand sensor array uses signals[N,2,27] in left/right order. A single named hand can use signals[N,27]. Camera-only forecasts can omit signals. Supply unsigned eight-bit RGB pixels in rgb[N,54,96,3]. Resize each image using area averaging. Signals that were unavailable have the value NaN. The first twelve slots below are also the outputs for each time ahead.

Galafinger reports the selected joint estimates in radians. One radian is about 57.3 degrees. The later image-based bend comparison in HOT3D is reported in degrees. OpenGraph touch values are means of 4×4 cells per digit, ordered by published channel names. SynData uses its 256-channel array. In SynData an omitted storage chunk supplies no measured tactile value. Mask initial fill readings until a nonfill value has appeared in the current clip and native chunk. The numerical training data already follow this rule.

| Slot | OpenGraph | Galafinger | SynData |
| ---: | --- | --- | --- |
| 0 | ax (native wrist IMU units) | thumb IP bend estimate (radians) | thumb fingertip distance to wrist (source length units) |
| 1 | ay (native wrist IMU units) | index PIP bend estimate (radians) | index fingertip distance to wrist (source length units) |
| 2 | az (native wrist IMU units) | middle PIP bend estimate (radians) | middle fingertip distance to wrist (source length units) |
| 3 | gx (native wrist IMU units) | ring PIP bend estimate (radians) | ring fingertip distance to wrist (source length units) |
| 4 | gy (native wrist IMU units) | little PIP bend estimate (radians) | little fingertip distance to wrist (source length units) |
| 5 | mean of 80 registered tactile cells (source counts) | mean of five fingertip normal forces (N) | mean of 256 tactile cells (source units) |
| 6 | largest of five digit means (source counts) | largest of five fingertip normal forces (N) | maximum of 256 tactile cells (source units) |
| 7 | thumb mean of 16 tactile cells (source counts) | thumb normal force (N) | unavailable digit mapping (NaN) |
| 8 | index mean of 16 tactile cells (source counts) | index normal force (N) | unavailable digit mapping (NaN) |
| 9 | middle mean of 16 tactile cells (source counts) | middle normal force (N) | unavailable digit mapping (NaN) |
| 10 | ring mean of 16 tactile cells (source counts) | ring normal force (N) | unavailable digit mapping (NaN) |
| 11 | little mean of 16 tactile cells (source counts) | little normal force (N) | unavailable digit mapping (NaN) |
| 12 | same-hand wrist ax (source units) | wrist quaternion x (unitless) | wrist pose x (source length units) |
| 13 | same-hand wrist ay (source units) | wrist quaternion y (unitless) | wrist pose y (source length units) |
| 14 | same-hand wrist az (source units) | wrist quaternion z (unitless) | wrist pose z (source length units) |
| 15 | same-hand wrist gx (source units) | wrist quaternion w (unitless) | wrist pose qx (unitless) |
| 16 | same-hand wrist gy (source units) | unavailable (NaN) | wrist pose qy (unitless) |
| 17 | same-hand wrist gz (source units) | unavailable (NaN) | wrist pose qz (unitless) |
| 18 | head ax (source units) | unavailable (NaN) | wrist pose qw (unitless) |
| 19 | head ay (source units) | unavailable (NaN) | head pose x (source length units) |
| 20 | head az (source units) | unavailable (NaN) | head pose y (source length units) |
| 21 | head gx (source units) | unavailable (NaN) | head pose z (source length units) |
| 22 | head gy (source units) | unavailable (NaN) | head pose qx (unitless) |
| 23 | head gz (source units) | unavailable (NaN) | head pose qy (unitless) |
| 24 | head grx (source units) | unavailable (NaN) | head pose qz (unitless) |
| 25 | head gry (source units) | unavailable (NaN) | head pose qw (unitless) |
| 26 | head grz (source units) | unavailable (NaN) | thumb-to-index tip span (source length units) |
