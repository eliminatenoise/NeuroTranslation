# Hand movement in daily tasks · Technical

[Simple](SIMPLE.md) · [Model files](README.md) · [Sources](NOTICE.md)

## Run a forecast

From the extracted folder, install the packages with `python -m pip install -r requirements.txt`. Run `python predict.py` for the included synthetic input. Pass a JSON filename to supply input, and select `--mode pose-emg` to use both sensors. The model also exposes `HandForecast(mode).predict(angles_deg, emg_rms_microvolts)` for one history or a batch. This release was verified on Linux with Python 3.13 and CPU PyTorch. The folder provides `run-linux.sh`, `run-macos.command` and `run-windows.cmd` as terminal launchers.

`angles_deg` is eight rows of five calibrated right-hand glove readings, matching MyoKi channels 2, 5, 7, 10 and 13. Use the latest reading at or before each 50 ms boundary. The rows run from 350 ms before issuance through the issue time. `emg_rms_microvolts` has eight aligned rows of twelve forearm surface electromyography readings. Each value is the root mean square voltage in microvolts over the 50 ms interval ending at that row's boundary. The program applies `log1p` to those voltages. Batch inputs put the number of examples before the row and channel dimensions. The output gives the five predicted angles in degrees at issue time plus 300 ms.

## Checkpoint and evaluation

Each mode averages three full-precision 14,565-parameter networks. Each network uses an encoder, a shared attention block and a readout of the change from the latest angles. Feature scales come from fitting measurements. The search compared one, two or four passes through the block and chose each checkpoint and its pass count on six separate people. Each seed ran 1,200 updates. The fitted parameters, scales and selected passes are in `weights.safetensors` and `checkpoint.json`.

Both augmented training sets retained 5,122 identical windows from four tasks. One added further repetitions of those tasks, and one added twelve activities. Each used 4,376 additional windows, matched within person and repetition cycle across 20 people. Eight recent bins supplied every forecast. Future targets used the first eligible recorded sample at or after 300 ms, within 8 ms. The evaluation weighted people, tasks within each person, and repetitions within each task equally.

| Forecast | Familiar task error | Unfamiliar task error |
| --- | ---: | ---: |
| Repeat the latest angles | 6.804° | 7.798° |
| Original four-task fit, glove | 6.607° | 8.404° |
| More same-task repetitions, glove | 6.443° | 7.846° |
| More activities, glove | 6.597° | 7.187° |
| Original four-task fit, glove and EMG | 6.617° | 8.439° |
| More same-task repetitions, glove and EMG | 6.543° | 8.508° |
| More activities, glove and EMG | 6.775° | 7.730° |

The nine reserved people contributed 759 familiar and 7,902 unfamiliar scored windows across 126 fresh trials. The five unfamiliar task IDs include activity variants from families tested before. On those tasks wider training reduced error by 0.659° with glove only and 0.778° with both sensors at matched volume. Their participant-resampled 95% intervals were 0.387° to 1.015° and 0.473° to 1.105°. Against repeating the latest angles, the wider glove estimate improved by 0.611° [0.177°, 1.045°]. The wider EMG estimate improved by 0.068° [−0.670°, 0.824°]. Its mean error was 0.133° higher than repeating the angles when the three unfamiliar activity families were weighted equally. Glove only is the default. [Aggregate measurements](results.json)

The evaluation covers later measurements on one glove and electrode setup. Transfer across hardware, electrode placement and activity families requires separate measurements. Releases include the two trained versions and aggregate scores. [MyoKi recordings and methods](NOTICE.md)
