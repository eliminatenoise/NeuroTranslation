# Floor Force Forecasts

## Open the replay

1. Extract the whole ZIP.
2. Open the launcher for Windows, macOS or Linux. You can also open `index.html` in your browser.
3. Choose a walking task and decide whether the last 80 milliseconds of force readings are available. Reveal the measured impulse to compare the saved forecasts with the recording.

Open [Simple](simple.html) for the steps and results, or [Technical](technical.html) for the methods. The replay works offline.

## Run the model on your own inputs

The predictor runs on a CPU with Python, NumPy and PyTorch installed. From this folder, run the example.

```sh
python model/predict.py model/example.json
```

Put eight force means in `force_N`, from oldest to newest. Each mean covers 20 milliseconds and uses newtons. For the delayed-force case, put `null` in the final four slots and supply eight rows of muscle readings in `emg_rms_mV`. The example includes both cases. You can also pass one case on its own.

Each row of muscle readings goes with the corresponding 20-millisecond force slot, from oldest to newest. Use root mean square voltages in millivolts and put the channels in this order.

1. Tibialis anterior
2. Soleus
3. Medial gastrocnemius
4. Peroneus longus
5. Rectus femoris
6. Vastus medialis
7. Biceps femoris
8. Gluteus maximus

The model estimates the upward impulse over the next 100 milliseconds. Impulse is force added over time, in newton-seconds. The two weight files contain the full FP32 parameters for the walking and mixed-activity fits. The package was checked on Python 3.12 with NumPy and CPU PyTorch. The experiment used recordings from one laboratory and removed already recorded force readings to simulate a delay. New sensors and real delays need their own tests.

## Sources

The replay uses data from Lencioni and colleagues. The individual data files used here carry CC0. The replay shows selected summaries and predictions. See [source.json](source.json) for the original file and trial behind each example. [Data](https://doi.org/10.6084/m9.figshare.c.4494755.v1) · [Study](https://doi.org/10.1038/s41597-019-0323-z)
