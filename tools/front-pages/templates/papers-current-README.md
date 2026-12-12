# NeuroTranslation and Brain2Body

Extract the complete folder and open [index.html](index.html) in a browser. Choose Simple for a step-by-step explanation or Technical for the shorter account. Each paper has a matching PDF for printing.

NeuroTranslate proposes to decouple a brain's intended action from the body that carries it out. The paper examines physics in training and deployment, linked neural, muscle, movement and force recordings, and transfer to biological and robotic bodies. [Read the implications in the Simple edition](neurotranslation-simple.html#cross-body-control).

NDT3 forecasts helped train the last step of NeuroTranslate 0.1 on macaque L. Normalized muscle-forecast error fell by 14.4% against fitting to recordings alone. On macaque X, the existing model gave smaller errors than L's transferred readout. The comparisons used previously studied recordings. [Technical results](neurotranslation-technical.html#ndt3-readout-transfer) · [Simple results](neurotranslation-simple.html#ndt3-readout-transfer).

NeuroTranslation tests how much brain and muscle recordings add to forecasts that already use recent movement. It reports all {{ n_in_papers() }} studies in the numbered table. Chapter 7 adds walking forecasts and a separate Next Neuron Prediction test on one rat recording.

*Brain2Body: The Next Generation In Body-Brain Interfacing.* proposes testing what a person retains after a machine stops guiding their hand through a skill. The paper reports no experiment on skill retention.

A wrist position forecast can have a useful centre and an unreliable estimate of uncertainty. In two previously studied participants, widening the circle around the same predicted positions raised coverage from 78.7% to 87.8%. The scoring rule also penalised excess width. Mean loss increased by 0.467 mm. [Simple explanation](neurotranslation-simple.html#human-wrist-coverage) · [Technical results](neurotranslation-technical.html#human-wrist-coverage)

| | Technical | Simple |
| --- | --- | --- |
| NeuroTranslation | [Read](neurotranslation-technical.html) · [PDF, {{ pages(0) }} pages](neurotranslation-technical.pdf) | [Read](neurotranslation-simple.html) · [PDF, {{ pages(1) }} pages](neurotranslation-simple.pdf) |
| Brain2Body | [Read](brain2body-technical.html) · [PDF, {{ pages(2) }} pages](brain2body-technical.pdf) | [Read](brain2body-simple.html) · [PDF, {{ pages(3) }} pages](brain2body-simple.pdf) |

The paper proposes checking how well forecast probabilities match measured slip rates when sensor readings are late or missing. The test reports how often the controller issues a forecast and assesses changes to the controller separately. [Technical protocol](neurotranslation-technical.html#forecast-calibration) · [Simple protocol](neurotranslation-simple.html#forecast-calibration)

Recent ultrasound lengths beat both five-pass forecasts at all {{ spell(int(N('papers/current/results/walking-forecast-comparisons.json', 'shin_muscle/pace_count'))) }} walking paces. In a separate study, a compact model forecast heel height with less error than the frozen five-pass model for all {{ spell(int(N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/development_people'))) }} walkers at a treadmill setting left out of fitting ({{ N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/five_pass_comparison/settings_kn_per_m/80/metrics/heel_and_clearance__compact_152/vertical_mae_mm', 3) }} versus {{ N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/five_pass_comparison/settings_kn_per_m/80/metrics/heel_and_clearance__five_pass/vertical_mae_mm', 3) }} mm with heel-to-belt distance). [Technical results](neurotranslation-technical.html#heel-position-forecast) · [Simple results](neurotranslation-simple.html#heel-position-forecast)

In one macaque recording, hand position and handle force helped restore 32 of 49 shuffled neural channel names after 16 calibration trials. [Technical](neurotranslation-technical.html#channel-assignment) · [Simple](neurotranslation-simple.html#channel-assignment).

On a separate day from the same macaque, correcting the simulated forces reduced hand forecast error from 2.126 to 2.022 mm. The trials left the difference from direct position correction unresolved. [Technical](neurotranslation-technical.html#handle-physics) · [Simple](neurotranslation-simple.html#handle-physics).

Motion-only forecasts trained on Han transferred differently to two other macaques. A separate motion-and-force model reduced error by 0.219 mm against a linear baseline in the first 200 ms after a recorded disturbance. [Technical](neurotranslation-technical.html#handle-transfer) · [Simple](neurotranslation-simple.html#handle-transfer) · [Results](results/handle-transfer-results.json) · [Try the Han handle experiment](https://eliminatenoise.github.io/NeuroTranslation/area2-handle-dynamics/).

Recent motion and measured torque improved a 300 ms wrist torque forecast for seven people performing the same guided task. Adding surface muscle readings raised mean error in this test. [Technical results](neurotranslation-technical.html#wrist-torque-forecast) · [Simple results](neurotranslation-simple.html#wrist-torque-forecast).


Both papers are working drafts and have not been peer reviewed.

## Where each study is

Each link opens the NeuroTranslation article at the study's row in appendix B, the table of every study (the macaque study at appendix A, where it is told in full). The study numbers are those of the [studies page](https://github.com/eliminatenoise/NeuroTranslation/blob/main/benchmarks/README.md) of the repository, which lists every study with its results.

{{ page_table_md() }}

## The files beside the papers

- [`NOTICE.md`](NOTICE.md): the datasets, trained models, simulators and typefaces the papers rely on, with its licence and the credit it is owed. The two font licence texts are in [`third-party-notices/`](third-party-notices/).
- [`results/`](results/): the small result files of the studies that have no folder of their own in the repository: [`link-macaque.json`](results/link-macaque.json), [`earlier-decoding.json`](results/earlier-decoding.json), [`finger-intent-and-replay.json`](results/finger-intent-and-replay.json), [`simulated-arm.json`](results/simulated-arm.json), [`phrase-policy.json`](results/phrase-policy.json), [`muscle-pulse.json`](results/muscle-pulse.json) and [`template-mesh.json`](results/template-mesh.json). The [NDT3 readout results](results/ndt3-readout-transfer.json) give the recording dates, scoring counts and aggregate scores by day. Beside them, [`training-diagnostic-summary.json`](training-diagnostic-summary.json) is the long training run's own summary.
- [`manifest.json`](manifest.json): the checksum and page count of each PDF and of every file here, and the page of each study. [`font-provenance.json`](font-provenance.json): the fonts each PDF embeds.

Extract the complete folder, then open [index.html](index.html). Both papers, all four PDFs and the study links within each paper work offline. External sources and experiments require an internet connection. All dataset credits of the repository: [docs/RIGHTS.md](https://github.com/eliminatenoise/NeuroTranslation/blob/main/docs/RIGHTS.md).
