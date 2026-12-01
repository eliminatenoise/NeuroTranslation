# Birdsong forecasts · Simple edition

## Follow one song

Choose a recording date. Each date shows a short rendition of the same bird’s song. A motif is a sequence of sounds the bird repeats. A microphone recorded the sound while an electrode array counted electrical events in a brain region involved in producing song. The central display shows the sound. The smaller plot shows activity on one electrode.

Leave Inputs on Electrodes and sound and Method on Chosen on tuning recordings. Move the time slider. At each position, the model reads the preceding 320 milliseconds, just under a third of a second. It produces two forecasts. One describes sound between 20 and 40 milliseconds later. The other estimates the number of electrical events on each electrode during the next 40 milliseconds.

Select a frequency band. Hertz means cycles per second. Higher frequencies correspond to higher pitches, although a real song can contain many frequencies at once. The blue-green surface shows how energy in eight bands changed before the forecast. The orange line shows what the model expects next. Rotate spectral view changes your view of the surface. The readings stay the same.

Choose Reveal measurement. A purple line now shows the actual microphone measurement. Difference gives the distance between the orange and purple values in the selected band. Energy uses a logarithmic scale so strong sounds do not overwhelm quieter ones. The original recording equipment stored microphone integers. These values describe changes in its signal and do not give sound pressure in pascals.

Play earlier sound plays the real recording up to the issue time. Once you reveal the answer, Play full recording plays the complete recorded motif. The playback copy has its volume adjusted for listening. The forecasts and comparisons use the original microphone scale. Two sounds can have similar energy across eight bands and still differ in timing and fine pitch, so the model’s eight numbers do not specify a unique sound to play. Next moves ten milliseconds ahead and hides that time’s answer. Near a recording boundary, some later intervals have no score.

## Choose the model’s inputs

Electrodes only lets the model see 85 streams of electrical event counts. Each stream comes from a local recording site and can pick up several nearby neurons. Select a channel to see its eight recent counts. A model might predict 3.4 events over the next 40 milliseconds. That number is an expectation across comparable situations. The actual count from an electrode is a whole number.

Sound only gives the model the recent microphone measurements. A song has a rhythm and neighbouring sounds often resemble one another, so the microphone can be a strong predictor by itself. Electrodes and sound offers both. The display still lets you inspect what was recorded when you remove a signal from the model’s inputs. The line under each forecast states what the chosen method actually used.

Trained from scratch learns timing and sensor patterns from the bird recordings. Started from grasp attention begins with part of a compact model that had learned to predict signals during human and macaque grasping. It reuses the part that relates one moment to another. Its bird electrode, microphone and output connections start afresh. Each method averages three fits that began from different random starting values. Each fit has 47,565 adjustable numbers.

The microphone took 25,000 readings per second. The electrode recording sampled 30,000 times per second. For each 40 ms period, the model uses all the electrode events and the last 20 ms of microphone sound. That is 500 sound samples. A taper gives the middle of that sound interval more weight than its edges. The program measures how much energy falls into each of eight frequency ranges, beginning at 250 Hz and ending at 10,000 Hz.

The linear model adds up weighted earlier readings. The compact network learns corrections to that forecast. Its two attention blocks each use four ways of relating the eight moments in time. Repeat the last reading carries the latest visible value forward. Time in the motif makes a guess from the point reached in a typical training song. It needs to know where that song began. Fitting-data average gives the same source average each time. These references help tell whether the trained network is adding information beyond a repeated movement or a regularly timed song.

## Read the results

Forty song renditions on June 26 and 27 trained the models. Eight renditions on June 28 helped choose settings. Training checked progress every 160 updates. It stopped after four checks without at least a 0.5% further gain and kept the version with the lowest observed tuning error. The final comparison used nine more renditions on June 30, July 1 and July 5. The models issued 522 forecasts. The study could check 396 against the later readings under the recording’s evaluation mask and time limits.

To score sound, the study compared each predicted band with the microphone reading. It measured the error against the ordinary variation in that band on the fitting days. It then averaged across bands, song renditions and dates. A smaller number means a closer prediction. A score of 0.955 means the average error was 0.955 times the training variation used as the measuring unit.

Using only electrodes, the grasp-started model scored 1.302 and the from-scratch model 1.309. The grasp-started model was closer on two of the three later dates. With previous sound, training from scratch was closer, 0.955 against 0.986. With electrodes and sound together, the errors were 1.193 and 1.257 respectively. The motif-time reference scored 1.297 for sound, and repeating the latest microphone measurement scored 1.260.

Different outcomes can favour different inputs. With both streams offered, the choice made on the tuning day used the sound-only from-scratch model for energy and the electrode-only grasp-started model for event counts. Its counting error was 3.170 events per electrode. The motif-time reference had 2.809 events of error, and repeating the last count had 4.062. Swapping electrode labels raised the grasp-started neural-only sound error to 1.386. The learned mapping depended on which recording site supplied the reading.

The source contains one individual on six dates. The later dates test changes between recordings from that bird. Testing transfer to another bird, or learning whether bird recordings improve a human movement forecast, requires additional individuals and separate comparisons.

## Run a new forecast

In NeuroSurge Full or Lite, press F and choose Show birdsong. Return to game closes the study. In the Interoceptomics movement-model stage, select Birdsong forecasts and choose Open here. The Stage guide link takes you back to the same step.

Open Forecast from your own recording to load a compatible history as a JSON file. Download the example to see the order of measurements. You can supply original microphone samples in place of band values. The model calculates on your device. An uploaded history has no later measurement attached, so it provides a forecast without a comparison score.

For offline use, extract the whole viewer ZIP and start its Windows, macOS or Linux launcher with Node.js installed. With the Python packages listed in the technical guide installed, open a terminal in the model folder. Run `python bird_model.py example.json` and compare the result with expected-example.json. Run `python bird_model.py example-microphone.json` to let the program calculate the bands directly from microphone samples.

To repeat the fit, run `python training/train.py --start transfer --seed 241 --output my-transfer` from the same folder. The last argument names a new folder for your fitted weights. Replacing transfer with scratch starts without the learned grasp timing. The supplied files contain the exact fitting and tuning packets. The tested CPU setup used four training threads on Linux. [Original recordings](https://dandiarchive.org/dandiset/001046) · [FALCON dataset guide](https://snel-repo.github.io/falcon/datasets.html)
