# Technical

## Run the model

The tested Linux CPU environment uses Python 3.13.15. Pinned NumPy and SciPy require Python 3.12 or later and compatible builds. The CLI reads a NumPy archive containing values[N,30] and regular 50 ms clock_ms[N]. Each forecast uses only nine elapsed bins. The issue time is the end of the last supplied interval.

```sh
python -m pip install -r requirements.txt
python forecast.py --file example.npz --source brml --mode paired --method blend
```

## Input columns

[Input columns](INPUTS.md) lists all thirty slots in the order the model reads them. It gives the original instrument labels and units, the treatment of missing sensors and how to prepare each time interval. The same table is available to software in [input-columns.json](input-columns.json).

Slots 0–4 hold five bends from thumb through little finger. Slots 5–9 hold the corresponding local fingertip loads for BRML, four usable relative touch channels for Reach&Grasp, or the first two platform counts for HANDdata. Slots 10–19 hold that source’s extra geometry or glove channels. Slots 20–29 hold the ten Reach&Grasp bipolar muscle measurements. Mark unavailable inputs with NaN. A missing output channel is printed as null. Use the same instrument, mapping and units as the selected source.

## Refit the model

Download the matched numerical training ZIP with the following command. The released training set and the original study splits are identified by their fingerprints. Place each new fit in its own working directory. The command trains the recurrent attention model. The supplied linear and combined forecast weights are already fitted.

```sh
python train.py --fetch --work training-run --variant autoregressive --threads 3
python forecast.py --fit-dir training-run/model/fits/autoregressive --file example.npz --source brml
```

The second command uses the new fit’s selected weights, architecture, sensor scales and number of passes. Its output is the attention forecast. The combined forecast in the shipped model has separate weights chosen on development data for that particular checkpoint. Repeating a three-thread fit selected the same two passes on this computer, with slightly different learned weights. The included weight file is the reference for the reported forecasts.

## Acquisition and split

BRML contains 1,083 grasps from 31 participants. The split assigned 16 people to fitting, five to development and ten to assessment. All soft-ellipsoid recordings were excluded from fitting, scaling and development. The ten test participants contributed 280 familiar-object and 70 soft-ellipsoid trials. Six viewer examples were selected by person, object and repetition before scoring.

The exported 120 Hz optical and force frames share indices. Trailing 50 ms intervals supply five unsigned three-marker bend angles and five local normal forces in newtons. Optional geometry adds five palm-normal angles and five distal-marker distances. Reflection reverses the palm-normal angle convention. Bottle height is the median vertical change of at least two qualified object markers from their individual starting heights.

## Model and comparisons

The selected 46,926-parameter encoder has 48 features per time step after projection, four attention heads and two shared attention blocks applied twice. It issues successive 100, 300 and 600 ms forecasts. Inputs use nine elapsed 50 ms bins to construct eight tokens with level, offset, change and availability. Decisions are spaced 250 ms apart. Object context is optional and available before the grasp. A hidden force history contributes no force samples.

Development data selected weights for combining a range-limited hold or fitting median, damped extrapolation, ridge regression and attention at each horizon and for each target type. A separate raw hold carries forward the measured value before the input range limit. Scores average digits, times, trials, objects and participants in that order. HANDdata supplies glove and two platform channels in counts (5,800 lifts, 29 people, independently timed USB streams). Reach&Grasp supplies glove angles, four usable distal touch sites in relative units, and ten bipolar muscle channels (158 records, ten people). A failed ring touch channel was excluded. Galafinger supplies reconstructed bends from one sensor per finger and local normal force (37 episodes, one operator, 100–200 ms video alignment uncertainty).

## Grounding and transfer

At 300 ms on familiar objects, force error was 0.648 N with bends, 0.442 N with force, and 0.440 N with both. The paired-minus-force-only difference was −0.0024 N (95% participant bootstrap interval −0.0093 to +0.0061). On the soft ellipsoid, holding the last load scored 0.142 N and the paired blend scored 0.164 N. The bend-only estimate scored 0.261 N versus 0.205 N for a fitting median.

For independent bottle height, adding paired hand observations to measured height history reduced error from 6.01 to 4.90 mm at 300 ms (mean difference −1.11 mm, 95% participant interval −1.78 to −0.30, nine of ten people improved, 2,507 scorable times). The 51 full/half-bottle posture matches differed by +6.64 N in summed local normal forces (nine people, 95% interval +3.03 to +10.41). Friction, object order and unobserved motion constrain interpretation. Default and optional region-search tracking could not supply eligible RGB force forecasts on the external 37 episodes.

Form → Function → Feature links anatomy, grasp and measured bend. Representation → Context → Grounding links an elapsed sensor history to its acquisition and independently measured future. NeuroTranslate yields estimates and NeuroReplay displays archived or predicted virtual movement. Model transfer is tested on reserved data. Biological NeuroTransfer would require retained human performance after trainer-specific cues are withdrawn.

The reveal scores a fixed model. A closed loop requires the observed outcome to return in time to alter a subsequent action or model update.

## Controls

Select a case, input mode, method, horizon and issue time. Reveal the independent measurements after inspecting the forecast. The anatomical view maps five optical bend proxies to one joint per digit. In Full and Lite, F opens Compare grasp loads. Archive replay preserves side. Camera or clip comparison requires explicit capture and a starting posture and measures four relative long-finger bend changes.

[Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/grasp-load/) · [Sources and licences](NOTICE.md)
