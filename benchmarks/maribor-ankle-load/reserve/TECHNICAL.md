# Ankle-load forecasts in five reserved participants

## Technical

The frozen electrode model reduced active-trial error by **15.3% and 16.1%** against a forecast based on the task clock. It passed seven of eight primary comparisons. Its interval against the fit-only median crossed zero in the first run, so the reserve test missed its full acceptance rule.

### Recordings and forecast

HybridNeuro recorded surface electromyography (EMG) over the right shin muscle during seated effort against a fixed ankle apparatus. A load cell supplied the separate AUX channel. Each reserve participant had two trials paced at a nominal 0.7 Hz and two eyes-closed rest recordings. The five people contributed 6,894 active and 12,039 rest windows. Ten different people supplied fitting data. Four development participants informed the choice of model. Neither fitting nor selection used the reserve participants. [Maribor dataset and CC BY 4.0 licence](https://dk.um.si/IzpisGradiva.php?id=96398&lang=eng) · [Recording protocol](https://dk.um.si/Dokument.php?dn=&id=201723) · [Development comparison](../TECHNICAL.md)

The preselected model used a straight-line fit to summaries of 160 ms of visible electrode history. The seven gaps between the end of that history and issue ranged from 0 to 120 ms in 20 ms steps. Each target was the signed integral of the next 100 ms of stored AUX readings. Forecasts from both original training seeds were sealed and independently checked before the numerical outcomes were opened. No model was refitted.

### Error and uncertainty

Mean absolute error gave each person and gap equal weight. The directly aligned model scored **20.87 and 20.68** in the two runs. Errors and intervals use stored AUX units times seconds. The acceptance rule required at least 2% lower error and a strictly positive lower paired 95% participant-bootstrap bound against each reference in both runs. The 4,000 paired resamples drew participants with replacement.

| Reference | Run 1 error | Run 1 gain and interval | Run 2 error | Run 2 gain and interval |
| --- | ---: | --- | ---: | --- |
| Fit-only median | 30.79 | 32.2% [−0.17, 20.00] · missed | 30.79 | 32.8% [0.51, 19.70] |
| Shuffled at issue | 30.23 | 30.9% [8.02, 10.79] | 30.13 | 31.4% [8.14, 10.77] |
| Shuffled at fit and issue | 27.94 | 25.3% [2.58, 11.56] | 27.82 | 25.7% [2.93, 11.35] |
| Nominal clock | 24.64 | 15.3% [1.22, 5.80] | 24.64 | 16.1% [1.58, 6.20] |

Shuffles stayed within person, trial and gap. The clock used sample time and trial number, with terms at the nominal pace and twice that rate fitted on the ten fitting participants. It had no rest comparison. The fit-only median scored lower than the model for one of the five people in both runs. All four electrode models missed the prespecified rest checks. None of the tested gains from longer histories or recurrence passed. The phase check paired all 6,894 active windows within person and trial, with a maximum nominal phase difference of 39.1 ms. Reassigning saved forecasts between the paired windows raised direct-model error by 5.66 and 5.53.

The outcome applies to this repeated task and apparatus. The analysis lacks an independent record of actual cue phase, physical load calibration and live delivery delays. [Aggregate reserve scores](results.json)
