# Optical marker forecasts

## Simple

Eight earlier observations helped predict where 53 body markers would be one tenth of a second later. On six newly opened recordings, the average error fell from **8.23 mm to 7.57 mm** compared with the three-observation geometry forecast. Extending recent velocity gave **10.89 mm**. Each of the six people improved by between 0.21 and 1.06 mm. These people were already kept outside fitting and assessed in the earlier study. The new recordings let us test different actions from those same people.

The three-observation forecast uses the latest positions, speed and change in speed. It groups 45 markers into 11 body regions and uses the latest view of each region to correct what it predicts. The shape fit needs at least three visible points that are sufficiently far from forming a straight line. For example, the points near the heel and toes move together as the foot turns. The other eight markers use the time-based prediction. Aristidou and Lasenby used nearby markers to recover missing readings during optical motion capture. These forecasts start with measured positions and compare the output with later optical readings. They give researchers a movement baseline for testing neural decoders. [Earlier optical marker prediction](https://www.andreasaristidou.com/MarkerPrediction)

The eight-observation model then shifts all markers in each region together. It scales each of seven changes to what the region would move in a tenth of a second at that speed. The fitting step gives each change a weight and discourages large weights. The same shift applies to every marker, so the spacing from the geometry forecast stays the same. It needs three markers in that region that stayed visible during the whole history. If a region has too few, it keeps the geometry forecast. The eight markers outside the regions can each receive an individual correction if that marker stayed visible. For each region the model sets a limit high enough to cover 95% of the correction lengths in fitting.

| Forecast | Two earlier development recordings | Six earlier assessment recordings | Six newly opened recordings |
| --- | ---: | ---: | ---: |
| Keep the last position | 39.67 mm | 31.15 mm | 32.03 mm |
| Extend recent velocity | 11.20 mm | 9.30 mm | 10.89 mm |
| Fit how much change in velocity to carry forward | 7.84 mm | 7.17 mm | 8.35 mm |
| Use the shape of each body region | 7.68 mm | 7.03 mm | 8.23 mm |
| Add the eight-observation correction | 7.06 mm | 6.62 mm | 7.57 mm |

The settings were fitted on 4,640 times from five recordings of four people doing the publisher's P01 action. The new recordings supply 8,090 forecast times from recovery movements and movement with another person. To calculate the mean error, measure the distance between the forecast point and its later recorded position. Give each person the same weight. In the earlier six-person assessment, three attention models also lowered the average error. Each made at least one person's forecast more than 0.05 mm worse than geometry alone. The linear correction passed that rule and was evaluated on the new recordings. The assessments use one optical tracking system. The publisher's test set remains reserved. [Technical](TECHNICAL.md)

RoboMoCap was released by Mayur Deshmukh, Aaron Tung, Junyi Li, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan under CC BY 4.0. The publisher provides the original recordings separately. This download contains the code, fitted settings and an example generator under CC0. [Dataset and licence](https://huggingface.co/datasets/BitRobot/robomocap/tree/20adb80c474c163fe451b5c4f994b665b3234024)

### Run the examples

Choose `Start-Windows.cmd` on Windows, `Start-macOS.command` on macOS or `./Start-Linux.sh` on Linux. Each launcher runs the three- and eight-observation examples and saves the files in a new folder that starts with `marker-example-`. Install NumPy with `python3 -m pip install numpy` on Linux or macOS, or `py -3 -m pip install numpy` on Windows. If your Python command is `python`, use `python -m pip install numpy`.

To run the eight-observation example yourself, use the two commands below. Replace `python3` with `py -3` if using the Windows Python launcher. The generator makes an invented recording that moves at a steady rate. Use the table above to compare accuracy on measured recordings. Choose new output filenames if these already exist.

```sh
python3 make_example.py eight.npz --observations 8
python3 marker_correction.py eight.npz eight-forecast.npz
```

### Use your own marker recordings

Use the names and order in `MODEL.json`. Put the positions in metres in an array named `positions` and mark the available points in a Boolean array named `visible`. The eight-observation file uses shapes `(examples, 8, 53, 3)` and `(examples, 8, 53)`. Give one observation every 25 milliseconds, ending at the time you want to predict from. The output array `ridge` holds the corrected forecast. The `current_visible` flags tell you which latest positions were available.

Run `python3 marker_forecast.py input.npz forecast.npz` to use the original three-observation model. Its arrays have three time slots for the positions from 100 ms ago, 50 ms ago and the present. Both methods give their outputs in metres. Keep both supplied settings files together for the eight-observation command. [Geometry settings](MODEL.json) · [Correction settings](CORRECTION.json)
