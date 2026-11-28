# Knee movement in a phone recording

## Read one forecast

Choose a recording and a knee. The number being forecast is the change in the marker’s height between the time of the forecast and the later reading. The orange ring shows how high the model expects a marker on that knee to be 133 milliseconds later. Select Reveal measurement. The white square shows where the marker ended up vertically. A positive number means it went up. A negative number means it went down. Absolute error is the distance between the two heights, regardless of direction.

The larger drawing comes from a laboratory system. Cameras watched small reflective markers attached to the person’s skin. Before releasing those positions, the researchers smoothed out rapid changes and estimated missing positions across short gaps of up to ten laboratory-camera frames. The white square and the error score use that published reference. The files do not say which individual values were filled. You can rotate those measured positions by dragging the view or moving the Rotate view control. Reference bones adds a thigh bone and two lower-leg bones from an anatomical atlas. Their position illustrates how the leg is oriented. The markers provide the measurements. The atlas provides the shape of a different person’s bones.

The second drawing comes from one phone. Software estimated body points in each image. The recording archive contains those positions after smoothing. Smoothing a point can use pictures taken just after it. To give the forecast a fair test, we used a phone position centred ten frames before the time we issued the forecast. Each panel shows its own time. Play moves the excerpt forward. You can also move through it by hand.

For example, a forecast of +12 mm and a later reading of +9 mm give an absolute error of 3 mm. The knee could also move sideways or toward the camera during that interval. The score answers only how far it moved vertically. It would take another measurement to tell whether the person was pressing against resistance while making the same movement.

## How the earlier movements help

First try No movement. It predicts that the knee will stay at its present height. Then try Match an earlier repetition. That method looks back through the same recording for a time when the knee was moving in a similar way. It uses what happened during that earlier movement to guess what will happen now. This gives a model a demanding comparison in exercises that repeat.

Shared attention model considers movements across the body. It combines the earlier repetition with three other estimates and learns a correction. Part of this model had already learned to compare sequences of readings from other movement studies. Of 41,765 adjustable numbers in the compact model, we fitted 3,749 to these camera recordings. We kept the shared attention layers at their earlier values. We tried one, three, five and seven passes through the larger model. We also tried changing its weights in 16 training updates. Readings from the development group led us to keep the version after the fourth update. The browser runs the calculation on your device. The two Research Edition options show forecasts saved from a much larger model. It reviewed an earlier stretch of movement three times and used that information alongside the recent phone measurements.

## What happened with five new participants

The original study recorded 21 male physical-education students. We assigned 12 people to model fitting and four different people to choosing the method. The other five supplied the final test. Every camera angle and exercise from a given person stayed in the same group. Their five excerpts show jumping jacks, high knees, a squat, a treadmill walk and lunges. [Study by Guo and colleagues](https://doi.org/10.1038/s41597-026-07862-4) · [Recording archive](https://doi.org/10.5281/zenodo.18399031)

The phone and laboratory system had separate clocks. We first looked for the same movement in two early stretches of each recording. We used the shoulders, elbows, wrists, pelvis and ankles to find the time difference, then checked it against a third stretch using the knees. When two repetitions were too similar to tell apart, we left that view out. Thirteen of the 48 possible test views passed. We tried the same check 198 times with a deliberately wrong pair, matching a phone recording with a different person doing the same exercise. Every wrong pair was rejected. We also needed an early laboratory reading to work out how a change in image height related to a change in millimetres for that knee.

The model made 34,938 forecasts. A later displacement could be scored from the archived marker positions for 34,828. We gave each person equal weight. The shared model missed the later height by 19.28 mm on average. Predicting no movement missed by 32.21 mm. The shared model did better for each of the five people. Matching a previous repetition missed by 19.46 mm, almost the same as the shared model. The larger updated Research Edition missed by 19.78 mm.

Only three of the five people gained from using the shared model over a previous repetition. Subtracting the repetition error from the model error gave −0.19 mm. To show how much that average depends on these five people, we repeatedly sampled five from the group, allowing a person to appear more than once. The middle 95% of differences ran from −1.58 mm to +0.92 mm. The range includes an advantage for either method. Moving the estimated clock match by just one phone frame could reverse that result. These numbers concern the vertical travel of a skin marker in these recordings. The recordings give no corresponding measure of nerve activity, joint force or muscle force. Live webcam accuracy for this method remains unknown.

Each forecast comes from one knee at one time. A long recording therefore supplies many more numbers than a short recording. To keep one long recording from deciding the answer, we worked out an average for each knee in a view, then for the views of each exercise, then for each person. The five people each had the same say in the final average. The result is an estimate from five people, even though there are thousands of time points.

## Open the model and use another recording

In NeuroSurge Full or Lite, press F and enter `compare knee movement`. You can also choose Compare recordings and follow Phone and optical motion. In the Interoceptomics stage guide, choose Movement model, then Phone and optical motion and Open here. The C camera control opens the separate live movement mirror.

For offline use, extract the entire NeuroTranslate-Phone-Motion download. Open the launcher for Windows, macOS or Linux. It uses Node.js to start the viewer on your computer. Keep its window open while you use the viewer. Choose Save this input to keep a set of model readings. Open model input runs that file again in the browser.

For Python, open a terminal in the download’s model folder. Install its listed packages with `python -m pip install -r requirements.txt`. Run `python predict.py --input example.json`. To try fresh data, supply a single-person phone tracking file and a matching early laboratory recording. Both must follow the same measurement format and pass the timing check. The Technical guide gives the commands for preparing the data, fitting your own checkpoint and running the original Research Edition. To train a copy, first obtain the two recording ZIP files from the university archive. The preparation command in the Technical guide puts the fitting people and the checking people in separate files. The training command writes new weights to a folder you choose. To run the larger edition, download the camera extension and the earlier joint model, then obtain the publisher’s original weights. These three pieces let the research script reproduce the saved forecast shown here. The model folder also includes two examples from people used for fitting. The further-training command uses their measured movement to adjust a copy of the larger model. It writes the copy to a new folder. You can give that folder to the same prediction command and compare the result with your starting model. The evaluation command in the Technical guide repeats the comparison on the five people held aside. It saves the forecasts before reading the later laboratory measurements. The complete results table below includes each method tested.

| Method | Mean absolute error |
| --- | ---: |
| No movement | 32.21 mm |
| Continue recent speed | 51.69 mm |
| Fit recent motion | 34.66 mm |
| Match an earlier repetition | 19.46 mm |
| Keep shared attention weights | 19.28 mm |
| Update shared attention weights | 19.34 mm |
| Train camera attention from scratch | 19.60 mm |
| Low-cost episode summary | 20.00 mm |
| Current motion without episode information | 19.55 mm |
| Research Edition, earlier recurrent weights | 19.79 mm |
| Research Edition, further readout training only | 19.79 mm |
| Research Edition, updated recurrent weights | 19.78 mm |
