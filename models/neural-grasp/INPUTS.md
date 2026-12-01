# Supply a recorded history

Start with example.json. It contains one window of earlier readings from the first held-out recording of WAY participant 3. A row describes a 40 ms interval. There are eight rows. Their right edges in milliseconds, relative to the forecast time, must be −280, −240, −200, −160, −120, −80, −40 and 0. The runner accepts a positive integer for the number of full-model passes. The tested default is one.

## Current measurements

Set format to 1. Source must be M1-A, M1-B or WAY. Use null for a missing individual reading. You may omit the entire body array in neural mode, or the neural array and earlier trials in body mode. Choose a source only for compatible recordings. Each macaque's channel indices are local to its own array.

The neural array has 8 rows and 64 columns. For a macaque, supply multiunit firing rates in events per second in local electrode order 0 through 63. Multiply the observed count in each 40 ms interval by 25. For WAY, the first 32 columns are per-electrode scalp means and the next 32 are root-mean-square first differences in source units. Each 40 ms bin uses 20 original samples at 500 Hz. The electrode names in sources.json give the exact order for each half.

The body array has 8 rows and 22 columns. Its first 18 slots are APL, BCPs, DLTa, DLTp, ECRB, ECU, EDC, FCR, FCU, FDI, FDPr, FDPu, Hypoth, PECmaj, TCPlat, Thenar, human brachioradialis and human flexor digitorum. For M1 use the 16 released processed EMG envelopes in the first 16 slots and mark the rest missing. For WAY use zero-based slots 2, 16, 17, 6 and 9 for anterior deltoid, brachioradialis, flexor digitorum, common extensor digitorum and first dorsal interosseous. Use RMS over 160 original EMG samples per bin at 4 kHz and retain the archive's voltage scale. Leave author-flagged muscle channels missing. Human slot 18 contains mean signed GF in newtons as stored by WAY. Slots 19 through 21 contain sensor 4 displacement over the bin in world X, Y and Z, in millimetres.

## Earlier trials from this recording

An empty earlier_trials array starts a new recording. The study refreshed context after 1, 4, 12 and then each 12 trials. Each refresh uses up to eight preceding trials, oldest first. end_before_block_s is how many seconds before the first issue of the current block that prior trial's last included history ended. A preceding trial may supply windows, an array of its neural windows in raw units and shape [number of issues, 8, 64]. Reproduce the study by sampling at 100 ms within the original trial. The runner fits no new scales. It uses the existing source scales, clips at eight fitting standard deviations, and calculates each channel's mean, population standard deviation and observed fraction over the available windows. Alternatively, provide the same 192 numbers in summary. Body histories and future labels are excluded from this context.

## Read the output

muscle_source_units holds a forecast for each source muscle at 100 ms. Human output adds grip_compression_N, with the sign reversed from stored GF, and wrist_displacement_mm, in archive XYZ order. Macaque output adds 64 nonnegative expected event counts per electrode over the next 40 ms. A channel can collect events from several neurons. The methods field identifies the actual rule used per output. native_passes_used is zero when prior-trial native features were unnecessary or absent.

In the compact model directory, expected-example.json is the answer to `python grasp_forecast.py example.json --mode combined --method compact`.
