# Recurrent force forecast

On 70,878 recorded walking windows from 350 people, the model selected before testing reduced error by 44.2% with all earlier force readings available and 20.3% with the newest 80 milliseconds hidden, compared with the previous mixed-activity model. The reports give both training versions, the comparisons and where the forecasts were less accurate.

[Open the forecast](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/recurrent/)

[Simple](SIMPLE.md)

[Technical](TECHNICAL.md)

[Full results](results.json)

## Weights

Each checkpoint contains all 19,681 FP32 parameters. Both use six passes with the full history and three with the 80 ms gap. Use the weights with the original normalized force input and recurrent attention block described in the Technical edition. The browser download includes the same values and can run offline.

[GaitRec continuation](checkpoints/gaitrec.pt)

[GaitRec and Lencioni continuation](checkpoints/mixed-sources.pt)

## Independent lab comparison

The [Białystok recordings](bialystok/) compare these forecasts with two further versions on force measured in a separate lab. Both editions report the result under full and missing readings.
