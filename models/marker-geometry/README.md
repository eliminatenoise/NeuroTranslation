# Optical marker forecasts

## Simple

This movement model predicts where 53 tracked points on a person will be one tenth of a second later. It reads three positions for each point. It first estimates where the point is heading and how its speed and direction are changing. Then it corrects the forecast using the relative positions of nearby markers. Predicting each foot marker independently can stretch the spacing between heel and toe. The correction pulls those positions closer to the shape seen in the latest reading.

The model groups 45 of the points into 11 regions, including the head, waist and feet. For each region it finds the turn and shift of the current shape closest to the predicted points. It moves the individual forecasts part of the way toward that shape. The other eight points use the time-based forecast. A region needs at least three visible points that form a triangle to estimate its turn. For a marker with a missing older reading, the model uses recent velocity if both readings for it are available. Otherwise it repeats the last position.

Aristidou and Lasenby used neighbouring markers to help recover missing readings during motion capture. Here the measured points give the model a starting position. The next readings show how far the forecast missed. That gives researchers a movement-only comparison for a decoder that also reads signals from the nervous system. [Earlier optical marker prediction](https://www.andreasaristidou.com/MarkerPrediction)

Four people supplied five recordings of one movement task, labelled P01 by the publisher. The optical system recorded 120 positions per second. We used 4,640 times from those recordings to fit how much change in velocity to carry forward and how much to correct each region's shape. In each case the model could keep the whole change, none of it or a quarter, half or three quarters. It chose the settings with the lowest average error across the four fitting people.

| Forecast | Two earlier development recordings | Six later assessment recordings |
| --- | ---: | ---: |
| Repeat the last position | 39.67 mm | 31.15 mm |
| Extend the latest speed and direction | 11.20 mm | 9.30 mm |
| Allow speed and direction to change using fitted settings | 7.84 mm | 7.17 mm |
| Apply the fitted shape correction as well | 7.68 mm | 7.03 mm |

The six assessment people supplied 7,359 forecast times across recovery movements, movement with objects and movement involving the surroundings. The shape correction lowered mean error by **0.14 mm** compared with the fitted time-based forecast. Improvements ranged from 0.08 to 0.24 mm per person. The average gives each person the same weight and measures the distance between predicted points and their later recorded positions. The six recordings came from the publisher's training pool and served as evaluation only in this project. The publisher's test set remains reserved. The comparison uses one optical tracking system and one body-marker layout. [Technical](TECHNICAL.md)

RoboMoCap was released by Mayur Deshmukh, Aaron Tung, Junyi Li, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan under CC BY 4.0. Download the original recordings from the dataset. This package provides the example code and fitted settings under CC0. [Dataset and licence](https://huggingface.co/datasets/BitRobot/robomocap/tree/20adb80c474c163fe451b5c4f994b665b3234024)

### Run the example

Extract the download. Run `Start-Windows.cmd` on Windows, `Start-macOS.command` on macOS or `./Start-Linux.sh` on Linux. The launcher saves the invented recording and four forecasts in a new folder whose name starts with `marker-example-`. If Python needs NumPy, run `python3 -m pip install numpy` on Linux or macOS, or `py -3 -m pip install numpy` on Windows. If your Python command is `python`, use `python -m pip install numpy`.

You can also run the two commands below in the extracted folder. Use `py -3` in place of `python3` if you use the Windows Python launcher. The first command makes an invented recording in which the points move steadily. The second saves the forecasts in a NumPy archive. Choose new filenames if those files already exist.

```sh
python3 make_example.py example.npz
python3 marker_forecast.py example.npz forecast.npz
```

The output arrays `hold`, `velocity`, `time_only` and `geometry` match the four methods in the table. Each point has three coordinates in metres in the original input frame. The `current_visible` array identifies points with a valid latest reading. Use it to leave out positions for points that disappeared from view.

### Use a recording

Give the program a NumPy archive containing `positions` and `visible`. For each forecast, supply the positions from 100 milliseconds ago, 50 milliseconds ago and the present. Put the marker names in the order in `MODEL.json` and mark each valid measurement true in `visible`. The arrays use shapes `(examples, 3, 53, 3)` for positions and `(examples, 3, 53)` for visibility. [Fitted settings](MODEL.json)
