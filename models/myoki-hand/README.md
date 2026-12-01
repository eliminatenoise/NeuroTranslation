# Hand movement in daily tasks

[Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Download the model and guides (ZIP)](https://raw.githubusercontent.com/eliminatenoise/NeuroTranslation/main/models/myoki-hand.zip) · [Across recording setups](transfer/README.md)

This NeuroTranslate 0.1 checkpoint uses recent glove readings to estimate five finger angles 300 milliseconds later. The glove-only model had the lowest average error on five task variants reserved for evaluation, at 7.19° versus 7.80° from repeating the last measured angles. A second checkpoint also accepts electrical readings from surface electrodes on the forearm.

Extract the download, install the packages with `python -m pip install -r requirements.txt`, and run `python predict.py` to try the invented example. Use `python predict.py --mode pose-emg` to try the second checkpoint. [Input format and evaluation](TECHNICAL.md) · [Sources](NOTICE.md)
