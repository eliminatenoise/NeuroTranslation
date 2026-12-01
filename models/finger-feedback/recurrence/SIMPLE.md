# Compare the full model’s finger forecasts

[Open the two hand drawings](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/fingers/recurrence.html). The browser shows saved forecasts from the actual full model. Choose a recording, input, number of passes, time and joint. Compare the later hand with the forecast drawing or read the angle below. These are individual samples taken at different times, so the slider moves between separate examples. The smaller forearm error means that the estimate was closer to the later electrical reading on the model's relative scale. It measures electrical activity at the skin. Measuring muscle force requires separate mechanical data.

## Repeating a calculation

The publisher’s checkpoint has about 26.4 billion parameters. This finger model sends sensor measurements through its decoder. A pass repeats the same twelve middle layers of its twenty-four-layer decoder on a short sensor history. The model then needs a final calculation to turn its internal numbers into the predicted finger bends and forearm reading. This download supplies that calculation for one, three, five, eight and twelve passes. The main finger model still offers its existing five-pass forecast. The separate comparison opens at eight passes, the setting chosen on the development recordings.

You can repeat the final fitting step with Python and NumPy on an ordinary computer. The download contains the internal numbers the large model already produced. Twelve people supplied 96 short histories for fitting. Three other people supplied 18 to choose the settings. Each history was tried with finger angles, with electrodes and with all recorded sensors. The fitting program tries three strengths for limiting changes to the output weights. It gives equal importance to each person, each input setting and both outcomes after putting the two errors on comparable scales. A lower score is better. Eight passes scored 0.609. Five scored 0.619 and twelve scored 0.621.

## What happened on the test recordings

In the 60 examples below, all three input settings were available. The same five previously examined test participants contributed twelve times each. Finger error is the mean absolute difference across fifteen joint angles in degrees. Forearm error measures a difference in log-transformed, relative electrical amplitude. The table averages within each person and then across people. Each head forecasts 300 ms ahead. The five-pass head is the previously released fit and the eight-pass head was refitted, so their difference also depends on the fitted output coefficients.

| Input | Five passes, angle error | Eight passes, angle error | Five passes, forearm error | Eight passes, forearm error |
| --- | ---: | ---: | ---: | ---: |
| Finger angles from video | 14.64° | 13.84° | 0.300 | 0.297 |
| Forearm electrodes | 25.94° | 24.90° | 0.200 | 0.221 |
| All recorded sensors | 14.32° | 14.42° | 0.202 | 0.198 |

With video alone, running the refitted eight-pass method reduced the average angle error from 14.64° to 13.84°. With only the electrodes the average finger error also fell, while the forearm error rose. With all sensors the finger error rose slightly and the forearm error fell. These separately fitted configurations gave different errors for finger angles and forearm activity. [Original recordings](https://doi.org/10.5281/zenodo.19453843)

## How the smaller model and a simple guess did

Using camera angles alone, the smaller model missed by 12.53° on average. Predicting that each finger would stay where it was missed by 12.88°. Both were closer to the later hand than the eight-pass model at 13.84° or the five-pass model at 14.64°. The table gives the same two references for every sensor setting. When a signal was unavailable, the simple rule used a typical training value. Each person contributed the middle of their readings, and the rule used the middle of those twelve values.

| Input | Compact angle error | Simple angle error | Compact forearm error | Simple forearm error |
| --- | ---: | ---: | ---: | ---: |
| Finger angles from video | 12.53° | 12.88° | 0.262 | 0.276 |
| Forearm electrodes | 21.39° | 20.52° | 0.181 | 0.157 |
| All recorded sensors | 12.45° | 12.88° | 0.173 | 0.157 |

The eight-pass camera forecast improved on the five-pass forecast for four of the five people. Its average improvement was 0.81°. When these same five people were resampled, the middle 95% of improvements ranged from 0.07° to 1.58°. With all sensors, that range included both an improvement and a worsening. Five previously examined participants give a limited picture of performance in new people.

The camera and forearm numbers come from different instruments. The deposited files contain 500 time points per second. The authors filled the gaps between camera readings and report that the camera and electrodes can be about three tenths of a second out of step. That is the full length of the forecast. The comparison cannot tell us which signal came first in the body.

The forearm column measures electrical activity at the skin. Each electrode is compared with its own first eight seconds. The calculation summarizes signal size over 50 milliseconds, takes the middle value across the usable contacts, then uses a logarithm so that large values count less. An error of zero means the forecast matched that relative reading.

## Repeat the fit or forecast a new hand position

The first command below uses the saved internal numbers and only needs NumPy. It writes a new checkpoint containing the output weights and their settings. Forecasting a new history or computing states at a new depth also needs the large model. Download the [prepared recordings](https://github.com/eliminatenoise/NeuroTranslation/releases/download/finger-feedback-2026-11-29/NeuroTranslate-Finger-Data.zip), the [joint research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [recurrent grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip) and the [publisher's native model checkpoint](https://huggingface.co/thinkingmachines/TML-d24-varloop-research). Extract the first three. Follow the joint package's instructions for the supported full-model Python environment. The tested route uses Linux x86-64 and Python 3.13 with the pinned PyTorch, Transformers and safetensors versions. Its loader checks for 64 GiB of available memory. On the verification workstation the full batch process reached 49.9 GiB.

Run the commands from the `finger-feedback` folder containing `research.json`. The examples assume the other downloads are in sibling folders. Adjust their paths if needed.

```sh
python recurrence/refit.py --output my-heads
python recurrence/forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --mode camera
python recurrence/forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --checkpoint my-heads --passes 8 --mode each
```

To train a readout for another positive pass count, first compute states for that count with the full model. The next commands use two and six passes as an example.

```sh
python recurrence/encode.py --data ../NeuroTranslate-Finger-Data --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --passes 2 6 --output new-states.npz
python recurrence/refit.py --features new-states.npz --output new-heads
```

Use `--checkpoint new-heads` in the forecast command to run its selected depth. For several histories, pass a JSON or NumPy array of histories as the positional input and add `--batch`. Each history contains eight rows spaced 50 ms apart. Fifteen bend values per row support camera input. The 46-column prepared format also carries electrode and wrist signals and their availability flags.

## How the weights are stored

The original model already uses several sizes of number. Its first twenty groups of expert weights were trained and saved using four-bit values, and its last four use eight-bit values. On this computer the loader expands these numbers to a 16-bit form called BF16 for the large calculation. The new output weights use 32-bit values and their fitting step uses 64-bit arithmetic. Expanding a stored number gives the computer more room for the calculation. Its starting value still comes from the publisher's checkpoint. [Publisher model card](https://huggingface.co/thinkingmachines/TML-d24-varloop-research)

[Technical guide](TECHNICAL.md) · [Source and reuse](NOTICE.md)

[Checkpoint file and numeric formats](precision.json)
