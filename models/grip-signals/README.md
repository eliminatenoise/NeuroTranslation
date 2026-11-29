# Recorded hand grips

[Seven-person muscle forecast comparison](held-muscle/SIMPLE.md). The fixed checkpoint was evaluated on 1,302 trials, with mean error 0.3288 for the recurrent update, 0.3335 for compact and 0.3096 for the last reading.


[Run the experimental recurrent muscle update](recurrent-update/README.md). Three development participants supplied the comparison.

[Open the scalp, muscle and hand viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grips/) · [Download the local viewer and model](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-muscle-atlas-2026-11-29/NeuroTranslate-Recorded-Grips.zip) · [Download the fitting data](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-signals-2026-11-29/NeuroTranslate-Grip-Training.zip)

Choose a recording and press **Play**. The two switches give the real times of contact and lift completion. You can rotate the reference hand, follow an electrode or run the compact model with a different combination of earlier signals. To play the illustrated grip on the NeuroSurge player and mirror, press **F** in the game and enter `replay thumb and ring finger with biceps`.

## Run the model

The local viewer opens with the launcher for Linux, macOS or Windows in the extracted download. The launcher uses Node.js. For Python forecasts, use Python 3.11 or newer. From the extracted viewer folder, run `cd model`. If you opened this directory directly from GitHub, start here. Run `python -m pip install -r requirements.txt`, then `python forecast.py`. The command reads eight observations and prints event, grip and muscle forecasts for one held example. `expected.json` gives reference values.

To repeat training, extract the fitting download. From this model directory run `python train.py --packets /path/to/NeuroTranslate-Grip-Training --out my-fit.safetensors`. Replace the example path with the extracted folder containing `INDEX.json`. The output filename must be new. Training saves the weights and a small record beside them. Run `python forecast.py --weights my-fit.safetensors` to use your fit. The included checkpoints cover joint and single-study training, including a linear comparison.

The optional full-model readout needs the separate joint Research release and the original publisher weights. Its download includes the exact commands and two worked inputs. [Recurrent readout](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-signals-2026-11-29/NeuroTranslate-Grip-Research.zip) · [Simple guide](SIMPLE.md) · [Technical specification](TECHNICAL.md) · [Rights](NOTICE.md)
