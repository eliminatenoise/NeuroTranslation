# Forecasting muscle signals from brain activity · Technical

Both decoders receive 320 ms of cortical spike history at the same forecast times. NDT3 receives 20 ms spike counts, compact NeuroTranslate receives 40 ms counts, and the target averages the two 20 ms muscle-envelope bins ending 100 ms after issue. The envelope is a processed measure of muscle electrical activity. The models receive no past muscle signal. Force would require a separate measurement.

Each animal supplies two fitting days and one earlier tuning day. Calibration uses the same candidate procedures for each model and animal. The muscle-specific fit adjusts each output’s scale and offset or chooses a constant. The joint procedure can use other outputs, with its fitting rule chosen on the tuning day. The 45-million-parameter NDT3 weights had already been tuned for the M1 task. Five-pass NeuroTranslate 0.1 uses a frozen backbone with a fitted output. The compact component has its own weights.

| Forecast | Separate fit for each muscle, L | Separate fit for each muscle, X | Joint output fit, L | Joint output fit, X |
| --- | ---: | ---: | ---: | ---: |
| Training median | 0.5612 | 0.4594 | 0.5612 | 0.4594 |
| Compact NeuroTranslate component | 0.7406 | 0.4088 | 0.6300 | 0.3976 |
| M1-tuned NDT3, 45M | 0.4176 | 0.4326 | 0.5224 | 0.4299 |
| Full five-pass NeuroTranslate 0.1 with a fitted output | 0.7485 | Unmeasured | 0.6538 | Unmeasured |

Lower is better. Absolute error is divided by each muscle’s fitting standard deviation. Muscles and observations are averaged within day, then days receive equal weight. L contributed 641 scored times over three later days, X contributed 898 over four. Forecast times and dates overlap earlier project evaluations, and all three L dates occur in the NDT3 checkpoint’s tuning history. The NDT3 implementation used the published weights on a CPU. Numerical agreement with the original GPU kernels has yet to be established. These are descriptive development results for a future-muscle task. The official FALCON M1 task uses the current time and a separate evaluation split. [Daily scores and recording dates](scores.json) · [Simple edition](README.md)

The recordings are by Adam G. Rouse and Marc H. Schieber. NDT3 is by Joel Ye and colleagues. [FALCON M1-A data](https://dandiarchive.org/dandiset/000941) · [FALCON M1-B data](https://dandiarchive.org/dandiset/001209) · [NDT3 source code](https://github.com/joel99/ndt3/tree/877f9f5edbcd47f20af6e6c0ba11926da7a22354) · [Official challenge](https://github.com/snel-repo/falcon-challenge)
