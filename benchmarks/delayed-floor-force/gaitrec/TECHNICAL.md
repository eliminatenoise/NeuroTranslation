# Force Switch blend

Technical

[Open the force forecast in your browser](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/switch/) · [Simple](SIMPLE.md)

Forecast one plate’s vertical force impulse over 100 ms, in N·s. At 0 ms delay, the original and blended switches return the recent trend from the last three means. At an 80 ms delay, both hold the last mean below 20 N. At or above 20 N, the blend adds 5% of the trend estimate to 95% of the frozen mixed-activity forecast used by Force Switch. The physical forecasts floor force estimates at zero. The measured impulse retains its signed samples. The original rule’s 20 N gate came from the earlier Dijon work.

## Fit and selection

Fit the new convex weights on the 8,259 windows from the 31 admitted Lencioni fitting people, spanning level, heel and toe walking and both stair directions. Use all 231 nonnegative weight triples over hold, trend and the mixed-activity forecast in 0.05 increments. Minimize mean absolute error averaged equally by participant. Leave one fitting person out of the weight fit at a time and compare shared weights with separate weights for the sign of the fourth minus first available mean. The original mixed-activity checkpoint already learned from these 31 people. The shared weights won the blend comparison and were frozen before assessment. Dijon and WBDS retained their previous test windows. The trained model parameters and the new blend weights stayed fixed for Dijon, WBDS and GaitRec TEST.

## Held GaitRec assessment

Use the source’s TEST people and the native 250 Hz raw-labelled vertical force, trimmed by the source at 25 N around stance. Select one session per participant from the original admission and initial assessment at self-selected speed in normal shoes. Resolve ties by earliest date, then lowest numbered session. Use each side separately. The 670 people contribute 5,309 trials and 58,462 windows per delay.

Within each recorded stance, use issue indices 40, 65, 90 and onward when the following 25 samples exist. Chunks of five samples in the preceding 40 give eight 20 ms means. Mask the four newest means for the 80 ms delay. Integrate the same plate’s 25 signed samples from issue at 250 Hz. Seal the fixed forecasts before numerical target decoding. Perturbing the hidden readings preserved all delayed forecast bytes. [GaitRec study](https://doi.org/10.1038/s41597-020-0481-z) · [Versioned dataset](https://doi.org/10.6084/m9.figshare.c.4788012.v1)

## Mean absolute error at 80 ms delay

Average within person and weight the people equally. All error values are N·s.

| Archive | People | Windows | Hold steady | Recent trend | Force Switch | Blend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GaitRec, overground | 670 | 58,462 | 16.652 | 35.000 | 14.607 | 14.154 |
| Dijon, overground | 29 | 19,846 | 1.775 | 2.151 | 1.684 | 1.673 |
| WBDS, treadmill | 41 | 6,150 | 21.643 | 28.921 | 20.889 | 20.746 |

The GaitRec gain was 0.453 N·s (3.10%), with a 95% percentile interval of 0.401 to 0.503 N·s from 4,000 paired participant resamples. Error fell for 533 people. At 0 ms, both switch methods equal trend, with errors of 9.969 N·s on GaitRec, 0.795 on Dijon and 10.541 on WBDS. The frozen mixed-activity model alone scored 7.417, 8.152 and 11.732 N·s respectively. The two switches retained the same 0 ms branch across archives.

The GaitRec blend gain was 0.692 N·s on the 39,926 rising-or-level windows and −0.107 N·s on the 18,536 falling windows. Mean error fell in the ankle, calcaneus, hip and knee groups. The 62 healthy controls had a gain of −0.145 N·s with a 95% interval of −0.361 to 0.058. All windows were in the loaded branch. The analysis is conditional on measurement support through the target within an archived stance. Inter-foot timing is unavailable. The gap is simulated from recorded force. [All scores and intervals](results.json) · [Dijon comparison](../dijon/) · [WBDS comparison](../treadmill-switch/)
