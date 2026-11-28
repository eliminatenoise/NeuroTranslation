# Movement forecasts · Technical edition

## Run the models

From the extracted model folder, run `python movement.py examples/HVC.json --inputs combined --method shared`. Select neural, body or combined input. The model also returns per-target method names. The ONNX Runtime entry point accepts multiple files in one batch. Run `python predict_onnx.py examples/WAY.json examples/HVC.json`. Each row carries its own recording-system and input-mode IDs.

The Research Edition needs the original full publisher base and the separately downloaded NeuroTranslate-Joint-Research.zip. From its extracted folder run `python movement.py examples/WAY.json --base /path/to/base --method native`. The selected recurrence depth is five. A positive --passes value tests another depth. The selected comparison may require the Research download for a particular input and output. [Publisher Research Edition](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

Use `python training/train_research.py --base /path/to/base --data /path/to/NeuroTranslate-Joint-Training/training --output my-research-fit` in the Research package to continue training. The output step contains the selected native tensors, readout and FP32 optimizer state. Use --resume with a completed step and the same configuration to extend it. Run `python movement.py examples/HVC.json --base /path/to/base --method native --adaptation my-research-fit/step-1` to use those weights. A new fit requires its own validation.

## Inputs and targets

All inputs use eight non-overlapping 40 ms bins. Source-specific normalization uses fitting data only. M1-A and M1-B use local cortical event rates and recorded muscle envelopes. WAY uses 32 scalp means and 32 within-bin first-difference RMS values, 5 original EMG signals, signed grip force and 3D wrist increments. The muscle and human grip targets are 100 ms ahead. Human wrist displacement spans the following 100 ms. Macaque counts cover the following 40 ms.

The deposited M1 macaque EMG envelopes were filtered in both temporal directions and normalized over the session. Archived pre-issue values can include information from later raw samples. A strictly live EMG claim requires causal preprocessing and fresh evaluation. Human scalp EEG can include movement and muscle artefacts.

B1 uses counts on 85 local channels at a 30 kHz neural acquisition clock and 25 kHz microphone samples. HVC uses the full local sorted-cluster roster and a 30 kHz microphone clock. Its 12 population features include means, spreads, quantiles and active fractions. The two archives have separate scales. Compute sound power on the last 20 ms of each bin with a mean-subtracted Hann taper. Integrate eight fixed bands over 250–10,000 Hz and take log(1 + power). Sound targets use +20 to +40 ms. Event targets use +0 to +40 ms.

## Architecture and selection

The updated compact model has 111,873 FP32 parameters, including 38,544 common temporal parameters. Two attention blocks have width 48 and four heads each. Source-specific input and output weights and low-rank corrections share the temporal blocks. Birds share additional sound and population projections. The training run used 6,250 paired updates. The lowest source-validation error for the unconditional joint model occurred at initialization. The shared option exposes the best strictly positive update, 750. Initial and independently selected source checkpoints are separately available.

The native branch restored the publisher’s full variable-loop Research Edition and the prior grasp checkpoint. It used summaries from up to eight fully earlier trials plus the first 320 ms history in each block. Mode-specific measurements update the shared recurrent state. Of one, three, five and seven passes, five was the smallest depth within 0.5% of the best source-tuning score. Update 18 of 24 had the lowest monitored adapted loss. The optimizer admitted 29,534,496 native and observation parameters in 312 tensors and 178,947 readout parameters. 23,438,944 admitted forward parameter values changed. BF16 forward tensors retained FP32 master copies and FP32 optimizer moments.

A separate adaptive model combines available last measurements, physical references, linear and neural forecasts. The feedback comparison corrects a previous forecast only after a sensor has measured its outcome. The source-selected rule chooses by measurement group and offered input. It can fall back to simple estimates. Historical specialist controls and the unaltered initial shared model remain identifiable.

## Measurements and controls

The model issued 62,206 forecasts. The independent measurements could score 59,777. In the HVC study, birds z007 and z017 supplied fitting data and z020 supplied the tuning data. All 11 recordings from z028 were held for evaluation. Its 8,433 forecasts included 7,941 with later measurements that met the original timing limits. The other four evaluation cohorts had been examined in earlier studies.

On that bird, sound-energy error was 0.823 with the single shared transformer, 0.716 with the five-pass Research Edition, and 0.745 with the rule chosen on earlier recordings. The fitting average scored 0.863 and the song clock scored 0.893. Each number measures error relative to variation in the training recordings. Smaller is better.

Repeating the most recent sound reading scored 0.774 on the new bird. The updated Research Edition scored 0.716 for sound energy. For the twelve population measurements the order reversed. The last neural reading scored 0.194 and the Research Edition scored 0.228. Giving the Research Edition the microphone alone scored 0.719 for sound energy. Most of that forecast’s accuracy was already available from the earlier sound in this bird.

With equal training exposure, pooling the five recording systems reduced error on 2 of 11 output groups with both streams available. The two improvements were human muscle signals in WAY and electrode event counts in the B1 finch. Some differences were smaller than the table’s rounding precision. The summary uses the unrounded results.

On 7,324 comparable times in the new bird, giving the shared model the current neural history alone produced sound-energy error 0.830. Substituting a previous rendition from the same recording at the same time in the song gave 0.845. With microphone input alone the corresponding errors were 0.780 and 0.766. These comparisons keep the time in the motif fixed.

The table gives errors with both streams available. The shared and single-system columns use the matched 750-update run.

| Measurement | Shared | Single system | Frozen Research | Updated Research | Selected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Macaque A · muscle signal, training SD | 0.470 | 0.470 | 0.309 | 0.308 | 0.304 |
| Macaque A · events per electrode | 1.278 | 1.277 | 0.860 | 0.858 | 0.852 |
| Macaque B · muscle signal, training SD | 0.284 | 0.282 | 0.219 | 0.218 | 0.230 |
| Macaque B · events per electrode | 0.306 | 0.305 | 0.301 | 0.300 | 0.287 |
| Human lifting · muscle signal, training SD | 0.313 | 0.314 | 0.289 | 0.286 | 0.274 |
| Human lifting · grip, N | 0.338 | 0.337 | 0.288 | 0.267 | 0.211 |
| Human lifting · wrist, mm | 3.279 | 3.264 | 2.939 | 2.960 | 2.687 |
| Finch B1 · sound energy, training SD | 1.280 | 1.244 | 1.005 | 0.994 | 0.876 |
| Finch B1 · events per electrode | 3.142 | 3.164 | 3.073 | 3.069 | 3.073 |
| New HVC finch · sound energy, training SD | 0.823 | 0.812 | 0.728 | 0.716 | 0.745 |
| New HVC finch · cluster summary, training SD | 0.394 | 0.340 | 0.250 | 0.228 | 0.285 |

## Reproduction

The independently executed FP32 ONNX graph was checked on 186,618 forecasts and 14,390,376 output values against the PyTorch reference. The maximum standardized difference was 2.86e-06. The graph accepts padded mixed-system batches. Original-scale JSON is converted by predict_onnx.py. The browser uses the same learned compact weights in a local worker.

Rebuilding the compact fit uses the same seed, source draws, learning-rate schedule and gradient clipping. The shared weights did not reproduce bit for bit. The largest discrepancy was in attention key biases. Adding a constant to every key adds the same value to every score for a given query, which cancels when the scores are normalized. The comparison records differences in all weights as well as predicted values. See results and the training download.

Within the Training download, `python movement.py examples/WAY.json --compact-fit my-fit --method shared` loads a completed training/train.py output. The isolated option loads the matching single-system fit. The runner checks the local fit receipt, tensor shapes, data types and SHA-256 before inference. The original released ONNX file retains the original shared checkpoint.

A source-balanced update, a resumed update and a fresh reload were exercised through the published research training and inference paths. The test verified changed native coefficients, saved optimizer state and a changed numerical forecast. Additional fitting accuracy requires fresh evaluation.

Dataset sources and terms appear in NOTICE.md. The complete loader and native training route were verified on Linux x86-64 with Python 3.13. The Windows and macOS browser launchers are supplied. Their native execution has not been checked on this workstation.
