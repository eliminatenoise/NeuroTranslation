# Grip timing in simulation

## Simple

Choose a gripper and press Play to replay the average grip. Pause or move the time slider to read all four force values. The dark line comes from measurements of people squeezing a force sensor. Each point uses readings from 65 to 100 ms after the forecast was issued. The dashed line shows the forecast for that window. The other two lines show the simulated contact force during the last 40 ms of the same 100 ms interval.

The force is shown as a percentage of each person's recorded maximum. A reading of 40% means two fifths of that person's maximum. The score is the average size of the difference between a simulated grip and the recorded grip. If the gripper produces 45% when the recorded grip is 40%, the error at that time is five percentage points.

Change the sensor reading age from Current to 500 ms old to replay the same recordings with the latest half-second of readings withheld. A late reading gives the forecaster less recent information. Change the motor response from No added delay to 60 or 80 ms. The delayed settings also slow the motor and the way the jaws develop force when they touch the sensor. A slow motor can deliver a good forecast too late.

The NeuroTranslate 0.2 forecast uses the first two layers of the Qwen model and an output fitted to the force measurements. The smaller nonlinear force-history forecast looks for curved relationships among the same eight readings. Both forecasts used recordings from three people to learn how the readings relate to the next force measurement.

The direct command sends the first forecast to the gripper. The timed command mixes that forecast with the forecast for the following interval and sends the result as one command. The simulator measures how much each command affects the following interval. It uses that measurement to decide how much of the later forecast to include. The score labelled “motor delay alone” uses the known command delay to make the same choice.

Select Direct command or Timed command under the virtual gripper. The jaws show the average simulated joint position at the end of the selected interval. Sliding-jaw travel is in millimetres and hinge angles are in degrees. The simulator treats full grip as ten virtual newtons and limits commands to zero through twenty. Drag to turn the view. Select Pan to move the view, and use plus, minus or Reset view to change the scale or restore the starting position. The gripper canvas also responds to the arrow keys. Use the time slider to change the position of the jaws at any camera angle.

After fatigue, at 80 ms of motor delay, adjustment reduced the Qwen forecast's simulated contact error from 4.04 to 3.39 points with current readings. With readings 500 ms old, it reduced the error from 10.72 to 10.52 points. These figures average all three grippers. The simpler rule using motor delay alone was about as accurate as the rule using the measured simulator response at 80 ms.

The replay covers 4,932 forecast times across 18 trials before fatigue and 18 after fatigue, from two people whose results had already been examined during development. A separate participant's recordings stayed reserved. Each trace gives both development participants equal weight. The error scores first compare the actual and simulated force within each individual trial, so they can show errors that the average trace smooths over. The gripper movements and contact forces came from software simulation. The measured human grip supplies the target.

Huiming Pan, Dongxuan Li, Chen Chen and Peter B. Shull provided the [source grip recordings](https://doi.org/10.5281/zenodo.23256169) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
