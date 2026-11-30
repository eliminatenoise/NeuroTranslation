# Wrist torque forecasts

**Simple**

Try the included example to see how NeuroTranslate 0.1 forecasts wrist torque. Torque describes how strongly something twists around a point. The unit is the newton-metre, written N·m. In this study a machine measured the torque at the wrist as it guided the hand through bending and straightening.

## Run the example

1. Extract the ZIP and open a terminal in the resulting folder. Use Python 3.10 or newer.
2. Create a place for the software this model needs. On Linux or macOS run `python3 -m venv .venv`, then run `.venv/bin/python -m pip install -r requirements.txt`. On Windows run `py -3 -m venv .venv`, then run `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Installing packages for the first time usually needs internet access. The forecast itself runs offline.
3. Use the launcher for your operating system. In a Linux terminal run `sh "./Launch Linux.sh"`. In the macOS Terminal run `sh "./Launch macOS.command"`. In Windows PowerShell run `& '.\Launch Windows.cmd'`. You can also run the Python example directly with `.venv/bin/python forecast.py example.csv` on Linux or macOS, or `.venv\Scripts\python.exe forecast.py example.csv` on Windows.
4. Read the forecast next to the comparison that repeats the latest torque. Each gives a number for 100, 300 and 600 milliseconds into the future. The example uses invented readings so it only demonstrates how the program runs.

## Use a recording

Make a file with the four headings from `example.csv`. Give it eight rows, ordered from oldest to newest, with 0.050 seconds between rows. For each row, copy the original Position and Velocity values at that time. Keep their original units and minus signs. The sign of velocity tells the model which way the wrist is moving. Enter the average measured torque over the preceding 50 milliseconds. Run the same command with the path to your file in place of `example.csv`.

An output of 0.7 N·m at 300 milliseconds means the model expects the **average** over the 50 milliseconds ending at that future point to be 0.7 N·m. Each forecast uses recent torque as a starting value and predicts how much that value will change. The program averages three versions of the same model.

## Compare the results

The study used the wrist recordings in version 6 of BHaM. Data from 17 people helped the model learn, and data from six others helped choose which settings to keep. The final scores came from seven different people. Each person counted equally. The motion, torque and muscle readings shared the recording clock. Any forecast window that crossed a gap was left out of scoring.

| Information used | 100 milliseconds | 300 milliseconds | 600 milliseconds |
| --- | ---: | ---: | ---: |
| Repeat latest measured torque | 0.484 | 0.809 | 1.124 |
| Motion | 0.873 | 0.931 | 0.964 |
| Motion and muscle readings | 1.025 | 1.090 | 1.163 |
| Motion and measured torque | 0.428 | 0.633 | 0.788 |
| Motion, measured torque and muscle readings | 0.446 | 0.709 | 0.904 |

The numbers show how far the forecast was from what the device recorded on average, in N·m. Lower means closer. Across 7,033 comparisons at 300 milliseconds, motion and measured torque reduced the average error by 0.176 N·m. All seven people saw a smaller error than when repeating their latest torque. Resampling the people gave a 95% range of 0.120 to 0.248 N·m for the improvement.

Surface muscle readings are electrical signals picked up at the skin. Adding them raised the 300-millisecond error from 0.633 to 0.709 N·m. We had set a target of reducing the error by at least 0.15 N·m and at least 5 percent against each of two comparisons. One was the model using motion and measured torque. The other looked at how torque had been changing. The tuning data showed that the latter rule worked best at 300 milliseconds by repeating the latest value. The range of likely gains across people also had to stay above zero.

We tested timing by giving the same model muscle readings from 400 milliseconds earlier and by reassigning readings to different channel positions. To establish a timing benefit, the range of likely gains had to stay above zero in both comparisons. The muscle-input model fell short on the main target and the timing test.

The model in this download uses motion and measured torque. It needs a torque measurement at the time of the forecast. The figures apply to the device-guided wrist task. Everyday movement and other equipment need their own tests. [Full comparison](results.json) · [BHaM v6 data, CC BY 4.0](https://doi.org/10.34740/kaggle/ds/7895310) · [Study methods](https://doi.org/10.1038/s41597-026-06939-4)
