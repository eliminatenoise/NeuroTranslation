# Hand forecasts across recording setups

[Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Aggregate results](results.json) · [Sources and channel order](source.json)

Run `python forecast.py example-glove.json --instrument glove-five` for a 300 ms forecast from invented glove readings. The optical example uses `python forecast.py example-vicon.json --instrument vicon-four`. Both run with standard Python. The guides compare these forecasts with a frozen MyoKi checkpoint and two further-trained models on reserved Reach&Grasp recordings.
