# Area 2 next-spike forecast

**Technical** · [Simple](README.md)

Study what changes when the 49 recording channels are reordered. Open the compact transformer, compare it with the earlier linear forecast and read the timed calibration results. [Technical guide](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/channel-order/technical.html) · [Offline package](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/Area2-channel-order.zip)

`predict.py` assigns probability to each of Han’s 49 observed area 2 units firing first in the next 50 ms, plus silence. It uses `model.json` and `example.json` beside the script by default. Python 3.11 or later runs inference with the standard library. [Browser viewer](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/) · [Offline kit](https://eliminatenoise.github.io/NeuroTranslation/area2-next-spike/Area2-next-spike.zip)

```sh
python predict.py
python predict.py --input example.json --neural-only
```

The standalone browser page runs both fitted heads locally. Select a unit, vary hand travel or handle force, and use **200 ms older** to delay the body inputs. **Add a recent spike from this unit** changes the shared neural history. **Reset example** restores the initial inputs. **Export input JSON** saves the displayed synthetic input for `python predict.py --input "your-file.json"`. The offline ZIP includes the same page, both heads and platform launchers. Run the JavaScript predictor from the extracted folder with Node.js. The optional third argument to `predict` selects the head, `true` for hand and force or `false` for neural history alone.

```sh
node -e "const {predict}=require('./predict.js'); console.log(predict(require('./model.json'),require('./example.json'),true))"
```

Each input supplies the source `unit_ids` and one sorted `spikes_ms` list per unit. Times are integer milliseconds in [−400, 0). The API accepts any ordering of the labelled units and matches each list to its identifier. `tick` counts 50 ms steps since the first forecast, 400 ms after the trial start rounded up to a whole millisecond. `hand_mm` and `force_n` contain eight rows of x/y position in mm and x/y/z handle force in N. Samples are taken from −351 to −1 ms in 50 ms steps. The viewer’s 200 ms delay shifts both body streams while keeping the spike history current.

The neural reference combines elapsed-time class frequencies, 400 ms spike counts and time since each unit’s last spike. Both linear heads add corrections to the unit log probabilities and preserve the reference probability of silence. The neural correction uses square-root counts for the latest 50 ms and preceding 350 ms. The body correction adds the latest hand and force values and their changes over 50 and 200 ms.

Of 364 labelled trials in time order, 218 supplied fits, 72 selected settings and 74 supplied development scores. Fitting reference probabilities excluded each fitting trial’s own fold. Both heads selected a ridge penalty of 0.03. Across 3,564 development issues, adding measured body state reduced mean trial log loss from 3.07219 to 3.06142, with a gain in 58 of the 74 trials. The descriptive 95% whole-trial interval for the paired reduction was 0.00647–0.01506. The loss uses combined probability for tied first units. There were 554 ties and zero silent outcomes. Among 3,010 unique first events, the top choice was correct 416 times (13.82%) with neural history and 421 times (13.99%) with hand position and handle force added. The comparison uses the archive clock and one recorded population. [Source methods](https://doi.org/10.7554/eLife.48198)

Download `sub-Han/sub-Han_desc-train_behavior+ecephys.nwb` from DANDI version `0.220113.0359`, asset `ded26b6c-418d-43f5-8a37-dfd072c2dbd4`. Substitute its local path for `recording.nwb` below. `extract` defaults to the first fitting trial and accepts `--trial-id` and `--tick`. `fit` rebuilds the two heads and their common reference. Both commands verify the source SHA-256 and require a new output path. The reconstruction used Python 3.13, NumPy 2.5.5, SciPy 1.18.1 and h5py 3.16.0. [Versioned recording](https://dandiarchive.org/dandiset/000127/0.220113.0359) · [Recording download](https://api.dandiarchive.org/api/assets/ded26b6c-418d-43f5-8a37-dfd072c2dbd4/download/)

```sh
python -m pip install numpy scipy h5py
python reproduce.py extract recording.nwb earlier.json
python predict.py --input earlier.json
python reproduce.py fit recording.nwb rebuilt-model.json
```

Project code and coefficients are CC0. The CC BY 4.0 recording is credited to Felix Pei, Raeed Chowdhury, Lee E. Miller and contributing authors. [Project licence](https://github.com/eliminatenoise/NeuroTranslation/blob/main/LICENSE) · [Dataset](https://doi.org/10.48324/dandi.000127/0.220113.0359)
