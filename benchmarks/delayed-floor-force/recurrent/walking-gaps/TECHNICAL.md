# Walking force forecasts with missing readings

Across the five new delays, the fixed NeuroTranslate blend lowered mean error relative to the earlier model. Its error was close to that of holding the last available 20 ms force average. The candidate missed the replacement criteria.

## Measurement and comparison

Yang and colleagues recorded overground walking with two force plates at 450 Hz and motion capture at 90 Hz. The test used 677 windows across 168 trials from 43 people aged 13–18. Windows from any one trial and plate were disjoint. The timing rule retained intervals with continuous plate loading. A stricter selection required one identified foot throughout the window and yielded three windows from three people. The walking data were outside the fitting and selection sets. [Dataset and licence](https://zenodo.org/records/21840566) · [Data descriptor](https://doi.org/10.1038/s41597-026-08140-z)

Each forecast used up to eight consecutive 20 ms means from the preceding 160 ms. An artificial gap withheld the latest 0, 20, 40, 60, 80, 100, or 120 ms. The target was vertical impulse during the following 100 ms, calculated as the sum of 45 native force values divided by 450. Checks on four standing and landing recordings identified positive `FZ` in the paired exports as the vertical force in newtons. The written axis description names Y as vertical. The stored floor plane and force exports support Z.

The earlier comparator used the same model design and trained at 0 and 80 ms. The candidate used that model with complete history and the model trained on seven history lengths when readings were missing. At 20, 40, 60, 100, and 120 ms it gave 12.5% of the forecast weight to holding the last available 20 ms force average. The trend comparator fit a straight line to the latest two or three available averages and clipped projected forces below zero. The test fixed all weights and comparisons before opening the walking force outcomes. The contact screen used the full recorded interval. The forecast itself received only prior force means.

## Results

Mean absolute impulse error, in newton-seconds (N·s). Each person has equal weight. The last row averages the five new training delays.

| Missing history | Blend | Earlier model | Hold | Recent trend | Route without added hold |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 ms | 5.64 | 5.64 | 7.88 | 7.45 | 5.64 |
| 20 ms | 10.59 | 23.30 | 9.46 | 10.97 | 10.92 |
| 40 ms | 11.71 | 19.65 | 10.58 | 17.06 | 12.07 |
| 60 ms | 13.13 | 17.08 | 11.53 | 29.50 | 13.64 |
| 80 ms | 16.42 | 16.61 | 12.99 | 45.60 | 16.42 |
| 100 ms | 16.56 | 13.16 | 16.21 | 52.21 | 18.14 |
| 120 ms | 15.74 | 16.78 | 21.60 | 50.69 | 16.60 |
| Five new delays | 13.55 | 17.99 | 13.88 | 32.09 | 14.28 |

The blend cut the five-delay mean by 24.7% versus the earlier model and 2.4% versus hold. The paired 95% participant bootstrap interval for improvement over hold was −0.78 to 1.39 N·s, using 4,000 draws. The acceptance rule required that entire interval to be above zero. At 100 ms, the blend was 25.9% worse than the earlier model, above the 3% allowance. Across the five new delays on the three isolated-foot windows, hold scored 2.48 N·s and the blend scored 4.20 N·s. That count supports a descriptive check only. The larger comparison applies to already-loaded plates. Forecasting the beginning or end of a foot contact needs separate evidence.
