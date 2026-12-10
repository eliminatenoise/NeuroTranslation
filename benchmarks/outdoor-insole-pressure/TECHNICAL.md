# Outdoor insole pressure · Technical edition

The earlier models forecast pressure at each insole sensor. The regional transformer forecasts average heel and metatarsal pressure. Each forecasts pressure 100 milliseconds after the latest reading. Each model takes 13 consecutive readings at 60 Hz, spanning 200 milliseconds. The eight sensors per foot are in the order big toe, other toes, first, third and fifth metatarsal, arch, left heel pad, right heel pad. Each input and output value is in millibar (mbar). [Source data](https://doi.org/10.6084/m9.figshare.19834324.v1)

## Recorded regional pressure

Four one-second excerpts come from participant id01, Course A, in the first minute of the NEWBEE engineering recording. Within each foot, the chosen center frames maximize the difference between the mean heel pressure and the mean metatarsal pressure in each direction. These selected examples illustrate timing and sensor placement. They do not estimate model performance. The whole participant was excluded from the population fitting, development and final-test groups.

Each excerpt contains 61 selectable target frames and 18 earlier frames for the first forecast. The viewer preserves the release’s integer millisecond timestamps. The issue precedes its target by six frames (100 ms). Each model sees the selected shoe’s 13 readings through that issue, in chronological order. The authors sampled the pressure cells at 200 Hz, interpolated them to 60 Hz and aligned the streams after recording. Device arrival times are unavailable. [Methods and sensor sites](https://doi.org/10.1038/s41597-022-01580-3)

The heel averages Heel_L and Heel_R on the selected shoe. The metatarsal region averages Met1, Met3 and Met5. Measured and carried-forward values use the same cell averages. The recurrent forecast averages the released model’s individual cell predictions and retains their signed values. Each region reports local pressure in mbar. Regional force would require a representative area under load.

The pressure transformer predicts a change from the last regional means. It keeps the complete history of each sensor together and sorts the two heel histories and the three metatarsal histories within their regions. Swapping sensor names within either group leaves the regional forecast unchanged. The experiment kept the physical sensor locations fixed. Transfer to a repositioned sensor remains untested. Two attention blocks read 13 time points, using 10,370 fitted parameters. Eight people supplied 66,909 eligible issue times. Across 1,536 optimizer updates, the model drew 147,456 one-shoe examples with replacement. These covered 87,748 distinct shoe histories at 58,415 distinct issue times. It sets negative regional forecasts to zero. The recurrent model in this viewer retains its original signed forecast.

On nine recordings from three previously assessed development participants, the transformer averaged 42.53 mbar of regional error. The same-foot recurrent model averaged 51.41 mbar when both methods used the same zero floor. Each person, course, foot and region counted equally across 26,138 issue times. The eight-person final test below scored each individual sensor and covered the earlier models.

The [recorded windows](recorded-windows.json) give the published experimental clock in milliseconds and both feet’s eight pressure channels in model input order. Use the 13 frames ending six rows before the chosen target. Pass only the selected shoe’s columns to the same-foot model. The sample file and portable model can be used offline. [Original CC0 data](https://doi.org/10.6084/m9.figshare.19834324.v1)

## Forecasts after a declared sensor loss

The browser comparison uses the 13.100-second excerpt from id01 on Course A. It falls inside the first 30 seconds used for an earlier single-person engineering fit. The regional pressure transformer was trained on eight other participants. The frame slider selects a target on the distributed 60 Hz clock. All three forecasts use the same frozen transformer and the same 13 input frames spanning 200 ms. The final input position on the archived clock precedes its target by six frames (100 ms). The recording lacks live packet-arrival times.

Select a heel pad (Heel_L or Heel_R on the chosen foot) or a metatarsal pad (Met1, Met3 or Met5). All 13 values in that channel are withheld from both loss forecasts. The zero-fill run sets them to zero. In the surviving-mean run, each frame supplies the other heel value or the unweighted mean of the other two metatarsal values. The remaining seven channels keep their original measurements. The intact forecast uses all eight original channels, including any recorded zeros. The target is always the complete regional pressure from the later frame. The page reports each estimate and its absolute error in mbar for the affected region.

Across 26,138 issue times in nine development recordings from three previously assessed participants, regional mean absolute error was 113.58 mbar with zero fill, 66.91 mbar with the surviving-cell mean and 42.53 mbar with intact inputs. A separately fitted linear replacement gave 70.81 mbar. These averages weight each possible single-cell loss within each region, both feet, both regions, courses and people equally. The reported loss scores refer to the affected region. Substituting a mean can make the other region less accurate. The study simulated one declared failure with known region membership. It did not test physical failures, loss of all cells in a region or independent new participants. [Original data and reuse terms](https://doi.org/10.6084/m9.figshare.19834324.v1)

## Data and fitting

The NEWBEE study recorded three outdoor courses with 20 adults. The authors aligned sensor streams after recording and linearly interpolated insole readings to 60 Hz. We used one person to check the files, eight to fit models, three to compare development versions, and eight for the frozen test. Every course from a person stayed in the same group. The training and development groups contributed 66,909 and 26,138 forecast windows respectively. The final group contributed 67,355 across 24 recordings. We issued forecasts every 12 rows and checked timestamp spacing. Each scored endpoint was 100 milliseconds after the issue time on the interpolated clock. Interpolating an input can use the next original sample, so the test measures the prepared export and leaves live input availability unverified. [Recording methods](https://doi.org/10.1038/s41597-022-01580-3)

The two recurrent models use the same 20-unit gated recurrent layer and linear output, with 2,616 adjustable values each. The layer updates an internal state as it reads each sample. It predicts the change from the latest reading. The same-foot model makes a separate pass for each foot, replacing the other foot with zeros after standardization. Each pass supplies only the forecast for its own foot. The both-feet model forecasts all 16 readings in one pass. Fit-only standardization, training order, seed 2731, ten epochs, 512-example batches, and double precision were shared. The linear models used a fixed penalty of 0.01 on standardized input weights and each person's courses had equal training weight. The trend baseline extended the change between the latest reading and the reading two ticks earlier.

## Final test

The error is the absolute difference between forecast and recorded pressure. We averaged channels and windows within each course, then courses within each person, then people equally.

| Forecast | Mean absolute error (mbar) |
|---|---:|
| Latest reading carried forward | 60.37 |
| Recent trend extended | 63.01 |
| Same-foot linear | 60.62 |
| Both-feet linear | 62.63 |
| Both-feet recurrent | 50.27 |
| Same-foot recurrent | **49.58** |

Drawing eight people with replacement in 10,000 paired draws gave the following central 95% intervals. The same-foot recurrent model lowered error by 11.04 mbar versus the same-foot linear fit (9.85 to 12.29 lower) and 10.80 mbar versus carrying pressure forward (7.95 to 14.00 lower). It beat both baselines for all eight people. The both-feet recurrent model had 0.69 mbar higher average error, with an interval from 0.43 lower to 1.72 higher. The observed benefit of the recurrent models applies to this offline collection. Live sensor timing, force estimates, and transfer to another collection remain untested. [Full results](results.json)

## Run the model

Open the browser example or extract the offline ZIP and open `Open insole pressure.html`. The page opens on measured regional pressures. The generated example below it accepts a variable pressure level. To run your own history with Node.js, use `node run.mjs input.json`. The JSON file uses `{"side":"left","history":[...]}` with 13 rows of eight values, oldest first. Use `"right"` for the other foot. The included `example.json` is a valid input. For both feet, use `"both"` with 16 values per row, placing left before right. [Interactive example](https://eliminatenoise.github.io/NeuroTranslation/outdoor-insole-pressure/) · [Offline ZIP](https://raw.githubusercontent.com/eliminatenoise/NeuroTranslation/main/benchmarks/outdoor-insole-pressure/outdoor-insole-pressure.zip) · [Simple edition](SIMPLE.md)

The standalone implementation reproduced archived PyTorch forecasts on 72 windows from all 24 final recordings to within 0.000000000001 mbar. The command-line example uses generated inputs. The recorded regional examples use the engineering participant. Archive data are CC0 through Figshare and the released code and weights are CC0. See [the license](LICENSE) and [the source record](https://doi.org/10.6084/m9.figshare.19834324.v1).
