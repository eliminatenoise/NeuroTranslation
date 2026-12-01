# Wrist torque forecasts

**Technical**

Extract the ZIP. With Python 3.10 or newer, open a terminal in the extracted folder and install the dependencies. The first install needs internet access unless the packages are already available locally. Forecasts run offline.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python forecast.py example.csv
```

On Windows create the environment with `py -3 -m venv .venv` and use `.venv\Scripts\python.exe` in place of `.venv/bin/python`. Run the included launcher with `sh "./Launch Linux.sh"`, `sh "./Launch macOS.command"` or `& '.\Launch Windows.cmd'` in PowerShell. `example.csv` contains synthetic input. The output pairs the forecast with a baseline that repeats the most recent torque.

## Measurements and forecasts

Provide eight consecutive samples with columns `time_s`, `position`, `velocity` and `torque_Nm`. Space rows by 0.050 s, oldest first. Use the signed native Biodex position and velocity at each row time. Torque is the mean of the preceding 50 ms, ending at that row. Each output is the measured quantity the model forecasts, a 50 ms mean ending 100, 300 or 600 ms after the final input row.

The released reference averages three full FP32 fits. They reuse a hand model's attention block and time-position table, with a wrist input layer and torque output layer. Each fit learned a correction to recent measured torque. Checkpoints and repeated block passes were chosen on six development participants. The 17 fitting participants, six development participants and seven evaluation participants were disjoint. Forecasts were sealed before scoring. Scores average the absolute error within each held participant and then weight people equally.

## Held results

| Inputs or rule | 100 ms | 300 ms | 600 ms |
| --- | ---: | ---: | ---: |
| Repeat latest measured torque | 0.484 | 0.809 | 1.124 |
| Motion | 0.873 | 0.931 | 0.964 |
| Motion and surface muscle readings | 1.025 | 1.090 | 1.163 |
| Motion and measured torque | 0.428 | 0.633 | 0.788 |
| Motion, measured torque and surface muscle readings | 0.446 | 0.709 | 0.904 |

All values are mean absolute errors in N·m. The 300 ms comparison covered 7,033 windows. The released reference improved on repeating torque for all seven people, with a mean gain of 0.176 N·m and a 95% participant-bootstrap interval of 0.120 to 0.248 N·m. It requires recent torque measurements. [Full comparison](results.json)

Adding muscle readings raised the 300 ms mean error from 0.633 to 0.709 N·m. The planned test required improvements of at least 0.15 N·m and 5% over both motion with torque and the physical trend, with positive paired intervals. Development data selected zero continuation of the trend at 300 ms, so that comparison repeats the latest torque. The separate timing test required positive intervals against both 400 ms older muscle readings and readings reassigned to different channel positions. The muscle-input model fell short on both tests.

The BHaM v6 wrist task used a dynamometer to guide flexion and extension. The reader matched raw sensor clocks and excluded windows that cross missing observations. Source torque is in N·m. The input scale for position and velocity follows the recording. Free movement and other measuring devices need separate tests. [BHaM v6 data, CC BY 4.0](https://doi.org/10.34740/kaggle/ds/7895310) · [Methods](https://doi.org/10.1038/s41597-026-06939-4)
