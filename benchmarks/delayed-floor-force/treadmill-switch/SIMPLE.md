# Treadmill force forecasts

Simple

With the latest 80 ms of force hidden, the switch reduced average error from **21.643 to 20.889 N·s**, a **3.5% improvement** over holding the newest available reading steady. Error fell for 30 of 41 participants. The same fixed rule ran across all 6,150 windows.

## What the tool does

An instrument beneath each treadmill belt measured the force between the feet and the belt. We used the upward component of each belt's readings separately. The tool predicts how much of that force adds up over the next tenth of a second. This total is called impulse and is measured in newton-seconds, written N·s. We checked every forecast against the total from 30 recorded samples at 300 samples per second. We kept signed readings so values below zero subtract from the measured total. The forecasts have a minimum of zero.

The test used one comfortable-speed recording from each of 41 participants. We used a separate person's recording to check that the plates and the file clock were read correctly. A forecast starts at 200 ms and starts again every 400 ms. That gap in the schedule keeps the future readings for one forecast out of the past readings used by another.

## Choose the forecast

Give the tool eight force readings, each the average of a 20 ms period, oldest first. Start with all eight readings. To simulate a delay, hide the four newest averages. The tool selects a method from the available values.

| Readings available | Last available force average | Forecast used |
| --- | --- | --- |
| Complete | Any value | Recent trend |
| Last 80 ms hidden | Below 20 N | Hold steady |
| Last 80 ms hidden | At least 20 N | Mixed-activity model |

Hold steady carries the latest available reading forward. Recent trend calculates how fast the last three readings are changing and carries that line into the forecast. Both keep force at or above zero. Zero load always predicts zero. The walking model learned from level, heel and toe walking. The mixed-activity model also saw stair steps. Their saved parameters remained fixed. The first applies its attention calculation once and the second applies it three times. That calculation compares readings in the time window.

The load groups use the old 20 ms average that ends 80 ms before issue. It is available even when the newest four readings are hidden. A quiet plate can begin to carry load after that reading. Each group contains exactly the same windows in both tests. The switch called the trained model on 3,741 of 6,150 delayed windows. Adding 4,096 N to each hidden reading left the forecasts identical. Forecasts were saved before reading the corresponding future samples.

## Read the results

The error columns give mean absolute error in N·s. We first averaged the errors for each participant, then gave each participant equal weight. Lower numbers mean a forecast was closer to what the plate recorded.

| Force gap | Method | Recently loaded, 3,741 | Quiet, 2,409 | All 6,150 |
| --- | --- | ---: | ---: | ---: |
| 0 ms | Hold steady | 11.073 | 10.543 | 10.859 |
| 0 ms | Recent trend | 10.650 | 10.379 | 10.541 |
| 0 ms | Zero load | 39.980 | 17.743 | 31.315 |
| 0 ms | Walking model | 10.760 | 14.982 | 12.420 |
| 0 ms | Mixed-activity model | 10.450 | 13.713 | 11.732 |
| 0 ms | Switch | 10.650 | 10.379 | 10.541 |
| 80 ms | Hold steady | 24.133 | 17.762 | 21.643 |
| 80 ms | Recent trend | 36.232 | 17.662 | 28.921 |
| 80 ms | Zero load | 39.980 | 17.743 | 31.315 |
| 80 ms | Walking model | 22.925 | 20.432 | 21.956 |
| 80 ms | Mixed-activity model | 22.890 | 21.839 | 22.480 |
| 80 ms | Switch | 22.890 | 17.762 | 20.889 |

The mean reduction over hold with the gap was 0.755 N·s. The paired 95% interval was 0.444 to 1.068 N·s. The predeclared advance test required at least 2% lower average error than the simple default, a positive paired interval on all and on loaded windows, and lower all-window error than both trend and zero. The switch met all these conditions and matched its simple branches exactly.

We estimated how much the results could vary by sampling people again 4,000 times and comparing the methods on the same selected people each time. The middle 95% of those differences gives the interval above.

In the quiet group with the gap, trend scored 17.662 N·s and zero load scored 17.743 N·s. Both had lower error than the selected hold rule at 17.762 N·s. With complete readings, the switch and trend tied across all windows at 10.541 N·s and led on quiet windows at 10.379 N·s. The mixed model led on recently loaded windows at 10.450 N·s, compared with 10.650 N·s for trend.

## Run the checkpoint

Extract the download. Install Python 3.12 or newer, NumPy and CPU PyTorch. Run the launcher for your computer to try three invented examples. From a terminal in the extracted folder you can also run **python model/forecast.py model/example.json**.

The extracted Linux launcher was checked with Python 3.13.15, NumPy 2.5.3 and CPU PyTorch 2.14.1. For your own example, copy **model/example.json** and replace the numbers in **force_N** with your eight averages in newtons. With a gap, put **null** in each of the last four slots. The result names the chosen method and estimates the next 100 ms of impulse. [Scores in JSON](results.json) · [Technical](TECHNICAL.md)

The rule uses force only. We set it from the Dijon overground comparison and tested it on the treadmill archive. Other project models had used this treadmill archive earlier. The force checkpoints were fitted on the separate Lencioni recordings. The hidden gap was applied to a recording, so the evidence concerns the simulated timing and these walking conditions. [Dijon comparison](https://github.com/eliminatenoise/NeuroTranslation/tree/main/benchmarks/delayed-floor-force/dijon) · [Original force checkpoints](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/)

The treadmill recordings are by Claudiane A. Fukuchi, Reginaldo K. Fukuchi and Marcos Duarte. The underlying data carry CC BY 4.0. This comparison turns each native force history into 20 ms averages and measures the resulting forecast error. [Study](https://peerj.com/articles/4640/) · [Versioned data](https://doi.org/10.6084/m9.figshare.5722711.v2) · [Data licence](https://creativecommons.org/licenses/by/4.0/)
