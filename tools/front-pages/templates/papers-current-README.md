# NeuroTranslation and Brain2Body

NeuroTranslate proposes to decouple a brain's intended action from the body that carries it out. The paper examines physics in training and deployment, linked neural, muscle, movement and force recordings, and transfer to biological and robotic bodies. [Read the implications in the Simple edition](neurotranslation-simple.pdf#nameddest=cross-body-control).

NDT3 forecasts helped train the last step of NeuroTranslate 0.1 on macaque L. Normalized muscle-forecast error fell by 14.4% against fitting to recordings alone. On macaque X, the existing model gave smaller errors than L's transferred readout. The comparisons used previously studied recordings. [Technical results](neurotranslation-technical.pdf#nameddest=ndt3-readout-transfer) · [Simple results](neurotranslation-simple.pdf#nameddest=ndt3-readout-transfer).

NeuroTranslation tests how much brain and muscle recordings add to forecasts that already use recent movement. It reports all {{ n_in_papers() }} studies in the numbered table. Chapter 7 adds walking forecasts and a separate Next Neuron Prediction test on one rat recording.

*Brain2Body: The Next Generation In Body-Brain Interfacing.* proposes testing what a person retains after a machine stops guiding their hand through a skill. The paper reports no experiment on skill retention.

Start with Simple for a step-by-step explanation. Technical gives the methods and results in a more compact form.

| | Technical | Simple |
| --- | --- | --- |
| NeuroTranslation | [PDF, {{ pages(0) }} pages](neurotranslation-technical.pdf) | [PDF, {{ pages(1) }} pages](neurotranslation-simple.pdf) |
| Brain2Body | [PDF, {{ pages(2) }} pages](brain2body-technical.pdf) | [PDF, {{ pages(3) }} pages](brain2body-simple.pdf) |

The paper proposes checking how well forecast probabilities match measured slip rates when sensor readings are late or missing. The test reports how often the controller issues a forecast and assesses changes to the controller separately. [Technical protocol](neurotranslation-technical.pdf#page=54) · [Simple protocol](neurotranslation-simple.pdf#page=63)

Recent ultrasound lengths beat both five-pass forecasts at all {{ spell(int(N('papers/current/results/walking-forecast-comparisons.json', 'shin_muscle/pace_count'))) }} walking paces. In a separate study, a compact model forecast heel height with less error than the frozen five-pass model for all {{ spell(int(N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/development_people'))) }} walkers at a treadmill setting left out of fitting ({{ N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/five_pass_comparison/settings_kn_per_m/80/metrics/heel_and_clearance__compact_152/vertical_mae_mm', 3) }} versus {{ N('papers/current/results/walking-forecast-comparisons.json', 'heel_position/five_pass_comparison/settings_kn_per_m/80/metrics/heel_and_clearance__five_pass/vertical_mae_mm', 3) }} mm with heel-to-belt distance). [Technical results](neurotranslation-technical.pdf#nameddest=heel-position-forecast) · [Simple results](neurotranslation-simple.pdf#nameddest=heel-position-forecast)

In one macaque recording, hand position and handle force helped restore 32 of 49 shuffled neural channel names after 16 calibration trials. [Technical](neurotranslation-technical.pdf#nameddest=channel-assignment) · [Simple](neurotranslation-simple.pdf#nameddest=channel-assignment).

On a separate day from the same macaque, correcting the simulated forces reduced hand forecast error from 2.126 to 2.022 mm. The trials left the difference from direct position correction unresolved. [Technical](neurotranslation-technical.pdf#nameddest=handle-physics) · [Simple](neurotranslation-simple.pdf#nameddest=handle-physics).

Motion-only forecasts trained on Han transferred differently to two other macaques. A separate motion-and-force model reduced error by 0.219 mm against a linear baseline in the first 200 ms after a recorded disturbance. [Technical](neurotranslation-technical.pdf#nameddest=handle-transfer) · [Simple](neurotranslation-simple.pdf#nameddest=handle-transfer) · [Results](results/handle-transfer-results.json) · [Try the Han handle experiment](https://eliminatenoise.github.io/NeuroTranslation/area2-handle-dynamics/).

Recent motion and measured torque improved a 300 ms wrist torque forecast for seven people performing the same guided task. Adding surface muscle readings raised mean error in this test. [Technical results](neurotranslation-technical.pdf#nameddest=wrist-torque-forecast) · [Simple results](neurotranslation-simple.pdf#nameddest=wrist-torque-forecast).


These papers are working drafts. Project reviewers checked the results against their sources and read the current text for clarity. They have not been peer reviewed.

## Where each study is

Each link opens the NeuroTranslation PDF at the study's row in appendix B, the table of every study (the macaque study at appendix A, where it is told in full). The study numbers are those of the [studies page](https://github.com/eliminatenoise/NeuroTranslation/blob/main/benchmarks/README.md) of the repository, which lists every study with its results. A PDF reader that ignores the link's destination opens at the first page; the page number is in the link's text.

{{ page_table_md() }}

## The files beside the papers

- [`NOTICE.md`](NOTICE.md): the datasets, trained models, simulators and typefaces the papers rely on, with its licence and the credit it is owed. The two font licence texts are in [`third-party-notices/`](third-party-notices/).
- [`results/`](results/): the small result files of the studies that have no folder of their own in the repository: [`link-macaque.json`](results/link-macaque.json), [`earlier-decoding.json`](results/earlier-decoding.json), [`finger-intent-and-replay.json`](results/finger-intent-and-replay.json), [`simulated-arm.json`](results/simulated-arm.json), [`phrase-policy.json`](results/phrase-policy.json), [`muscle-pulse.json`](results/muscle-pulse.json) and [`template-mesh.json`](results/template-mesh.json). The [NDT3 readout results](results/ndt3-readout-transfer.json) give the recording dates, scoring counts and aggregate scores by day. Beside them, [`training-diagnostic-summary.json`](training-diagnostic-summary.json) is the long training run's own summary.
- [`manifest.json`](manifest.json): the checksum and page count of each PDF and of every file here, and the page of each study. [`font-provenance.json`](font-provenance.json): the fonts each PDF embeds.

Keep the files of this folder together so that the links between them work. You can also open the [reading index](index.html) in a browser. All dataset credits of the repository: [docs/RIGHTS.md](https://github.com/eliminatenoise/NeuroTranslation/blob/main/docs/RIGHTS.md).
