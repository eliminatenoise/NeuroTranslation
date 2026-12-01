# Treadmill force forecasts

The force switch uses a trained forecast when 80 ms of recent readings are missing and the last available 20 ms average is at least 20 N. It uses simple forecasts in the other cases.

[Try the Force Switch in your browser](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/switch/)

[Download the force switch and launchers](https://raw.githubusercontent.com/eliminatenoise/NeuroTranslation/main/benchmarks/delayed-floor-force/treadmill-switch/NeuroTranslate-Force-Switch.zip)

[Simple](SIMPLE.md)

[Technical](TECHNICAL.md)

[Scores in JSON](results.json)

The ZIP contains the FP32 force model, Python entry point, example inputs and the two guides. Run instructions are included.
