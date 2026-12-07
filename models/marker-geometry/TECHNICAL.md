# Optical marker forecasts

## Technical

The 100 ms optical marker prediction has two stages. Write the measurements at 0, −50 and −100 ms as $x_0$, $x_1$ and $x_2$. Extrapolate the latest velocity as $x_0+2(x_0-x_1)$ and add a fitted fraction of $3(x_0-2x_1+x_2)$. Project 45 markers in 11 regions toward the rigid rotation and translation of the current shape that minimizes squared forecast distance. The projection requires at least three visible markers and rejects nearly collinear groups. The other eight use the fitted time forecast. Aristidou and Lasenby used local marker geometry to recover missing readings. This comparison uses it to forecast available markers and supplies a movement-only baseline for neural decoders. [Geometry settings](MODEL.json) · [Earlier optical marker prediction](https://www.andreasaristidou.com/MarkerPrediction)

The correction uses eight inputs spaced 25 ms apart, ending at the issue time. Multiply each of the seven changes in region centre by four and combine the vectors using fitted weights. Each fitting person has equal weight. The least-squares fit penalizes squared weights by 0.0001 in squared metres. Limit the shift to the 95th percentile of measured correction lengths in fitting. Apply it uniformly to the region's available markers, preserving their predicted spacing. Disable a region's correction with fewer than three markers visible throughout its history. Apply the same rule to individual uncovered markers, requiring their full history. [Correction settings](CORRECTION.json)

The fit used 4,640 times from five P01 recordings of four people, with 120 Hz raw optical sampling. The six newly opened sessions contributed 8,090 100 ms forecasts. They came from the same six people withheld from fitting in the earlier assessment. The actions include dynamic recovery and movement with another person. The evaluation uses equal-person mean 3D error in millimetres on measured markers in one capture system. The publisher's test split remains reserved.

| Forecast | Two earlier development recordings | Six earlier assessment recordings | Six newly opened recordings |
| --- | ---: | ---: | ---: |
| Hold | 39.67 | 31.15 | 32.03 |
| Recent velocity | 11.20 | 9.30 | 10.89 |
| Fitted time-only forecast | 7.84 | 7.17 | 8.35 |
| Three-observation geometry | 7.68 | 7.03 | 8.23 |
| Eight-observation correction | 7.06 | 6.62 | 7.57 |

The correction improved each of the six people on the new recordings by 0.21 to 1.06 mm. In the earlier six-person assessment, three attention runs reduced mean error but each increased one or more individual errors by more than 0.05 mm. Only the linear correction passed the individual error gate and advanced to the new recordings. RoboMoCap observations are by Mayur Deshmukh, Aaron Tung, Junyi Li, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan, distributed separately under CC BY 4.0. The package contains the code and settings under CC0. [Source paper](https://arxiv.org/abs/2611.10994) · [Dataset and licence](https://huggingface.co/datasets/BitRobot/robomocap/tree/20adb80c474c163fe451b5c4f994b665b3234024)

The Linux, macOS and Windows launchers run both examples. With Python and NumPy, use `python3 make_example.py eight.npz --observations 8` and `python3 marker_correction.py eight.npz eight-forecast.npz`. Install NumPy with `python3 -m pip install numpy`. For the Windows Python launcher, substitute `py -3` for `python3`.

Use `positions` in metres with shape `(examples, 8, 53, 3)` and Boolean `visible` with shape `(examples, 8, 53)`. Marker order is in `MODEL.json`. The corrected output field is `ridge`. The output also carries the four reference forecasts and the `current_visible` mask. For the three-observation interface, use `marker_forecast.py` with three time slots and the same remaining dimensions. [Simple](README.md)
