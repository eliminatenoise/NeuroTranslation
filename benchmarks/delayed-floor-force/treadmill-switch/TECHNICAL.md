# Treadmill force forecasts

Technical

With the latest 80 ms of force hidden, the switch reduced average error from **21.643 to 20.889 N·s**, a **3.5% improvement** over holding the newest available reading steady. Error fell for 30 of 41 participants. The same fixed rule ran across all 6,150 windows.

## Measurements and clock

Evaluate 41 WBDS T05 recordings and both calibrated force channels. The excluded engineering recording verified the selective reader against two independent decoders. The 150 Hz file layout contains two force samples per frame at 300 Hz. Use the calibrated upward component. Forecasts begin at 200 ms plus multiples of 400 ms. Each input has eight six-sample means over 160 ms. The target sums the next 30 native signed readings and divides by 300, in N·s. Forecasts are nonnegative. No target interval overlaps the input interval of a different forecast.

## Fixed algorithm

| Readings available | Last available force average | Forecast used |
| --- | --- | --- |
| Complete | Any value | Recent trend |
| Last 80 ms hidden | Below 20 N | Hold steady |
| Last 80 ms hidden | At least 20 N | Mixed-activity model |

Holding the last available mean integrates that force over 100 ms with a floor of zero. Trend fits the final three available means and sums five future 20 ms impulses after clipping their predicted forces at zero. Zero load predicts zero. The prior walking-only and mixed-activity attention checkpoints run in FP32. Their single and three passes are unchanged. Walking uses level, heel and toe examples. Mixed adds the step tasks. The switch loads the mixed checkpoint on qualifying 80 ms histories. The selector uses the last shared 20 ms bin, from 100 to 80 ms before issue, to form the ≥20 N and <20 N groups. The delayed condition selected 3,741 of 6,150 windows for the mixed branch. Adding 4,096 N to the four withheld bins preserved the exact forecast bytes. The selective reader opened the outcomes after sealing the forecasts.

## Results

Report equal-participant mean absolute error in N·s on matching windows at both gaps. Each group has support from all 41 participants.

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

Use paired participant resampling with 4,000 draws, seed 3469 and the 2.5th and 97.5th percentiles.

In the quiet group with the gap, trend scored 17.662 N·s and zero load scored 17.743 N·s. Both had lower error than the selected hold rule at 17.762 N·s. With complete readings, the switch and trend tied across all windows at 10.541 N·s and led on quiet windows at 10.379 N·s. The mixed model led on recently loaded windows at 10.450 N·s, compared with 10.650 N·s for trend.

## Run the checkpoint

Extract the ZIP and use its launcher with Python 3.12 or later, NumPy and CPU PyTorch. The command is **python model/forecast.py model/example.json**. Each JSON case takes **force_N** with eight chronological 20 ms means in newtons. Use **null** for all four final positions with an 80 ms gap. It returns the selected method and nonnegative impulse forecast over 100 ms. The extracted Linux launcher was checked with Python 3.13.15, NumPy 2.5.3 and CPU PyTorch 2.14.1. The bundled example uses invented values. [Scores in JSON](results.json) · [Simple](SIMPLE.md)

The rule uses force only. We set it from the Dijon overground comparison and tested it on the treadmill archive. Other project models had used this treadmill archive earlier. The force checkpoints were fitted on the separate Lencioni recordings. The hidden gap was applied to a recording, so the evidence concerns the simulated timing and these walking conditions. [Dijon comparison](https://github.com/eliminatenoise/NeuroTranslation/tree/main/benchmarks/delayed-floor-force/dijon) · [Original force checkpoints](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/)

The treadmill recordings are by Claudiane A. Fukuchi, Reginaldo K. Fukuchi and Marcos Duarte. The underlying data carry CC BY 4.0. This comparison turns each native force history into 20 ms averages and measures the resulting forecast error. [Study](https://peerj.com/articles/4640/) · [Versioned data](https://doi.org/10.6084/m9.figshare.5722711.v2) · [Data licence](https://creativecommons.org/licenses/by/4.0/)
