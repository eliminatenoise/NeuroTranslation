# NeuroTranslate hand forecast · Technical

## Use the viewer

Choose an instruction, an issue time, a method and a forecast horizon. Read where the first hand is expected to end. Choose Reveal the later glove reading to show the measured endpoint and the error at each middle joint. Read the signed change in degrees. The reference bones have limited joint ranges. The table retains the measured values.

In NeuroSurge Full or Lite, press F and choose Compare glove movement. Play either the forecast or the revealed measurement on the virtual right hand. Forecast playback interpolates to a predicted endpoint. Glove playback uses successive 50 ms measurements. To compare your hand, reveal the measurement, choose Compare my hand with this movement, start a camera or local video, then choose Set my starting posture. Keep all four middle joints visible. Camera estimates and glove measurements have different error sources.

## Observations and prediction

The two NinaPro exercises contain 40 hand, wrist and grasp instructions. The original stimulus field identifies the video shown. Each English description in this viewer names one video and can omit part of the demonstrated posture. For example, the two-finger extension also involves bending the other fingers. The inputs include time since the cue was shown or removed. Even the methods that omit gesture identity know the cue phase.

The model forecasts flexion change at the base, middle and tip joints of the index, middle, ring and little fingers at 100, 300 and 600 ms. The target is a change between two trailing 50 ms glove means. Eight 50 ms bins describe forearm activity and joint position. Eight position increments require a ninth glove bin. The oldest contributing glove sample precedes issue by 440 ms at 100 Hz or 445 ms at 200 Hz. A resting baseline ends before the cue. The CyberGlove II transmitted at just under 25 Hz and the source interpolated its readings onto the 100 or 200 Hz recording grid. These are offline source timestamps. Live reporting delay remains unmeasured. Joint differences use stored FP32 values; participant averages and resampling use FP64.

The compact attention model has 45,300 parameters. Its best setting on the full roster used four passes through the same pair of attention blocks. The full-input forecast combines 75% of that prediction with 25% of a zero-change forecast. The model trained on 18 DB1 participants. Four other participants selected settings. The five remaining DB1 participants and all ten DB5 participants supplied the reported assessments. DB1 used ten forearm channels. DB5 used two eight-channel armbands. Both used CyberGlove II. Different people and forearm hardware change the external comparison together.

## Results

Mean absolute error at the four middle joints 300 ms ahead was 2.324° on 14,000 forecasts from five new DB1 participants. Holding position gave 2.807°. Extending recent motion at a reduced speed gave 2.465°. Removing the muscle input gave 2.335°. The 95% interval for full minus no muscle was −0.030° to +0.005° when resampling participants.

On 16,596 forecasts from ten DB5 participants, the full model gave 1.833°, holding position 1.575°, reduced-speed motion 1.421° and removal of muscle input 1.848°. The paired interval for full minus no muscle was −0.018° to −0.013°. The addition of muscle activity had a small measurable effect here. The simpler physical rule remained more accurate.

Include an earlier repetition averages the latest completed repetition of the same movement with the current full-input forecast. The earlier repetition has weight 0.25. On the 12,600 later DB1 issues, adding it changed error from 2.319° to 2.248°. On the 13,796 comparable DB5 issues, error changed from 1.788° to 1.602°. The earlier observation had to be available before the current forecast. Replay the previous repetition uses that earlier change alone.

The separate text comparison used 28 movement identities for fitting, four other identities for selection and eight unseen identities for assessment. The Research Edition encoded each task description at one, three, five and eight passes. A single pass gave the lowest development error. Correctly paired text templates beat deliberately mismatched pairings on both cohorts. The phase-only estimate still had lower mean error on both. Adding the selected text forecast to a model of earlier finger motion increased error from 2.794° to 2.818° on 2,800 DB1 forecasts and from 2.079° to 2.113° on 3,319 DB5 forecasts. These comparisons concern eight named movements and archived responses.

## Word flows

Representation is the encoding of a cue, glove history or forearm recording. Context includes the person, instrument, cue phase and forecast time. Grounding is the comparison with the later glove sample. NeuroTranslate estimates a defined movement. NeuroReplay displays an earlier measurement. Testing a frozen model on another person evaluates model generalization. Testing NeuroTransfer as human learning would require a learner, a retained skill and a comparable task after guidance ends.

## Run the model

Create a Python 3.13 virtual environment and install the packages listed in requirements.txt. Open the launcher for your operating system to run the invented example. The commands below run a second example and list the supported inputs.

```sh
python forecast.py --list
python forecast.py --mode words --cue "Extend index and middle fingers" --phase 1
python forecast.py --input invented-example.npz --mode CPE --output my-forecast.npz
```

For reproduction and the input fields, see [the model instructions](README.md).

[NinaPro DB1](https://ninapro.hevs.ch/instructions/DB1.html) · [NinaPro DB5](https://ninapro.hevs.ch/instructions/DB5.html) · [Glove calibration study](https://doi.org/10.1038/s41597-019-0349-2) · [Calibrated glove recordings](https://doi.org/10.5281/zenodo.3480074)

## Open a new fit

After fitting, run `python forecast.py --refit training/model --input invented-example.npz`. The command opens the new attention weights and development selection. Add `--scope unseen` to use the model fitted on 28 identities. A regular forecast without `--refit` uses the separately shipped checkpoint.

## Optional full Research Edition

The separate five-pass experiment used the publisher backbone with the earlier NeuroTranslate movement adaptations. It compared an output-only fit with an update inside the model. Of 29,053,440 eligible parameter values, 24,517,206 differed from their starting values at the chosen step, 52. The optimizer kept FP32 master weights and moments. The backbone ran in its released storage and execution precisions.

The comparison used eight preselected forecasts per held participant. The initial native batch gave a different answer for an identical history when other examples changed. We kept the weights and evaluation rows frozen and reran each complete history independently, including its sensor projection. The table below reports the corrected values. Both acquisitions had already been examined.

| Four middle joints at 300 ms | DB1, 40 histories | DB5, 80 histories |
| --- | ---: | ---: |
| Fixed large model, fitted output | 3.037° | 2.488° |
| Internally updated large model | 2.891° | 2.375° |
| Compact model before blending | 2.679° | 2.014° |

Download the [joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [earlier grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), the [publisher backbone](https://huggingface.co/thinkingmachines/TML-d24-varloop-research/tree/657b53ba5da7baefe9ff15dca5cd25f5bd3dbaa2) and the [new hand update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/glove-trajectories-2026-11-30/NeuroTranslate-Glove-Research.zip). Extract each archive into its own directory. Use the full model environment specified by the joint package. From the compact hand model directory, run the following command with your own extracted paths.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --update ../NeuroTranslate-Glove-Research
```

The default input is the invented example. Use `--input` for a prepared observation file. Use `--variant fixed` for the output-only comparison. A full-model run needs substantially more memory than the compact model.
