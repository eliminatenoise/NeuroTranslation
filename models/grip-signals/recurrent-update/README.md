# Experimental recurrent grip update

[Read the subsequent seven-person evaluation](../held-muscle/SIMPLE.md). On 1,302 trials the updated model averaged 0.3288 absolute error and compact averaged 0.3335. The development comparison below covers the earlier selection group.


This NeuroTranslate 0.1 checkpoint forecasts later electrical activity in a recorded muscle. On 36 additional trials from three development participants it reached mean error 0.2761, compared with 0.2815 for compact. The starting output used 156 fitting trials. The selected internal update used 32 trial presentations in 16 matched steps. The two methods use the same recordings. [Download the weights, code and examples](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip)

Extract the ZIP and open a terminal in the folder containing `run_update.py`. Run `python -m pip install -r requirements.txt`, then `python run_update.py --method compact`. To run the recurrent update, also obtain the joint Research package and original publisher weights. The simple guide gives the exact commands and explains what each result means.

[Simple guide](SIMPLE.md) · [Technical guide](TECHNICAL.md) · [Per-person results](UPDATE-RESULTS.json) · [Original grip viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grips/)
