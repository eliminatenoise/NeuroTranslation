# Forecasts when part of a hand is out of view

Open the hand comparison and choose a recording. Each example group contains two recorded times. The hand on the left shows the position recorded three tenths of a second later. The hand on the right shows what the selected method predicted using eight earlier readings. Choose a finger joint to see its angle and the size of the error. To keep that same moment while hiding different points, open **Change the missing points at this time**.

[Open the hand comparison](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/partial.html) · [Recording source](https://doi.org/10.5281/zenodo.19453843)

## Use a recording or your camera

In Full or Lite, press **F**, enter **compare missing fingers** and press Enter. To use your own hand, press **C**, choose a hand, enable **Predict finger bends 0.30 s ahead**, then choose **Start camera**. When part of your hand leaves the picture, the initial forecast holds the bends the camera can still measure. Choose **Try the partial-hand forecast** to compare the trained estimate. **Use the forecast on the virtual hand** applies the chosen forecast to the visible controls. If a selected joint disappears, the panel says **out of view**. Saved takes contain the bends tracked in the current image. The camera starts when you give permission.

The program can follow up to 15 bends from 21 points on a hand. A bend needs the points on either side of its joint. Four base bends also need the shape of the palm. As a result, losing one point can hide several measurements. The offline comparison starts with recorded movements and removes specified points from the model’s earlier readings. The later recording stays intact so the forecast can be checked.

Select **Show estimated bones** to see the possible position of a bone that depends on a hidden bend. Those bones appear in blue. In live play, a missing bend contributes no value to the recording. The example drawings use a reference skeleton. The angle at the base of the thumb has a numerical reading. The other fourteen angles can move the virtual joints.

## What the recorded movements showed

Twelve people supplied 107,606 fitting windows. Three different people supplied 26,989 windows to choose the settings. The selected forecast uses 75% attention-model output and 25% last observation. The weight selection used development participants only. There were 45,112 forecasts on five previously examined test participants. A later usable measurement was available at 44,694 times. Each person and each of the six input patterns received equal weight for the visible-joint score. In the recovery pattern all joints were visible at issue after missing earlier readings. Only the five patterns with a bend still hidden at issue contribute to the hidden-joint score.

The attention model has 42,880 adjustable numbers. It reads the eight earlier observations twice through the same two processing layers. A flag tells it whether each bend was visible at each time. The one-joint linear method uses only that joint’s earlier readings. The cross-joint linear method can also use the other fingers. The fitting program checked progress after every hundred updates. It reduced the step size when improvements slowed. It kept the model from update 2,200 and ended at update 3,000. The attention model stored and updated its numbers with 32-bit precision. The linear equations used 64-bit precision and their fitted values were saved at 32-bit precision. The table uses the original test patterns.

| Method | Visible bends | Hidden bends |
| --- | ---: | ---: |
| Last observation or training median | 11.38° | 18.69° |
| One-joint linear model | 13.64° | 18.60° |
| Cross-joint linear model | 13.50° | 17.95° |
| Attention model with visibility inputs | 10.71° | 18.46° |
| Selected mixture | 10.58° | 18.36° |

The mixture had the lowest overall visible-joint error on these five previously examined participants. It improved on holding by 0.80° on average. The improvement across resamples of the five people ranged from 0.41° to 1.09° in the middle 95% of results. A separate camera-system check did not establish that this improvement carries over. The game therefore opens with the last visible bend as its partial-hand forecast. The trained estimate remains available for comparison.

The six patterns remove one fingertip, two fingertips paired in a cycle from thumb to little finger, including little finger with thumb, the last two points on a digit, all four points on a digit, one fingertip in the last three frames or one fingertip in the first five frames. The camera input determines eligibility. Matching later angle measurements determine which issued forecasts can be scored. For the hidden-joint control, the last-observation method uses a joint’s latest available value in the eight-frame history or the participant-balanced training median if the joint never appeared. The training reference first takes the median usable value for each of the twelve people and then the median of those twelve values.

## Run the example on your computer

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

[Technical edition](TECHNICAL.md) · [Sources and reuse](NOTICE.md)
