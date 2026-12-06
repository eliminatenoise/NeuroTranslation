# Grip timing in simulation

## Technical

Choose a gripper, sensor age, motor response, forecaster and fatigue phase. Play or scrub the average replay to inspect the measured grip, forecast, and simulated contact from the two command policies. Switch the joint display between policies. Drag or use the arrow keys to rotate or pan the camera. The replay clock controls the pose and force readings.

Compare the direct and timed policies on 4,932 consecutive 100 ms issues across 36 development trials from two previously evaluated participants. Fit each force readout on three other participants. Each receives eight trailing force bins at either 0 or 500 ms of sensor age. The NeuroTranslate 0.2 example uses a fitted linear readout of the first two frozen Qwen4-35B-A3B layers. The nonlinear comparator fits force history using 96 radial features and eight linear features.

The biological target is mean force from 65 through 100 ms after issue, divided by that person's measured maximum voluntary contraction. The direct policy requests the first forecast. The timed policy blends it with the 200 ms forecast using the positive force-response centroid from simulated command pulses. Pulses of ±0.75 N were applied at plateaus of 3, 7 and 12 N. The motor-delay comparison uses the configured delay divided by 100 ms as the blend weight. Long-horizon targets stay within the same fitting trial.

The three MuJoCo fixtures carry their state between commands and reset at trial boundaries. The 60 and 80 ms conditions also use slower actuator and contact settings. The simulator maps full recorded contraction to 10 virtual N and clips commands to 0–20 N. Contact force averages the final 40 ms of each interval. Joint positions come from the end of that interval, in metres for slide joints and radians for hinges.

At 80 ms actuator delay after fatigue, simulator calibration reduced Qwen mean absolute contact error from 4.04 to 3.39 percentage points with current readings and from 10.72 to 10.52 points with 500 ms sensor age. Values average the three grippers. Timing by motor delay alone also gave 3.39 and 10.52 points at this precision.

The traces average values on matching trial-relative clocks, with equal weighting by participant. Mean absolute errors are scored before averaging by trial and participant. The reserved participant stayed sealed. The comparison covers the tested simulated fixtures and response settings.

[Pan, Li, Chen and Shull, HD-EMG Grip Force and Muscle Fatigue](https://doi.org/10.5281/zenodo.23256169) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
