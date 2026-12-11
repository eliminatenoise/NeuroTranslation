# NeuroTranslation and Brain2Body

NeuroTranslate proposes to decouple a brain's intended action from the body that carries it out. The paper examines physics in training and deployment, linked neural, muscle, movement and force recordings, and transfer to biological and robotic bodies. [Read the implications in the Simple edition](neurotranslation-simple.pdf#nameddest=cross-body-control).

NDT3 forecasts helped train the last step of NeuroTranslate 0.1 on macaque L. Normalized muscle-forecast error fell by 14.4% against fitting to recordings alone. On macaque X, the existing model gave smaller errors than L's transferred readout. The comparisons used previously studied recordings. [Technical results](neurotranslation-technical.pdf#nameddest=ndt3-readout-transfer) · [Simple results](neurotranslation-simple.pdf#nameddest=ndt3-readout-transfer).

NeuroTranslation tests how much brain and muscle recordings add to forecasts that already use recent movement. It reports all 29 studies in the numbered table. Chapter 7 adds walking forecasts and a separate Next Neuron Prediction test on one rat recording.

*Brain2Body: The Next Generation In Body-Brain Interfacing.* proposes testing what a person retains after a machine stops guiding their hand through a skill. The paper reports no experiment on skill retention.

Start with Simple for a step-by-step explanation. Technical gives the methods and results in a more compact form.

| | Technical | Simple |
| --- | --- | --- |
| NeuroTranslation | [PDF, 74 pages](neurotranslation-technical.pdf) | [PDF, 83 pages](neurotranslation-simple.pdf) |
| Brain2Body | [PDF, 31 pages](brain2body-technical.pdf) | [PDF, 35 pages](brain2body-simple.pdf) |

The paper proposes checking how well forecast probabilities match measured slip rates when sensor readings are late or missing. The test reports how often the controller issues a forecast and assesses changes to the controller separately. [Technical protocol](neurotranslation-technical.pdf#page=54) · [Simple protocol](neurotranslation-simple.pdf#page=63)

Recent ultrasound lengths beat both five-pass forecasts at all eleven walking paces. In a separate study, a compact model forecast heel height with less error than the frozen five-pass model for all six walkers at a treadmill setting left out of fitting (5.761 versus 7.457 mm with heel-to-belt distance). [Technical results](neurotranslation-technical.pdf#nameddest=heel-position-forecast) · [Simple results](neurotranslation-simple.pdf#nameddest=heel-position-forecast)

In one macaque recording, hand position and handle force helped restore 32 of 49 shuffled neural channel names after 16 calibration trials. [Technical](neurotranslation-technical.pdf#nameddest=channel-assignment) · [Simple](neurotranslation-simple.pdf#nameddest=channel-assignment).

On a separate day from the same macaque, correcting the simulated forces reduced hand forecast error from 2.126 to 2.022 mm. The trials left the difference from direct position correction unresolved. [Technical](neurotranslation-technical.pdf#nameddest=handle-physics) · [Simple](neurotranslation-simple.pdf#nameddest=handle-physics).

Motion-only forecasts trained on Han transferred differently to two other macaques. A separate motion-and-force model reduced error by 0.219 mm against a linear baseline in the first 200 ms after a recorded disturbance. [Technical](neurotranslation-technical.pdf#nameddest=handle-transfer) · [Simple](neurotranslation-simple.pdf#nameddest=handle-transfer) · [Results](results/handle-transfer-results.json) · [Try the Han handle experiment](https://eliminatenoise.github.io/NeuroTranslation/area2-handle-dynamics/).

Recent motion and measured torque improved a 300 ms wrist torque forecast for seven people performing the same guided task. Adding surface muscle readings raised mean error in this test. [Technical results](neurotranslation-technical.pdf#nameddest=wrist-torque-forecast) · [Simple results](neurotranslation-simple.pdf#nameddest=wrist-torque-forecast).


These papers are working drafts. Project reviewers checked the results against their sources and read the current text for clarity. They have not been peer reviewed.

## Where each study is

Each link opens the NeuroTranslation PDF at the study's row in appendix B, the table of every study (the macaque study at appendix A, where it is told in full). The study numbers are those of the [studies page](https://github.com/eliminatenoise/NeuroTranslation/blob/main/benchmarks/README.md) of the repository, which lists every study with its results. A PDF reader that ignores the link's destination opens at the first page; the page number is in the link's text.

| Study | NeuroTranslation, Technical | NeuroTranslation, Simple |
| --- | ---: | ---: |
| 1 · Wrist pointing: brain signal on a learned forecast | [p. 70](neurotranslation-technical.pdf#nameddest=sec:wrist-forecast-evidence) | [p. 79](neurotranslation-simple.pdf#nameddest=sec:wrist-forecast-evidence) |
| 2 · Wrist pointing: muscle signal on a straight-line fit | [p. 70](neurotranslation-technical.pdf#nameddest=wrist-pointing-muscle) | [p. 79](neurotranslation-simple.pdf#nameddest=wrist-pointing-muscle) |
| 3 · Wrist pointing: muscle signal on the learned forecast | [p. 70](neurotranslation-technical.pdf#nameddest=sec:forearm-correction) | [p. 79](neurotranslation-simple.pdf#nameddest=sec:forearm-correction) |
| 4 · Everyday tasks: wrist angle from the muscle signal | [p. 70](neurotranslation-technical.pdf#nameddest=sec:uji-wrist) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:uji-wrist) |
| 5 · Hand to mouth: one person's muscle signal, another's elbow | [p. 70](neurotranslation-technical.pdf#nameddest=sec:surface-emg-elbow) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:surface-emg-elbow) |
| 6 · Palm, first try: brain signal alone | [p. 70](neurotranslation-technical.pdf#nameddest=sec:scalp-eeg-pilot) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:scalp-eeg-pilot) |
| 7 · Palm: brain signal on top of hand history | [p. 70](neurotranslation-technical.pdf#nameddest=sec:scalp-eeg-palm-history) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:scalp-eeg-palm-history) |
| 8 · Palm: adjusted on the person's first recording | [p. 70](neurotranslation-technical.pdf#nameddest=palm-calibration) | [p. 80](neurotranslation-simple.pdf#nameddest=palm-calibration) |
| 9 · Pinch and lift: grip force | [p. 71](neurotranslation-technical.pdf#nameddest=sec:way-grip) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:way-grip) |
| 10 · Pinch and lift: grip force, timed from the squeeze | [p. 71](neurotranslation-technical.pdf#nameddest=way-contact) | [p. 80](neurotranslation-simple.pdf#nameddest=way-contact) |
| 11 · Paced grip: brain signal | [p. 71](neurotranslation-technical.pdf#nameddest=sec:hygrip-primary) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:hygrip-primary) |
| 12 · Paced grip: muscle signal | [p. 71](neurotranslation-technical.pdf#nameddest=sec:hygrip-forearm) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:hygrip-forearm) |
| 13 · Paced grip: a fit that changes with the cue | [p. 71](neurotranslation-technical.pdf#nameddest=hygrip-cue-phase) | [p. 80](neurotranslation-simple.pdf#nameddest=hygrip-cue-phase) |
| 14 · One finger: muscle signal | [p. 71](neurotranslation-technical.pdf#nameddest=sec:hyser-index) | [p. 80](neurotranslation-simple.pdf#nameddest=sec:hyser-index) |
| 15 · One finger: next-day adjustment | [p. 71](neurotranslation-technical.pdf#nameddest=hyser-next-day) | [p. 80](neurotranslation-simple.pdf#nameddest=hyser-next-day) |
| 16 · One finger: the other four fingers | [p. 71](neurotranslation-technical.pdf#nameddest=hyser-whole-hand) | [p. 80](neurotranslation-simple.pdf#nameddest=hyser-whole-hand) |
| 17 · One finger: new task | [p. 71](neurotranslation-technical.pdf#nameddest=hyser-prescribed) | [p. 80](neurotranslation-simple.pdf#nameddest=hyser-prescribed) |
| 18 · Pinch: muscle signal | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-pinch) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-pinch) |
| 19 · Pinch: five electrode grids | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-five-grid) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-five-grid) |
| 20 · Pinch: width of the band | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-pinch-intervals) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-pinch-intervals) |
| 21 · Pinch at new targets | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-transfer) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-transfer) |
| 22 · Pinch, next day | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-carry) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-carry) |
| 23 · Pinch: a correction learned from other people | [p. 71](neurotranslation-technical.pdf#nameddest=cemhsey-phase) | [p. 81](neurotranslation-simple.pdf#nameddest=cemhsey-phase) |
| 24 · Macaque fingers from motor cortex (LINK) | [p. 66](neurotranslation-technical.pdf#nameddest=appendix.A) | [p. 75](neurotranslation-simple.pdf#nameddest=appendix.A) |
| 25 · One network shared by two signals: first run | [p. 72](neurotranslation-technical.pdf#nameddest=sec:self-forecast) | [p. 81](neurotranslation-simple.pdf#nameddest=sec:self-forecast) |
| 26 · Walking: a small transformer on an arm sensor | [p. 72](neurotranslation-technical.pdf#nameddest=daily-sports-arm) | [p. 81](neurotranslation-simple.pdf#nameddest=daily-sports-arm) |
| 27 · Walking: the general model's five-sensor fit | [p. 72](neurotranslation-technical.pdf#nameddest=daily-sports-limbs) | [p. 81](neurotranslation-simple.pdf#nameddest=daily-sports-limbs) |
| 28 · Wrist pointing: the general model with muscle and brain signals | [p. 70](neurotranslation-technical.pdf#nameddest=paired-wrist-forecast) | [p. 79](neurotranslation-simple.pdf#nameddest=paired-wrist-forecast) |
| 29 · Wrist pointing: a muscle correction, scored on the people used for fitting | [p. 70](neurotranslation-technical.pdf#nameddest=wrist-forearm-correction) | [p. 79](neurotranslation-simple.pdf#nameddest=wrist-forearm-correction) |
| Earlier studies of recorded brain signals, with no row on the studies page | [p. 72](neurotranslation-technical.pdf#nameddest=sec:earlier-recorded-signals) | [p. 81](neurotranslation-simple.pdf#nameddest=sec:earlier-recorded-signals) |

## The files beside the papers

- [`NOTICE.md`](NOTICE.md): the datasets, trained models, simulators and typefaces the papers rely on, with its licence and the credit it is owed. The two font licence texts are in [`third-party-notices/`](third-party-notices/).
- [`results/`](results/): the small result files of the studies that have no folder of their own in the repository: [`link-macaque.json`](results/link-macaque.json), [`earlier-decoding.json`](results/earlier-decoding.json), [`finger-intent-and-replay.json`](results/finger-intent-and-replay.json), [`simulated-arm.json`](results/simulated-arm.json), [`phrase-policy.json`](results/phrase-policy.json), [`muscle-pulse.json`](results/muscle-pulse.json) and [`template-mesh.json`](results/template-mesh.json). The [NDT3 readout results](results/ndt3-readout-transfer.json) give the recording dates, scoring counts and aggregate scores by day. Beside them, [`training-diagnostic-summary.json`](training-diagnostic-summary.json) is the long training run's own summary.
- [`manifest.json`](manifest.json): the checksum and page count of each PDF and of every file here, and the page of each study. [`font-provenance.json`](font-provenance.json): the fonts each PDF embeds.

Keep the files of this folder together so that the links between them work. You can also open the [reading index](index.html) in a browser. All dataset credits of the repository: [docs/RIGHTS.md](https://github.com/eliminatenoise/NeuroTranslation/blob/main/docs/RIGHTS.md).
