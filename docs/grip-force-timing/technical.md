# Grip timing in simulation

## Technical

Select the fixture, sensor age, motor response and fatigue phase. The comparison table reports matched force and contact errors for all three forecasters. Select a row or use the forecast menu to replay its trace and jaw pose at the current cursor. Switch the pose between policies and rotate, pan or zoom the fixture.

The evaluated inputs are eight trailing force bins at 0 or 500 ms of sensor age. The examples compare independently fitted numerical readouts of the first two and all 40 frozen Qwen4-35B-A3B layers, using the same original weights. The nonlinear comparator uses 96 radial features and eight linear features. All readouts fit on three participants. The evaluation covers 4,932 ordered 100 ms issues per age across 36 trials from two previously used development participants. The reserved participant stayed sealed.

The target is mean recorded grip from 65 through 100 ms after issue, normalized by measured maximum grip. The direct policy requests the first forecast. The timed policy blends that forecast with the 200 ms forecast using the time-weighted centre of the positive simulated contact response. Calibration uses ±0.75 N command pulses at plateaus of 3, 7 and 12 N. The motor-delay comparison uses the configured delay divided by 100 ms. Long-horizon fitting targets stay in the same trial.

MuJoCo 3.14.0 carries state between commands and resets each of the three fixtures at trial boundaries. The delayed conditions also change actuator and contact response. Full recorded grip maps to 10 virtual N and commands are clipped to 0–20 N. Simulated contact averages the final 40 ms of an interval. End-of-interval joint positions are recorded in metres or radians. The 40-layer display replays the already evaluated commands to reconstruct the poses on the matching clock.

Scores are mean absolute errors in percentage points of maximum grip. Error is averaged within each trial and then by participant. The curves average aligned trial-relative times with equal participant weight. The two-layer readout had lower forecast error than the 40-layer readout at both sensor ages. At 500 ms sensor age, forecast error across fatigue phases was 9.38 for two Qwen layers, 10.41 for 40 layers and 9.77 for force history. After fatigue at 80 ms motor delay, mean calibrated contact error across fixtures was 3.39 and 3.99 points for the two depths with current readings, and 10.52 and 11.25 with delayed readings. The 40-layer timed grip had higher mean contact error than both comparison models in every matched body, response and phase condition tested.

The page and offline HTML share the same aggregate values. The JSON includes all 108 display cases and forecast errors for the corresponding reading ages, fatigue phases and models. The comparison describes this recorded grip benchmark and its three simulated fixtures.

[Pan, Li, Chen and Shull, HD-EMG Grip Force and Muscle Fatigue](https://doi.org/10.5281/zenodo.23256169) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[Qwen, Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) · original weights, not trained and not included
