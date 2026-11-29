# NeuroTranslate hand forecast · Simple

## Follow one hand movement

Choose an instruction such as “Extend index and middle fingers”. The volunteer saw a video of someone making the movement. Researchers recorded the video cue separately from the glove that tracked the volunteer’s hand. We supplied short English descriptions of the videos. The two-finger example also asks the volunteer to bend the remaining fingers. Its short description names only the two extended fingers. Two people can watch the same video and bend their fingers by different amounts or at different times.

Leave Time ahead at 300 ms. A thousand milliseconds make one second, so this forecast looks three tenths of a second ahead. The first skeleton shows where the model expects the fingers to end up. The second shows where the glove last saw them. Choose Reveal the later glove reading. The second skeleton now shows the later position, and the table gives the size of the error at each finger.

A positive change means that the finger bent farther. A negative change means that it straightened. Choose Keep the fingers still to give every joint a forecast change of zero. That guess can be quite accurate during a pause. Continue recent finger motion uses the direction and speed already observed, with a reduction in speed learned from the earlier people. You can drag the skeleton or turn it with the arrow keys. The skeleton can bend only within the display’s joint limits. The table preserves the numerical readings.

## Try the movement

In either NeuroSurge game, press F and choose Compare glove movement. Play this forecast on the virtual hand animates a smooth path to the model’s predicted endpoint. Once you reveal the later reading, you can also select Play the measured movement. That version uses a series of glove readings taken 50 ms apart. The recordings contain the base, middle and tip bends of the index, middle, ring and little fingers. The thumb and wrist stay in the starting pose in this display.

To compare your own movement, first reveal the volunteer’s reading. Choose Compare my hand with this movement. Start your camera or choose a local video in the recorder, then choose Set my starting posture. Keep the four middle finger joints in view. The camera records a brief starting position and measures the change over the selected time. If a finger disappears, the comparison needs a fresh starting position. The difference on screen compares two people using two different instruments. It gives no grade for how a hand ought to move.

## How the forecast was made

The two exercises contain 40 hand, wrist and grasp instructions. For each forecast, the program knows how much time has passed since the video started or stopped. That matters because people tend to begin a movement soon after the video starts and relax soon after it ends. Removing the name of the gesture still leaves that timing information.

The program can also read the position of the fingers and electrical activity recorded at the forearm. The muscle sensors measure electrical activity. The glove estimates angles. Neither measurement alone tells us how much force the fingers produce. For the longer motion history, the earliest glove sample came 440 ms before the forecast on one system and 445 ms before it on the other. The program averages short intervals of 50 ms to reduce moment-to-moment variation. A short rest before the video provides a starting reference. Both gloves sent just under 25 readings per second. The released files fill in intermediate times to line the glove up with other signals. The recordings do not tell us how quickly a live user would receive a forecast. The stored angles use 32-bit numbers, and the averages across people use 64-bit numbers to keep more digits.

The program makes three forecasts for each of twelve finger joints, looking 100, 300 and 600 ms ahead. Its compact model has 45,300 adjustable numbers, called parameters. In its chosen setting it reads the short history four times through the same two sets of calculations. Three quarters of the final full-input forecast came from this model. One quarter came from the simpler guess that the fingers would stay where they were.

The first collection, DB1, contains 27 people. Eighteen contributed examples for training, four helped select settings and five supplied the final test. The second collection, DB5, contributed ten different people for a separate test. The ten forearm channels of DB1 were replaced by two armbands with eight channels each in DB5. Both groups wore a CyberGlove II. A difference between groups can reflect the people, the forearm hardware or both.

## Results

We compared the average size of the error in degrees at the middle joint of each of the four fingers. Smaller is better. For the five new people measured on the first system there were 14,000 forecasts at 300 ms. Keeping the fingers still gave an error of 2.807°. Continuing recent motion at a reduced speed gave 2.465°. Giving the model the instruction, the earlier glove positions and the forearm signals brought the error down to 2.324°.

Removing the forearm readings gave 2.335° on that first system. To see how certain that small difference was, we repeatedly drew people from the five test participants and compared the two methods on the same movements. The middle 95% of those differences ran from −0.030° to +0.005°. With so few people, this result leaves room for a small benefit or a small loss from the muscle input.

On the second system there were 16,596 forecasts from ten people. Keeping the fingers still gave 1.575° and continuing recent motion at reduced speed gave 1.421°. The full model gave 1.833°. Removing forearm readings gave 1.848°. The corresponding interval ran from −0.018° to −0.013°. The forearm readings helped this model slightly, yet following recent motion still gave the smallest error of these choices.

Choose Replay the previous repetition to see how far the same person’s fingers moved the last time they saw the same demonstration at the same point in time. Include an earlier repetition uses a quarter of that past movement and three quarters of the current combined forecast. We compared them only where an earlier attempt had already finished. Among 12,600 such forecasts on the first system, adding the earlier attempt lowered the error from 2.319° to 2.248°. Among 13,796 on the second, it lowered the error from 1.788° to 1.602°.

We also tested whether the words could tell the model how an unfamiliar gesture would look. We used 28 types of movements to teach typical patterns, four other types to choose settings and eight further types for the test. The Research Edition read each phrase using one, three, five or eight passes. One pass worked best on the four movements used to choose settings. In the viewer, Match the instruction by its meaning combines the typical movements associated with nearby descriptions. Recalculate the word forecast repeats that combination. It also shows which descriptions contributed most.

Matching the words to their own movements worked better than deliberately pairing them with the wrong ones. Even so, a guess using only the time within the demonstration had a smaller average error on both systems. But adding the words to a forecast based on the earlier glove motion pushed the error up from 2.794° to 2.818° on the 2,800 unfamiliar-movement forecasts from DB1. It also pushed the error up from 2.079° to 2.113° on the 3,319 from DB5. Recognising that two instructions mean similar things did not tell the model exactly how far this person’s fingers would bend.

## How the word flows fit this example

The program first turns something it can observe, such as the words in an instruction or the changing glove angles, into numbers it can compare. That is representation. Context tells us whose hand it was, what they were asked to do, when the forecast was made and how the glove measured the movement. Grounding comes when we open the later reading and check whether the forecast was close.

NeuroTranslate makes the estimate. NeuroReplay lets you inspect a recorded movement. Testing a model on another person tells us something about the model. The proposed test of NeuroTransfer asks a different question about a learner. Someone would have to perform a skill after the teaching cues ended, retain it over time and use it in an unfamiliar task. This glove recording contains no such learning test.

## Run the model

Create a Python 3.13 virtual environment and install the packages listed in requirements.txt. Open the launcher for your operating system to run the invented example. The commands below run a second example and list the supported inputs.

```sh
python forecast.py --list
python forecast.py --mode words --cue "Extend index and middle fingers" --phase 1
python forecast.py --input invented-example.npz --mode CPE --output my-forecast.npz
```

For reproduction and the input fields, see [the model instructions](README.md).

[NinaPro DB1](https://ninapro.hevs.ch/instructions/DB1.html) · [NinaPro DB5](https://ninapro.hevs.ch/instructions/DB5.html) · [Glove calibration study](https://doi.org/10.1038/s41597-019-0349-2) · [Calibrated glove recordings](https://doi.org/10.5281/zenodo.3480074)

## Open a new fit

After fitting, run `python forecast.py --refit training/model --input invented-example.npz`. The command opens the new attention weights and development selection. Add `--scope unseen` to use the model fitted on 28 identities. A regular forecast without `--refit` uses the separately shipped checkpoint.

## Optional full Research Edition

In this experiment a much larger model looked at the short record five times. We asked whether changing some of its internal calculations would help it read finger movement. The experiment used the publisher backbone with the earlier NeuroTranslate movement adaptations. It compared an output-only fit with an update inside the model. Of 29,053,440 eligible parameter values, 24,517,206 differed from their starting values at the chosen step, 52. The optimizer kept FP32 master weights and moments. The backbone ran in its released storage and execution precisions.

The comparison used eight preselected forecasts per held participant. The initial native batch gave a different answer for an identical history when other examples changed. We kept the weights and evaluation rows frozen and reran each complete history independently, including its sensor projection. The table below reports the corrected values. Both acquisitions had already been examined.

| Four middle joints at 300 ms | DB1, 40 histories | DB5, 80 histories |
| --- | ---: | ---: |
| Fixed large model, fitted output | 3.037° | 2.488° |
| Internally updated large model | 2.891° | 2.375° |
| Compact model before blending | 2.679° | 2.014° |

Download the [joint Research package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/joint-movement-2026-11-29/NeuroTranslate-Joint-Research.zip), the [earlier grip update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/grip-recurrence-pilot-2026-11-29/NeuroTranslate-Grip-Recurrent-Update.zip), the [publisher backbone](https://huggingface.co/thinkingmachines/TML-d24-varloop-research/tree/657b53ba5da7baefe9ff15dca5cd25f5bd3dbaa2) and the [new hand update](https://github.com/eliminatenoise/NeuroTranslation/releases/download/glove-trajectories-2026-11-30/NeuroTranslate-Glove-Research.zip). Extract each archive into its own directory. Use the full model environment specified by the joint package. From the compact hand model directory, run the following command with your own extracted paths.

```sh
python research_forecast.py --joint ../NeuroTranslate-Joint-Research --grip ../NeuroTranslate-Grip-Recurrent-Update --base ../TML-d24-varloop-research --update ../NeuroTranslate-Glove-Research
```

The default input is the invented example. Use `--input` for a prepared observation file. Use `--variant fixed` for the output-only comparison. A full-model run needs substantially more memory than the compact model.
