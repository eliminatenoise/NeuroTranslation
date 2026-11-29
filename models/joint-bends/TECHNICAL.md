# Joint-bend model and evaluation

Run `python -m pip install -r requirements.txt` in the model folder, then `python bend.py example.json`. The two outputs are surface-landmark bend at the last camera centre and seven 15 Hz samples later, in degrees. The archived phone positions are smoothed using neighbouring images. The benchmark waits ten 30 Hz frames before issue, leaving a 133.33 ms forecast lead. The Fitness optical system supplied filtered tracks with short gaps filled. With a live camera, both output times refer directly to the latest captured frame.

## Model

Two width-48 attention blocks process eight 64-value camera observations. Twelve normalized landmark positions and velocities, visibility indicators, joint family, projected bend and normalized segment lengths form each input. Right-sided observations are reflected into the left-sided convention. An issue requires a visible chain at the latest time and at least three valid chain samples in the eight-frame window. The head combines five controls and a learned angular correction. Outputs are bounded to 0–180 degrees. Left and right elbows use shoulder, elbow and mean wrist marker. Knees use anterior pelvis, lateral knee and ankle markers.

Ten of twelve assigned fitting participants contributed clock-qualified observed training views. Four development participants determined model selection. Synthetic camera projections used only optical trajectories from fitting participants. At each update the selected model drew eighty observed and eighty simulated examples. It adjusted both temporal blocks. The fit stopped after 1,280 updates and selected update 800. Repeating the published training procedure reproduced the checkpoint and all 25,741 development forecasts. The full recurrent model used five passes. The selected internal update changed 19,061,366 values. Its input projection, output, normalization and recurrent parameters were eligible for adaptation. The released-precision forward weights used FP32 optimizer masters where needed. The development-selected blend assigned zero weight to the recurrent output.

## Held recordings

| Method | First lab, later bend | Second lab, later bend | Second lab, change in bend |
|---|---:|---:|---:|
| Compact model with observed and simulated training views | 12.25° | 19.64° | 16.36° |
| Compact model trained on observed views | 14.29° | 23.91° | 20.17° |
| Fitted linear model | 15.33° | 23.90° | 21.38° |
| Match an earlier repetition | 18.73° | 23.25° | 16.38° |
| Hold the last image angle | 24.92° | 23.72° | 13.33° |
| Recurrent model with fitted output | 15.52° | 25.34° | 22.49° |
| Recurrent model with updated internal weights | 15.72° | 25.51° | 23.24° |

Absolute error was weighted within joint, camera, activity and participant before averaging participants. The original lab contributed 29,520 matched issues after the early alignment period, from 13 clock-qualified views, 10 recordings and five held people. Forecasts were issued across all 70 camera views. The second lab contributed 49,573 matched issues from 152 views, 76 recordings and nineteen people. All models and predictions were frozen before scoring. The primary eleven-person external cohort and the other eight people were independent of fitting. Earlier work used their images for a different endpoint.

Across the nineteen people, the compact-minus-linear difference for later bend was -4.26 degrees. The paired participant-bootstrap 95% interval was -4.78 to -3.73 degrees. Keeping the last angle produced less error in angular change. Only 701 external issues from 17 people had real exposure slots at every shift from minus two through plus two nominal 60 Hz ticks. Replacing surface-marker bends with the optical joint-centre definition moved the matched later reference by 7.58 degrees on average. A source-file check reproduced all 29,520 first-lab angles and sampled both optical definitions in all nineteen external people. [Fitness recording study](https://doi.org/10.1038/s41597-026-07862-4) · [SUMediPose study](https://doi.org/10.1016/j.dib.2025.111579)

## Training and inference

All nineteen external participants had lower later-angle error with the compact model than with the fitted linear control. On the smaller set with complete timing shifts, compact later-angle error ranged from 21.13° to 21.55°. The five control inputs are the fitting mean, last projected angle, projected angular velocity, matched earlier repetition and a linear shape estimate.

The eight-sample attention input, the eight-second backward search used by the repetition control and the recurring sixteen-second context blocks are separate histories. The viewer’s saved recurrent choices correspond to `--method readout` for Fitted output and `--method adapted` for Updated weights. The CLI also exposes `--method native` for the initial recurrent readout.

Run `python evaluate.py fitness-test.npz` to recalculate the first-lab results from the paired predictions and surface-marker measurements. It prints three errors in degrees for each method, in the order shown in scores.json. The compact download also includes an FP32 ONNX graph with two inputs, the camera history and five candidate values for each output.

Extract the training download. From the model folder, run `python train.py /path/to/Bend-Training --threads 8 --output my-fit`. Use a new output directory. The default reproduces the equal-size observed and simulated mixture. Select `--mixture observed` or `--mixture extra` for the observed-only or additional-simulation experiments. `--fresh` initializes new temporal weights, and `--keep-temporal-weights` freezes both temporal blocks and their final normalization. The six published configurations and all seventeen forecast methods are listed in scores.json. [Training packets](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-bend-replay-2026-11-29/NeuroTranslate-Bend-Training.zip)

For the recurrent route, extract the joint Research Edition and the bend extension, and obtain the original TML-d24-varloop-research base. Run `python research_bend.py example.json --joint /path/to/NeuroTranslate-Joint-Research --base /path/to/TML-d24-varloop-research --extension /path/to/extension`. The methods are native, readout and adapted. Run one native context per call. The earliest eligible camera history in each sixteen-second block conditions all later issues in that recording and camera. A local regression supplies the frame-level estimate. [Joint Research Edition](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/joint-movement-2026-11-29) · [Bend extension](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-bend-replay-2026-11-29/NeuroTranslate-Bend-Research.zip) · [Publisher base](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

## Renderer and interface

To use a new fit, run `python bend.py example.json --weights my-fit/best.safetensors`. Save model input in the viewer exports the exact prepared camera history with the earlier context for a recurrent call.

The game uses the standard recorded-take path for measured and estimated bends. In Full or Lite, press F and type `replay phone high knees` for measured replay or `replay estimated phone high knees` for the compact estimate. Append `using left knee` to select one limb, or choose Replay elbow and knee movement, then Play on avatar. Original marker directions orient segments. The virtual rig limits elbow flexion to 145 degrees and knee flexion to 135 degrees. Missing forecasts release that channel and the replay ends after four seconds.

For live use, press C, select Follow and the joint to read, enable Show estimate, then choose Start camera and grant browser permission. Use the estimate on the avatar can replace the current virtual hinge angle only when the ordinary tracker also supports the selected joint. Stop camera ends the track. The camera route was tested with archived photographs fed through a local browser stream. Independent accuracy figures cover archived recordings. Muscle force, neural activity and physical feedback were unmeasured. [Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/movement/bends/)
