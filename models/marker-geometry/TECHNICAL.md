# Optical marker forecasts

## Technical

Forecast XYZ positions 100 ms ahead from samples at −100, −50 and 0 ms. Use the order in `MODEL.json` and metres in the input frame. For the latest and previous positions $x_0,x_1$, the velocity baseline is $x_0+2(x_0-x_1)$. The time-only fit adds a fraction of $3(x_0-2x_1+x_2)$, where $x_2$ is the oldest input.

The geometry fit groups 45 of 53 markers into 11 body regions. Within each group it fits the proper rotation and translation of the current shape that minimizes squared distance to the time-only forecast. A fitted fraction interpolates between the two positions. Three noncollinear visible points are required. Missing older samples fall back to velocity when available or the last position. The remaining eight markers use the time-only rule. The `current_visible` mask identifies usable outputs. [Fitted parameters](MODEL.json)

Aristidou and Lasenby estimated missing markers during optical motion capture. This study forecasts available markers and measures their predicted positions against later optical readings. The result provides a movement-only baseline for comparisons with neural decoders. [Earlier optical marker prediction](https://www.andreasaristidou.com/MarkerPrediction)

The fit used 4,640 forecasts from five P01 recordings of four people at 120 Hz. Per-region fractions were selected on those people from 0, 0.25, 0.5, 0.75 and 1. The six-person evaluation used 7,359 times spanning dynamic recovery, locomotion with object handling and environment-coupled whole-body movement. The recordings came from the publisher's training pool and were withheld from fitting here. Publisher test recordings remain reserved. Errors are mean 3D distance in millimetres over observed markers, averaged with equal weight per person.

| Forecast | Two earlier development recordings | Six later assessment recordings |
| --- | ---: | ---: |
| Hold | 39.67 | 31.15 |
| Recent velocity | 11.20 | 9.30 |
| Fitted time-only forecast | 7.84 | 7.17 |
| Fitted shape correction | 7.68 | 7.03 |

The geometry term reduced mean error by 0.14 mm relative to the time-only fit. Improvements ranged from 0.08 to 0.24 mm across the six people. The evidence concerns one optical tracking system and body-marker layout. The CC BY 4.0 source recordings are available separately and were released by Mayur Deshmukh, Aaron Tung, Junyi Li, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan. The download includes the code and fitted settings under CC0. [Dataset and licence](https://huggingface.co/datasets/BitRobot/robomocap/tree/20adb80c474c163fe451b5c4f994b665b3234024)

With Python and NumPy installed, use a platform launcher to generate the example in a new `marker-example-` folder. The explicit commands are `python3 make_example.py example.npz` and `python3 marker_forecast.py example.npz forecast.npz`. Use `python3 -m pip install numpy` if needed. For the Windows Python launcher, replace `python3` with `py -3` in those commands. The input fields are `positions` shaped `(examples, 3, 53, 3)` and Boolean `visible` shaped `(examples, 3, 53)`. The outputs are `hold`, `velocity`, `time_only` and `geometry`, with the `current_visible` mask. [Simple](README.md)
