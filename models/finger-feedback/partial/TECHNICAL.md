# Partial-hand camera model

[Open the hand comparison](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/partial.html) · [Recording source](https://doi.org/10.5281/zenodo.19453843) · [Simple edition](SIMPLE.md)

The mask distinguishes absent joints at each of eight 50 ms samples. Unobserved values are carried forward from the previous visible frame in the same history or initialized with the participant-balanced training median. The 42,880-parameter compact model adapts the parent 48-wide temporal attention model, repeating its two blocks twice. A learned projection of the fifteen missing-joint flags enters each time step. An angle change enters the model only when the joint was visible in both contributing frames. The forecast horizon is 300 ms. The registered comparison includes last observation, per-joint ridge regression, cross-joint ridge regression and the adapted attention model.

## Fitting and evaluation

Twelve people supplied 107,606 fitting windows. Three different people supplied 26,989 windows to choose the settings. The selected forecast uses 75% attention-model output and 25% last observation. The weight selection used development participants only. There were 45,112 forecasts on five previously examined test participants. A later usable measurement was available at 44,694 times. Each person and each of the six input patterns received equal weight for the visible-joint score. In the recovery pattern all joints were visible at issue after missing earlier readings. Only the five patterns with a bend still hidden at issue contribute to the hidden-joint score.

The six patterns remove one fingertip, two fingertips paired in a cycle from thumb to little finger, including little finger with thumb, the last two points on a digit, all four points on a digit, one fingertip in the last three frames or one fingertip in the first five frames. The camera input determines eligibility. Matching later angle measurements determine which issued forecasts can be scored. For the hidden-joint control, the last-observation method uses a joint’s latest available value in the eight-frame history or the participant-balanced training median if the joint never appeared. The training reference first takes the median usable value for each of the twelve people and then the median of those twelve values.

The model fit used FP32 weights and updates. Linear normal equations were accumulated and solved in float64 and stored as FP32. At 2,200 updates the monitored development error reached its selected minimum under the 0.01° improvement rule. Fitting stopped after 3,000 updates over three learning rates. The model predicts angles in degrees. It uses camera measurements and estimates no muscle force or neural signal.

| Method | Visible bends | Hidden bends |
| --- | ---: | ---: |
| Last observation or training median | 11.38° | 18.69° |
| One-joint linear model | 13.64° | 18.60° |
| Cross-joint linear model | 13.50° | 17.95° |
| Attention model with visibility inputs | 10.71° | 18.46° |
| Selected mixture | 10.58° | 18.36° |

The mixture had the lowest overall visible-joint error on these five previously examined participants. It improved on holding by 0.80° on average. The improvement across resamples of the five people ranged from 0.41° to 1.09° in the middle 95% of results. A separate camera-system check did not establish that this improvement carries over. The game therefore opens with the last visible bend as its partial-hand forecast. The trained estimate remains available for comparison. The paired visible-joint difference, mixture minus holding, was −0.796° (95% participant-bootstrap interval −1.088° to −0.411°). These are simulated landmark omissions on otherwise eligible camera observations.

## Inference and reconstruction

The example and full refit were verified on Linux x86-64 with Python 3.13.15, NumPy 2.5.3, PyTorch 2.14.1+cpu and safetensors 0.8.0. The parent `requirements.txt` lists package names without version pins. To reproduce the tested CPU environment, use Python 3.13.15 in a virtual environment and install these versions.

```sh
python -m pip install numpy==2.5.3 safetensors==0.8.0
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.14.1+cpu
```

Run the example commands from the extracted `finger-feedback` directory, or from the `model` directory in the standalone Finger Forecasts ZIP. For refitting, download and extract the [prepared recordings](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip) and set the path in the second command. Choose a new output folder.

```sh
python partial/forecast.py partial/example.json
python partial/train.py --data ../NeuroTranslate-Finger-Data --output my-partial-checkpoint --threads 8
python partial/forecast.py partial/example.json --checkpoint my-partial-checkpoint --include-hidden
```

Each input is a list of eight rows, from earliest to latest, with fifteen joint angles in each row. Use `null` for a missing reading. Each row needs at least one visible joint. Start a new history after the whole hand disappears. The ordinary command leaves missing joints blank. The optional flag returns their estimates in a separate field.

[Machine-readable results](results.json) · [Source and reuse](NOTICE.md)
