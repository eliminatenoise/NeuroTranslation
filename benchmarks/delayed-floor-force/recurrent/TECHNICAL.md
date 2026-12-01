# Recurrent force forecast

Technical

[Open the forecast](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/recurrent/) · [Simple](SIMPLE.md)

Forecast the same plate's vertical impulse over 100 ms, in N·s. The previous mixed-activity checkpoint provides the common initialization. The recurrent model has 19,681 FP32 parameters, one shared block with four attention heads, and a single scalar readout for impulse after the selected passes. It takes up to eight 20 ms force means, relative time and availability flags. The 80 ms gap masks the final four means before normalization. If the last available mean is below 20 N, return its nonnegative hold estimate. Otherwise apply the learned correction. Preserve the signed measured outcome.

## Fitting and selection

Use 448,388 windows from 1,299 original GaitRec TRAIN people for fit and 112,333 windows from another 326 TRAIN people for validation. Keep the original 670 TEST people outside both stages. Admit source-labelled walking speeds and footwear conditions. Compare further training on GaitRec alone with 75% GaitRec and 25% previously fitted Lencioni level, heel, toe and stair windows. Both arms begin from the same stored mixed-activity model trained on Lencioni. Match the update count, batch size and initialization. [GaitRec study](https://doi.org/10.1038/s41597-020-0481-z) · [Lencioni recordings](https://doi.org/10.6084/m9.figshare.c.4494755.v1)

Train both arms with AdamW at learning rate 0.0002, weight decay 0.01 and gradient norm limit 1. Use 96 rows per update and one, two, three, four, six or eight repeated passes sampled by a fixed seed. Optimize the impulse divided by the fixed parent scale using Smooth L1 loss with beta 0.125. Compare 1, 2, 3, 4, 6, 8, 12 and 16 passes on the same validation people. The preselected checkpoint was GaitRec-only further training at 30,720 updates, six passes for 0 ms gap and three for 80 ms. Sixteen passes gave higher validation error in both conditions. Use equality of participant weights, measured support and target units throughout.

## Independent assessment

At 250 Hz, start issues at sample 40 in a retained stance. Advance by 25 samples and require 25 complete future samples. Extract eight means, each over five samples. The same 70,878 windows from 350 Gutenberg people with self-reported unaffected gait enter each gap. Left and right archives have separate stance time bases. Integrate the 25 same-plate values for each target. All forecasts and settings were sealed before decoding outcomes. A perturbation of the hidden values preserved the delayed forecasts byte for byte. [Gutenberg study](https://doi.org/10.1038/s41597-021-01014-6) · [Versioned recordings](https://doi.org/10.6084/m9.figshare.c.5311538.v1)

| Readings available | Strongest earlier forecast | GaitRec continuation | GaitRec and Lencioni continuation |
| --- | ---: | ---: | ---: |
| All eight averages | 7.705 | 4.301 | 4.215 |
| Newest 80 ms hidden | 15.406 | 12.278 | 11.906 |

Values are mean absolute N·s error, with equal weight per person. The frozen mixed-activity forecast was the strongest previous reference. The preselected model reduced error by 44.2% and 20.3%, yielding 3.404 and 3.127 N·s gains. The 95% percentile intervals from 4,000 paired participant resamples were 3.183 to 3.626 and 2.750 to 3.514 N·s. Error fell for 329 and 295 people. The mixed-source arm scored better on this independent cohort and had slightly higher error on the GaitRec validation people. Both versions are available, with the pre-test choice first in the demo. [Full scores](results.json)

The 80 ms comparison worsened from 14.228 to 17.267 N·s for the 39,138 windows in which the fourth earlier mean equalled or exceeded the first. It improved from 15.924 to 6.838 N·s across the 31,740 falling-force windows. The test conditions on a complete past and future interval within retained stance. Both delays are derived from the same recorded force.

## Run the preview

Use **Training for this version** to select one saved recurrent checkpoint. For a treadmill example, **Reveal measured impulse** shows the recorded value and absolute errors. For an independent history, select **Your readings**, enter the 20 ms means in chronological order and choose **Run forecast**. Use the same newton units. The previous model and simple comparisons remain visible. These example histories come from the earlier treadmill study. Extract the complete ZIP and open **index.html** or the supplied launcher for offline use. [Offline download](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/recurrent/NeuroTranslate-Recurrent-Force.zip)
