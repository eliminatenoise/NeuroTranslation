# Wrist torque forecasts

Try an offline NeuroTranslate 0.1 model that uses recent wrist motion and measured torque to forecast torque 100, 300 and 600 milliseconds ahead.

[Download the offline model](https://raw.githubusercontent.com/eliminatenoise/NeuroTranslation/main/models/bham-wrist-torque/NeuroTranslate-Wrist-Torque.zip) · [Simple](SIMPLE.md) · [Technical](TECHNICAL.md)

At 300 milliseconds the model averaged **0.633 N·m** error, compared with **0.809 N·m** when repeating the latest torque. The study used a device-guided wrist task and tested seven people held out from fitting. The included example uses invented readings. [Results](results.json)
