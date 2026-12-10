# Area 2 next-spike forecast

**Simple** · [Technical](TECHNICAL.md)

Study what changes when the 49 recording channels are reordered. Open the compact transformer, compare it with the earlier linear forecast and read the timed calibration results. [Simple guide](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/channel-order/) · [Offline package](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/Area2-channel-order.zip)

Move **Horizontal hand travel** in the browser and watch the chance that the selected unit fires first. Both forecasts start with the same recent brain activity. Only one also sees where the hand moved and how hard it pressed on a handle. The controls make an invented example you can change. The study results farther down the page come from a recording. [Open the viewer](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/) · [Download the offline kit](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/Area2-next-spike.zip)

### Use the controls

Choose a unit from **Recorded unit to follow**. A unit is a source of electrical pulses identified in the recording. Each pulse is called a spike. The two percentages give the model’s estimates that this unit will produce the first spike in the next 50 milliseconds, one twentieth of a second. The ranking shows which other units have higher chances.

Change the force as well as the movement. A hand can press on a handle even while its position barely changes. Each model looks back 400 milliseconds. It uses the number of recent spikes, how long it has been since each unit fired, and the time that has passed in the trial. The second model also uses the latest hand and force readings and how they have changed. To see the effect of timing, choose **200 ms older**. Only the body readings move back in time. **Add a recent spike from this unit** changes the neural history for both forecasts. **Reset example** restores the starting values.

### What the recording showed

A macaque held a handle and reached toward targets. During some trials the apparatus briefly pushed the arm. Researchers recorded the position of the hand, the force on the handle and spikes in area 2, a brain region that receives information about the arm. A previous benchmark used earlier signals to predict where the hand would move. This study uses earlier signals to predict which of 49 recorded units will fire first. [Source recording](https://doi.org/10.48324/dandi.000127/0.220113.0359) · [Original study](https://doi.org/10.7554/eLife.48198) · [Hand-movement forecast](https://github.com/eliminatenoise/NeuroTranslation/tree/main/benchmarks/area2-hand-force)

The first 218 trials supplied examples for fitting the models. The next 72 helped choose how strongly to fit them. The last 74 supplied 3,564 times at which to compare a prediction with what happened next. A model earns a better score by giving the observed unit a higher chance. Adding the hand and handle readings improved this score in **58 of the 74 trials**. The average error, called log loss, went from **3.07219 to 3.06142**. Smaller is better.

All 3,564 time windows contained at least one spike. In 554 of them, several units shared the first recorded millisecond. The score adds up the chances given to those tied units. At the 3,010 times when just one unit fired first, the top guess was right **416 times using neural history** and **421 times with hand and force readings added**. That is five additional correct first choices.

Each trial counted equally. To see how sensitive the average improvement was to the mix of trials, we sampled whole trials repeatedly from the 74. The middle 95% of those estimates put the reduction in log loss between 0.00647 and 0.01506. The range describes variation in this one recording. A different animal or a device delivering readings live needs its own test.

### Use the same model on your computer

Extract the offline kit. Open the launcher for your operating system or open `index.html` directly in a browser. The page can calculate forecasts without an internet connection. To run the same example using Python 3.11 or later, open a terminal in the extracted folder and run `python predict.py`. On a system that names Python `python3`, use that command instead. The output lists each unit and its probability in the same order, followed by the chance of silence.

Use **Export input JSON** to save the values you chose in the browser. Supply the exported file’s path to `python predict.py --input "your-file.json"`. Add `--neural-only` to run the comparison that uses the spike history and trial clock. The browser runs the JavaScript edition automatically. The Technical guide also gives a command for running JavaScript outside the browser.

To try an example from the experiment, download Han’s recording and install the three scientific Python packages with `python -m pip install numpy scipy h5py`. In the commands below, replace `recording.nwb` with the path to the file you downloaded. The first command takes the signals that were available before one forecast. The second uses those signals to make the forecast. The last command repeats the original fitting procedure and saves the model it produces. Use a new filename for each output. [Download the source recording](https://api.dandiarchive.org/api/assets/ded26b6c-418d-43f5-8a37-dfd072c2dbd4/download/) · [Technical methods and commands](TECHNICAL.md)

```sh
python reproduce.py extract recording.nwb earlier.json
python predict.py --input earlier.json
python reproduce.py fit recording.nwb rebuilt-model.json
```

The project dedicates its code and fitted coefficients to the public domain under CC0. The source recording is available under CC BY 4.0. Credit Felix Pei, Raeed Chowdhury, Lee E. Miller and the Neural Latents Benchmark contributors when using the recording. [Project licence](https://github.com/eliminatenoise/NeuroTranslation/blob/main/LICENSE) · [Source and credit](https://dandiarchive.org/dandiset/000127/0.220113.0359)
