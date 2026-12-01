# Elbow and knee movement

Estimate joint bend from one camera and compare with optical motion capture. In the game, press F and enter `replay phone high knees`. The C recorder can estimate a visible elbow or knee on this device.

[Open the interactive model](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/movement/bends/) · [Simple edition](SIMPLE.md) · [Technical edition](TECHNICAL.md) · [Credits](NOTICE.md)

Run `python -m pip install -r requirements.txt`, then `python bend.py example.json` inside this folder. The output has the bend at the last image and the forecast for a later image, both in degrees.
