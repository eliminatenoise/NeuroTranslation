# Physics and control across bodies · Simple

A hand and a gripper can both pick up a cup. Their fingers or jaws move differently and their sensors tell them different things. NeuroTranslate proposes to learn the intended result, then work out how the body in use could achieve it. The shape of the body can change while the intended action still has a useful meaning.

## Physics during learning and use

A physics engine calculates how a particular body moves under forces and contact. During training, the model could try a command in simulation, see whether the cup moves or slips, and adjust. Measurements from a real grasp can show where the simulated grip is wrong. During use, the engine would check a proposed action against the receiving body’s reach, joints and load. Once the body moves, position and contact sensors can return fresh information for the next command. That return path closes the loop.

The four project terms describe different parts of that loop.

| Component | What it contributes |
| --- | --- |
| Neural composite | Combines available brain, spinal or peripheral nerve observations into a record of neural activity. A missing recording stays missing. |
| Muscle kinematics | Describes the muscle side of the action. Electrodes record electrical activity. Ultrasound can track changes in tissue shape. Each is a different clue to contraction. |
| Motion displacement | Records what moved and by how much, for example the position of a wrist or a heel in successive camera frames. |
| Mechanics engine | Represents the body’s joints, muscles or motors and the surfaces it encounters. Real force and contact measurements can test the forces it calculates. |

Some reach studies record brain and muscle activity together. Some walking studies record muscle activity, body motion and the force at the floor together. The overlapping types of measurements can help the model learn across studies. Each trial keeps its own clock, units, task, body and missing measurements. The whole path from a neural signal to an action in the world, and from the action back to new sensory signals, is what end-to-end emulation would have to reproduce. [Synchronized reaching data](https://dandiarchive.org/dandiset/000941) · [Walking data and recording methods](https://doi.org/10.1038/s41597-023-02767-y)

## Grip when the last force reading is old

Start with **Force history and scalp signals** in the [grip comparison](https://eliminatenoise.github.io/NeuroTranslation/grip-feedback-delay/#signal-timing). Move the reading-age control from 500 ms to 1,000 ms. Each bar shows how far a forecast was from the later grip measurement. A newton (N) is a unit of force. Shorter bars show smaller misses.

A person lifted an object while a sensor recorded how hard they squeezed it. Electrodes on the scalp recorded electrical activity, called EEG. The force-history blend starts with the last force reading and adjusts it using two readings. A second forecast uses those same readings and a compact model’s estimate of how much grip changed, based on EEG.

With a half-second delay, the force-history blend missed by **1.120 N** on average. With a one-second delay, the fitted force and EEG forecast was the previous leader at **1.645 N**. Combining it with the force-history forecast lowered that miss to **1.621 N**. The same rule missed by **1.664 N** when it used EEG from matching times after the cue in an earlier lift. The force readings still came from the current lift. The current lift’s EEG estimate helped in eight of the nine recordings compared with the earlier lift’s estimate.

The researchers fitted the rules on recordings from five people. The chart checks the forecasts at 9,079 times across nine recordings from one other person whose data had been used in development. The researchers changed which readings the forecast could see during replay. They scored every method against the same later measurement.

### Original eight forecasts

At 500 ms, open **Original eight forecasts**. At each forecast time, the latest available force reading was half a second old. The researchers checked the forecast against the grip measured near the end of the next tenth of a second. To use the figure offline, select **Save offline figure** in the download section. Then open the saved HTML file in your browser. [Open the grip comparison](https://eliminatenoise.github.io/NeuroTranslation/grip-feedback-delay/) · [Download section](https://eliminatenoise.github.io/NeuroTranslation/grip-feedback-delay/#download-page)

The simplest forecast repeats the last force reading. Its average miss was **1.193 N**. The five-pass NeuroTranslate model estimated from EEG how much the force had changed. Adding this change to the last reading increased the average miss to **1.271 N**. All nine recording series gave a larger error with this adjustment. A smaller model made a different correction and missed by 1.183 N.

Set the sensor age to 1,000 ms. Repeating the last reading now missed by 2.011 N. The five-pass correction reduced the miss to 1.873 N. As a check, the researchers made the correction using EEG from an earlier lift, at matching times after the cue. Even that correction reduced the average miss, to 1.910 N. It helped in six of the nine series. The current trial’s correction helped in all nine and beat the earlier trial’s correction in seven. The lifts share a schedule, so a forecast can gain from knowing where the person is in a lift. These recordings leave open how well a new person’s signals would work. Choose any of the five ages to compare the errors. The score first averages the size of the misses in each trial, then averages the trials in each recording series, giving the nine series equal weight.

In the simulated grip experiment below the recordings, choose the bending finger or sliding jaw, then soften the pad beneath it. Each virtual gripper tries to follow the same saved force requests. Its sensor reports how hard it pressed a moment ago. One controller checks that reading against the force it expects now. Another looks back to the instant of measurement. A third follows its physics prediction alone. With a tenth of a second of extra sensor delay, looking back gave the smallest initial error after either pad change on both bodies when each rule used its fitted correction speed. With both rules set to the same slow response, looking back still helped after the pad stiffened but increased error after it softened. Here a small error means that the virtual grip came close to the request. [Aggregate results and settings](../../docs/grip-feedback-delay/results.json)

## What the experiments show

In the MyoSim arm replay, a decoder estimated two parts of fingertip velocity from recorded macaque brain activity. A fixed rule turned those estimates into shoulder and elbow targets for a simulated human arm. The other independent joints were braced. The arm went more than one milliradian (0.001 radian) past a joint limit in 75 of 500 frames with the original commands, and in zero frames with corrected commands. The angle error against the same target path fell from 1.493 to 0.263 radians. The score squares each miss, averages those squares and takes the square root. Larger misses count for more. The arm and the correction were simulated, and the link to its shoulder and elbow was set by the replay rule. [Arm replay results](../../papers/current/results/simulated-arm.json)

In a separate compact walking experiment, replacing half the training examples with five walks from one simulated body raised average heel error from 42.31 to 52.56 millimetres on six previously studied people. In a later study, 11 of 600 simulated bodies passed the walking criteria. The study required 128 and stopped before fitting a forecaster on that group. The released walking forecaster takes earlier muscle activity and floor force and estimates when a new load starts and how much force builds over time. You can run that forecast without a body simulator. [Earlier experiment](../physics-source/PROTOCOL.md) · [Later walking result](../physics-source/s0/S0-OUTCOME.json) · [Walking model](../neurotranslate-0.1/)

The camera forecaster offers an experiment you can run today on different body shapes. Its points can follow a wing, a leg or a section of a bending body without requiring all animals to share a skeleton. A model fitted with extra fly and worm recordings improved the forecast on one locust recording and raised the average error across ten other recordings. Both the examples and how much each animal group counted during training changed. This tests transfer of visible movement. A physical controller would also need to produce and correct the movement. [Run the forecaster](https://eliminatenoise.github.io/NeuroTranslation/first-use-body/) · [Recording-level results](../first-use-body/)

## Biological and robotic bodies

Hochberg and colleagues used brain recordings to control reaching and grasping with robotic arms. Wessberg and colleagues used brain recordings to drive a robot arm at a distance. Flesher and colleagues improved arm control by returning a sense of touch to the person. NDT3 learns to predict movement-related signals from brain recordings and has been tested across several decoding tasks. μSim already uses a simulated body and sensory feedback to train controllers that drive muscles. NeuroTranslate proposes to learn across recording types and keep the receiving body’s mechanics and measured feedback in the loop when an intended action is performed by a new biological body, prosthesis or robot. A remote gripper needs current information about the object. A correction also takes time to reach it. A saved instruction can run later, after a check that the body and scene can still carry it out. [Robotic reach and grasp](https://www.nature.com/articles/nature11076) · [Remote robot study](https://doi.org/10.1038/35042582) · [Touch feedback study](https://doi.org/10.1126/science.abd0380) · [NDT3](https://papers.nips.cc/paper_files/paper/2025/file/a00000e6a2208172700510bcd69d48e9-Paper-Conference.pdf) · [μSim](https://pubmed.ncbi.nlm.nih.gov/38405828/) · [Local NDT3 forecast comparison](../../benchmarks/cortical-muscle-comparison/)

## Testing control across bodies

Set aside some people, body designs and tasks during fitting. Then test a new person with a familiar body design, a familiar person with a new body design, and both changes together. Give each method the same inputs and the same time or examples to adjust to the new setup. Include a controller designed for the receiving body. Run that set of actions in four conditions. Use the physics engine only in training, only while carrying out the action, in both, or in neither. Score whether each action succeeds, what the body really does, what loads are measured, how long feedback takes and whether the controller recovers from a disturbance. Report what happens on first use separately from what happens after adjustment.

[Technical edition](TECHNICAL.md)
