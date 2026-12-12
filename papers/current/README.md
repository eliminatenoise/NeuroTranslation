# NeuroTranslation and Brain2Body

Extract the complete folder and open [index.html](index.html) in a browser. Choose Simple for a step-by-step explanation or Technical for the shorter account. Each paper has a matching PDF for printing.

NeuroTranslate proposes to decouple a brain's intended action from the body that carries it out. The paper examines physics in training and deployment, linked neural, muscle, movement and force recordings, and transfer to biological and robotic bodies. [Read the implications in the Simple edition](neurotranslation-simple.html#cross-body-control).

NDT3 forecasts helped train the last step of NeuroTranslate 0.1 on macaque L. Normalized muscle-forecast error fell by 14.4% against fitting to recordings alone. On macaque X, the existing model gave smaller errors than L's transferred readout. The comparisons used previously studied recordings. [Technical results](neurotranslation-technical.html#ndt3-readout-transfer) · [Simple results](neurotranslation-simple.html#ndt3-readout-transfer).

NeuroTranslation tests how much brain and muscle recordings add to forecasts that already use recent movement. It reports all 29 studies in the numbered table. Chapter 7 adds walking forecasts and a separate Next Neuron Prediction test on one rat recording.

*Brain2Body: The Next Generation In Body-Brain Interfacing.* proposes testing what a person retains after a machine stops guiding their hand through a skill. The paper reports no experiment on skill retention.

A wrist position forecast can have a useful centre and an unreliable estimate of uncertainty. In two previously studied participants, widening the circle around the same predicted positions raised coverage from 78.7% to 87.8%. The scoring rule also penalised excess width. Mean loss increased by 0.467 mm. [Simple explanation](neurotranslation-simple.html#human-wrist-coverage) · [Technical results](neurotranslation-technical.html#human-wrist-coverage)

| | Technical | Simple |
| --- | --- | --- |
| NeuroTranslation | [Read](neurotranslation-technical.html) · [PDF, 81 pages](neurotranslation-technical.pdf) | [Read](neurotranslation-simple.html) · [PDF, 93 pages](neurotranslation-simple.pdf) |
| Brain2Body | [Read](brain2body-technical.html) · [PDF, 32 pages](brain2body-technical.pdf) | [Read](brain2body-simple.html) · [PDF, 38 pages](brain2body-simple.pdf) |

The paper proposes checking how well forecast probabilities match measured slip rates when sensor readings are late or missing. The test reports how often the controller issues a forecast and assesses changes to the controller separately. [Technical protocol](neurotranslation-technical.html#forecast-calibration) · [Simple protocol](neurotranslation-simple.html#forecast-calibration)

Recent ultrasound lengths beat both five-pass forecasts at all eleven walking paces. In a separate study, a compact model forecast heel height with less error than the frozen five-pass model for all six walkers at a treadmill setting left out of fitting (5.761 versus 7.457 mm with heel-to-belt distance). [Technical results](neurotranslation-technical.html#heel-position-forecast) · [Simple results](neurotranslation-simple.html#heel-position-forecast)

In one macaque recording, hand position and handle force helped restore 32 of 49 shuffled neural channel names after 16 calibration trials. [Technical](neurotranslation-technical.html#channel-assignment) · [Simple](neurotranslation-simple.html#channel-assignment).

On a separate day from the same macaque, correcting the simulated forces reduced hand forecast error from 2.126 to 2.022 mm. The trials left the difference from direct position correction unresolved. [Technical](neurotranslation-technical.html#handle-physics) · [Simple](neurotranslation-simple.html#handle-physics).

Motion-only forecasts trained on Han transferred differently to two other macaques. A separate motion-and-force model reduced error by 0.219 mm against a linear baseline in the first 200 ms after a recorded disturbance. [Technical](neurotranslation-technical.html#handle-transfer) · [Simple](neurotranslation-simple.html#handle-transfer) · [Results](results/handle-transfer-results.json) · [Try the Han handle experiment](https://eliminatenoise.github.io/NeuroTranslation/area2-handle-dynamics/).

Recent motion and measured torque improved a 300 ms wrist torque forecast for seven people performing the same guided task. Adding surface muscle readings raised mean error in this test. [Technical results](neurotranslation-technical.html#wrist-torque-forecast) · [Simple results](neurotranslation-simple.html#wrist-torque-forecast).


Both papers are working drafts and have not been peer reviewed.

## Where each study is

Each link opens the NeuroTranslation article at the study's row in appendix B, the table of every study (the macaque study at appendix A, where it is told in full). The study numbers are those of the [studies page](https://github.com/eliminatenoise/NeuroTranslation/blob/main/benchmarks/README.md) of the repository, which lists every study with its results.

| Study | NeuroTranslation, Technical | NeuroTranslation, Simple |
| --- | ---: | ---: |
| 1 · Wrist pointing: brain signal on a learned forecast | [Read](neurotranslation-technical.html#sec:wrist-forecast-evidence) | [Read](neurotranslation-simple.html#sec:wrist-forecast-evidence) |
| 2 · Wrist pointing: muscle signal on a straight-line fit | [Read](neurotranslation-technical.html#wrist-pointing-muscle) | [Read](neurotranslation-simple.html#wrist-pointing-muscle) |
| 3 · Wrist pointing: muscle signal on the learned forecast | [Read](neurotranslation-technical.html#sec:forearm-correction) | [Read](neurotranslation-simple.html#sec:forearm-correction) |
| 4 · Everyday tasks: wrist angle from the muscle signal | [Read](neurotranslation-technical.html#sec:uji-wrist) | [Read](neurotranslation-simple.html#sec:uji-wrist) |
| 5 · Hand to mouth: one person's muscle signal, another's elbow | [Read](neurotranslation-technical.html#sec:surface-emg-elbow) | [Read](neurotranslation-simple.html#sec:surface-emg-elbow) |
| 6 · Palm, first try: brain signal alone | [Read](neurotranslation-technical.html#sec:scalp-eeg-pilot) | [Read](neurotranslation-simple.html#sec:scalp-eeg-pilot) |
| 7 · Palm: brain signal on top of hand history | [Read](neurotranslation-technical.html#sec:scalp-eeg-palm-history) | [Read](neurotranslation-simple.html#sec:scalp-eeg-palm-history) |
| 8 · Palm: adjusted on the person's first recording | [Read](neurotranslation-technical.html#palm-calibration) | [Read](neurotranslation-simple.html#palm-calibration) |
| 9 · Pinch and lift: grip force | [Read](neurotranslation-technical.html#sec:way-grip) | [Read](neurotranslation-simple.html#sec:way-grip) |
| 10 · Pinch and lift: grip force, timed from the squeeze | [Read](neurotranslation-technical.html#way-contact) | [Read](neurotranslation-simple.html#way-contact) |
| 11 · Paced grip: brain signal | [Read](neurotranslation-technical.html#sec:hygrip-primary) | [Read](neurotranslation-simple.html#sec:hygrip-primary) |
| 12 · Paced grip: muscle signal | [Read](neurotranslation-technical.html#sec:hygrip-forearm) | [Read](neurotranslation-simple.html#sec:hygrip-forearm) |
| 13 · Paced grip: a fit that changes with the cue | [Read](neurotranslation-technical.html#hygrip-cue-phase) | [Read](neurotranslation-simple.html#hygrip-cue-phase) |
| 14 · One finger: muscle signal | [Read](neurotranslation-technical.html#sec:hyser-index) | [Read](neurotranslation-simple.html#sec:hyser-index) |
| 15 · One finger: next-day adjustment | [Read](neurotranslation-technical.html#hyser-next-day) | [Read](neurotranslation-simple.html#hyser-next-day) |
| 16 · One finger: the other four fingers | [Read](neurotranslation-technical.html#hyser-whole-hand) | [Read](neurotranslation-simple.html#hyser-whole-hand) |
| 17 · One finger: new task | [Read](neurotranslation-technical.html#hyser-prescribed) | [Read](neurotranslation-simple.html#hyser-prescribed) |
| 18 · Pinch: muscle signal | [Read](neurotranslation-technical.html#cemhsey-pinch) | [Read](neurotranslation-simple.html#cemhsey-pinch) |
| 19 · Pinch: five electrode grids | [Read](neurotranslation-technical.html#cemhsey-five-grid) | [Read](neurotranslation-simple.html#cemhsey-five-grid) |
| 20 · Pinch: width of the band | [Read](neurotranslation-technical.html#cemhsey-pinch-intervals) | [Read](neurotranslation-simple.html#cemhsey-pinch-intervals) |
| 21 · Pinch at new targets | [Read](neurotranslation-technical.html#cemhsey-transfer) | [Read](neurotranslation-simple.html#cemhsey-transfer) |
| 22 · Pinch, next day | [Read](neurotranslation-technical.html#cemhsey-carry) | [Read](neurotranslation-simple.html#cemhsey-carry) |
| 23 · Pinch: a correction learned from other people | [Read](neurotranslation-technical.html#cemhsey-phase) | [Read](neurotranslation-simple.html#cemhsey-phase) |
| 24 · Macaque fingers from motor cortex (LINK) | [Read](neurotranslation-technical.html#appendix.A) | [Read](neurotranslation-simple.html#appendix.A) |
| 25 · One network shared by two signals: first run | [Read](neurotranslation-technical.html#sec:self-forecast) | [Read](neurotranslation-simple.html#sec:self-forecast) |
| 26 · Walking: a small transformer on an arm sensor | [Read](neurotranslation-technical.html#daily-sports-arm) | [Read](neurotranslation-simple.html#daily-sports-arm) |
| 27 · Walking: the general model's five-sensor fit | [Read](neurotranslation-technical.html#daily-sports-limbs) | [Read](neurotranslation-simple.html#daily-sports-limbs) |
| 28 · Wrist pointing: the general model with muscle and brain signals | [Read](neurotranslation-technical.html#paired-wrist-forecast) | [Read](neurotranslation-simple.html#paired-wrist-forecast) |
| 29 · Wrist pointing: a muscle correction, scored on the people used for fitting | [Read](neurotranslation-technical.html#wrist-forearm-correction) | [Read](neurotranslation-simple.html#wrist-forearm-correction) |
| Earlier studies of recorded brain signals, with no row on the studies page | [Read](neurotranslation-technical.html#sec:earlier-recorded-signals) | [Read](neurotranslation-simple.html#sec:earlier-recorded-signals) |

## The files beside the papers

- [`NOTICE.md`](NOTICE.md): the datasets, trained models, simulators and typefaces the papers rely on, with its licence and the credit it is owed. The two font licence texts are in [`third-party-notices/`](third-party-notices/).
- [`results/`](results/): the small result files of the studies that have no folder of their own in the repository: [`link-macaque.json`](results/link-macaque.json), [`earlier-decoding.json`](results/earlier-decoding.json), [`finger-intent-and-replay.json`](results/finger-intent-and-replay.json), [`simulated-arm.json`](results/simulated-arm.json), [`phrase-policy.json`](results/phrase-policy.json), [`muscle-pulse.json`](results/muscle-pulse.json) and [`template-mesh.json`](results/template-mesh.json). The [NDT3 readout results](results/ndt3-readout-transfer.json) give the recording dates, scoring counts and aggregate scores by day. Beside them, [`training-diagnostic-summary.json`](training-diagnostic-summary.json) is the long training run's own summary.
- [`manifest.json`](manifest.json): the checksum and page count of each PDF and of every file here, and the page of each study. [`font-provenance.json`](font-provenance.json): the fonts each PDF embeds.

Extract the complete folder, then open [index.html](index.html). Both papers, all four PDFs and the study links within each paper work offline. External sources and experiments require an internet connection. All dataset credits of the repository: [docs/RIGHTS.md](https://github.com/eliminatenoise/NeuroTranslation/blob/main/docs/RIGHTS.md).
