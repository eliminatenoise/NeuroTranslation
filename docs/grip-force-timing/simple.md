# Grip timing in simulation

## Simple

Choose a gripper, a reading age and a motor response. In the score table, select a force model to play that model's forecast and the movement it produced in the virtual gripper. Pause or move the time slider to check a specific moment. You can change the force model at that same time and see its effect on the jaws.

The dark line comes from a force sensor held by a person. Each point averages measurements taken 65 to 100 milliseconds after the model made its forecast. The dashed line is the selected model's forecast for that window. The other two lines show the force delivered by the simulated jaws during the final 40 milliseconds of the interval.

The force scale uses each person's measured maximum. If the recorded grip was 40% of maximum and the virtual jaws delivered the equivalent of 45%, the contact error was five percentage points. Each row reports three averages across the individual trials. Forecast compares the model's estimate with the measured grip. Direct contact and timed contact compare the grip produced by the jaws with that same measurement.

The two Qwen options use the same original Qwen4 model, with its weights kept fixed. One reads out the result after two layers. The other runs all 40 layers. A small predictor fitted to force data turns each result into a forecast. The force-history option learns curved relationships among the same eight past readings. The three predictors learned from recordings of the same three fitting participants.

Choose 500 ms old to withhold the latest half-second of sensor readings from each forecaster. A motor delay introduces a separate wait between sending the command and the motor receiving it. Settings with 60 or 80 ms delay also use a slower response as the jaws touch the sensor. You can keep the sensor age steady and vary the motor response to see the effect of that difference.

Direct command asks the jaws for the forecast from the first interval. Timed command mixes that forecast with the one for the next interval. It uses the simulator's measured response to a test command to choose how much of the next forecast to include. The result labelled motor delay alone uses the known delay to make that choice.

After fatigue, with current readings and an 80 ms motor delay, the two-layer readout's timed contact error averaged 3.39 points across the three grippers. With readings 500 ms old, it averaged 10.52 points. At those same settings, the 40-layer readout averaged 3.99 and 11.25 points. Across both fatigue phases with delayed readings, the two-layer forecast itself averaged 9.38 points of error. The 40-layer forecast averaged 10.41 and force history averaged 9.77. The two-layer readout had lower forecast error than the 40-layer readout at both reading ages. With the timed controller, the 40-layer readout gave the highest average contact error for every tested combination of gripper, motor response and fatigue phase, at both reading ages.

Pick Direct command or Timed command under the gripper to display its average joint position at the selected time. Slide travel is shown in millimetres. Hinge rotation is shown in degrees. Drag to turn the view or choose Pan to move it. The arrow keys, plus, minus and Reset view also work from the gripper and its controls. The grippers use the same force scale, with maximum recorded grip mapped to ten virtual newtons.

The replay covers 4,932 forecast times in 18 trials before fatigue and 18 after, from two people whose recordings had previously been used for development. The plotted traces average corresponding times across trials and give both people equal weight. The reported errors compare measured and simulated force within each trial first. The held-out participant's recordings stayed reserved. Contact force and jaw position came from the three simulations. Human grip came from the force-sensor recordings.

Use Save offline replay to keep the full interactive page in one HTML file. Download results and traces saves the displayed aggregate values and model settings as JSON.

Huiming Pan, Dongxuan Li, Chen Chen and Peter B. Shull provided the [source grip recordings](https://doi.org/10.5281/zenodo.23256169) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Qwen published the [Qwen4-35B-A3B model](https://huggingface.co/Qwen/Qwen4-35B-A3B) under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). The study ran the model as published, without training it. This page holds none of its weights.
