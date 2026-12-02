# Forecasting muscle signals from brain activity · Simple

A macaque reaches for an object. Electrodes record activity in its brain and muscles. The models use the same 320 milliseconds of earlier brain activity to forecast readings from 16 muscles. The brain electrodes record brief electrical events called spikes. NDT3 counts the spikes in groups of 20 milliseconds. The compact NeuroTranslate model counts them in groups of 40 milliseconds. We smooth the muscle recordings to describe the level of electrical activity. For each muscle, the forecast targets the average of two 20-millisecond intervals. The second interval ends 100 milliseconds after the forecast is made. The models see no earlier muscle readings. A separate instrument would be needed to measure force. [Technical edition](TECHNICAL.md)

## Fitting and scoring

For each animal, two earlier recording days were used to adjust the forecasts and a third day was used to choose the adjustment. When muscles are fitted separately, each forecast can be scaled, shifted or replaced with a constant. The joint fit can also use the forecasts for other muscles. The same choices were available for each model and animal. One comparison needs no brain input. For each muscle it always predicts the middle reading from the fitting days.

We take the size of each miss and divide it by the standard deviation for that muscle on the fitting days. The standard deviation describes how spread out the readings were. This puts the muscles on the same scale even when one has a much larger signal. We average the scores across muscles and forecasts within each day, then let each day count equally. The first animal, L, contributed 641 forecast times over three days. The second animal, X, contributed 898 over four days. Lower error means the forecast came closer to the later reading.

| Forecast | Separate fit for each muscle, L | Separate fit for each muscle, X | Joint fit using other forecasts, L | Joint fit using other forecasts, X |
| --- | ---: | ---: | ---: | ---: |
| Middle reading from the fitting days | 0.5612 | 0.4594 | 0.5612 | 0.4594 |
| Compact NeuroTranslate | 0.7406 | 0.4088 | 0.6300 | 0.3976 |
| NDT3 tuned for this type of task, 45 million learned values | 0.4176 | 0.4326 | 0.5224 | 0.4299 |
| Full NeuroTranslate 0.1, five passes | 0.7485 | Unmeasured | 0.6538 | Unmeasured |

## Results and limits

On average across three days from L, NDT3 had a smaller error than both NeuroTranslate versions with either fit. The middle-reading rule also beat both NeuroTranslate versions on that average. Averaged across four days from X, compact NeuroTranslate had a smaller error than NDT3 and the middle-reading rule with either fit. NDT3 still beat compact NeuroTranslate on December 14 with the joint fit and on December 19 with the separate-muscle fit. [Day-by-day scores and dates](scores.json)

The compact model uses its own small set of learned values. For the full NeuroTranslate 0.1 Research Edition, the main model stayed fixed while we fitted the part that turns its output into a muscle forecast. It ran part of its calculation five times on the same input. We have a five-pass score for L in this comparison. The corresponding result for X remains unmeasured here.

These recording days have already been used in development. The three later days from L also appear among the recordings used to tune this NDT3 checkpoint, the saved version of the model used here. We ran the published NDT3 weights on a central processor (CPU). We have yet to check that it gives the same numbers as the original graphics processor (GPU) implementation. The official FALCON M1 challenge estimates muscle readings for the current time and uses a separate test split. The scores here describe a forecast of a future reading on these two animals. [NDT3 paper](https://papers.nips.cc/paper_files/paper/2025/file/a00000e6a2208172700510bcd69d48e9-Paper-Conference.pdf) · [NDT3 source code](https://github.com/joel99/ndt3/tree/877f9f5edbcd47f20af6e6c0ba11926da7a22354) · [FALCON challenge](https://github.com/snel-repo/falcon-challenge)

Adam G. Rouse and Marc H. Schieber collected the recordings. Joel Ye and colleagues developed NDT3. [Recordings for L](https://dandiarchive.org/dandiset/000941) · [Recordings for X](https://dandiarchive.org/dandiset/001209)
