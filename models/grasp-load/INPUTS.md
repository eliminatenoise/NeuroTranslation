# Input columns

NumPy .npz, with float values[N,30] and numeric clock_ms[N]. NaN means missing. The clock marks the end of each elapsed 50 ms interval. No interpolation from future samples.

All slot numbers and source-array indices are zero-based. For MATLAB, add one to a source-array column index.

| Slot | BRML | Reach&Grasp | HANDdata |
| ---: | --- | --- | --- |
| 0 | thumb marker turn (TB TP TD) (degrees) | ThumbIJ (source degrees) | glove column 2 (counts) |
| 1 | index marker turn (IP IM ID) (degrees) | IndexPIJ (source degrees) | glove column 5 (counts) |
| 2 | middle marker turn (MP MM MD) (degrees) | MiddlePIJ (source degrees) | glove column 7 (counts) |
| 3 | ring marker turn (RP RM RD) (degrees) | RingPIJ (source degrees) | glove column 10 (counts) |
| 4 | little marker turn (PP PM PD) (degrees) | PinkiePIJ (source degrees) | glove column 13 (counts) |
| 5 | thumb fingertip normal force (N) | tdd (relative touch) | left platform column 0 (ADC counts) |
| 6 | index fingertip normal force (N) | idd (relative touch) | right platform column 1 (ADC counts) |
| 7 | middle fingertip normal force (N) | mdd (relative touch) | unavailable (NaN) |
| 8 | ring fingertip normal force (N) | rdd (NaN (failed ring sensor)) | unavailable (NaN) |
| 9 | little fingertip normal force (N) | ldd (relative touch) | unavailable (NaN) |
| 10 | TB relative to oriented palm normal (degrees) | ThumbMPJ (source degrees) | glove column 1 (counts) |
| 11 | IP relative to oriented palm normal (degrees) | IndexMPJ (source degrees) | glove column 4 (counts) |
| 12 | MP relative to oriented palm normal (degrees) | MiddleMPJ (source degrees) | glove column 6 (counts) |
| 13 | RP relative to oriented palm normal (degrees) | RingMIJ (source degrees) | glove column 9 (counts) |
| 14 | PP relative to oriented palm normal (degrees) | PinkieMPJ (source degrees) | glove column 12 (counts) |
| 15 | TD distance to palm centre (mm) | ThumbRotate (source degrees) | glove column 0 (counts) |
| 16 | ID distance to palm centre (mm) | ThumbAb (source degrees) | glove column 3 (counts) |
| 17 | MD distance to palm centre (mm) | MiddleIndexAb (source degrees) | glove column 8 (counts) |
| 18 | RD distance to palm centre (mm) | WristPitch (source degrees) | glove column 16 (counts) |
| 19 | PD distance to palm centre (mm) | WristYaw (source degrees) | glove column 17 (counts) |
| 20 | unavailable (NaN) | Lat_Tric (RMS mV) | unavailable (NaN) |
| 21 | unavailable (NaN) | Med_Tric (RMS mV) | unavailable (NaN) |
| 22 | unavailable (NaN) | Long_Bic (RMS mV) | unavailable (NaN) |
| 23 | unavailable (NaN) | Short_Bic (RMS mV) | unavailable (NaN) |
| 24 | unavailable (NaN) | Ant_Delt (RMS mV) | unavailable (NaN) |
| 25 | unavailable (NaN) | Midd_Delt (RMS mV) | unavailable (NaN) |
| 26 | unavailable (NaN) | Post_Delt (RMS mV) | unavailable (NaN) |
| 27 | unavailable (NaN) | Upper_Trap (RMS mV) | unavailable (NaN) |
| 28 | unavailable (NaN) | Brachiorad (RMS mV) | unavailable (NaN) |
| 29 | unavailable (NaN) | W_pronator (RMS mV) | unavailable (NaN) |

## Prepare the time intervals

Mark a jointly zero XYZ point missing. For three consecutive markers A,B,C, use the unsigned turn between B−A and C−B. The palm centre is the mean of MDPalm, PPalm and LDPalm. The oriented normal is (PPalm−MDPalm) cross (LDPalm−MDPalm). The auxiliary angle uses the vector from palm centre to the proximal digit marker, and the distance uses the distal digit marker. Compute at native frames, then average.

**brml**. Group matching 120 Hz motion/force frame indices into trailing six-frame intervals. Each scalar requires three finite samples.

**reach**. Use the overlapping source timestamps. Within each interval average 100 Hz angles and tactile readings when at least three samples are usable. Take the square root of mean squared voltage across at least fifty native 2000 Hz EMG samples. Always mask rdd.

**handdata**. Use the original glove and platform trial time vectors over their common duration. Average each gauge or load-cell channel over at least two samples per 50 ms. USB clocks start separately at zero and are not hardware synchronized.
