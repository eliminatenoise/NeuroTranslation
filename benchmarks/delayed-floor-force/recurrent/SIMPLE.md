# Recurrent force forecast

Simple

[Open the forecast](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/recurrent/) · [Technical](TECHNICAL.md)

A force plate measures the upward force that acts on a foot against the ground. The model reads the earlier force and estimates how much it will add up to over the next tenth of a second. This total is called impulse and is measured in newton-seconds (N·s). The test compares each estimate with the total from the same plate. For example, a force of 500 newtons held for a tenth of a second adds up to 50 N·s. A force that rises or falls can give the same total.

## The training and the test

We started both versions from the same model, which had already learned from the Lencioni recordings. We then continued one version on GaitRec and the other with a mix of 75% GaitRec and 25% Lencioni. The GaitRec fitting data covered different walking speeds and footwear. The Lencioni fitting data covered level walking, walking on heels or toes, and going up and down stairs. Keeping the starting model, settings and number of updates the same let us compare the effect of the two training mixes.

GaitRec's original training group was divided by person. We used 448,388 windows from 1,299 people to fit the models and another 112,333 windows from 326 people to choose among their checkpoints. The 670 people in the original test group stayed outside this fit and selection. [GaitRec study](https://doi.org/10.1038/s41597-020-0481-z) · [Lencioni recordings](https://doi.org/10.6084/m9.figshare.c.4494755.v1)

The model has 19,681 learned values, all stored at 32-bit precision. It runs one shared block of calculations several times and returns one number, the predicted impulse. Each round uses the same learned values. More rounds take more work and can change the forecast without making the saved model larger. The validation results picked the GaitRec-only continuation at 30,720 training updates, with six rounds when all readings were available and three when the newest 80 milliseconds were missing. We checked one, two, three, four, six, eight, twelve and sixteen rounds. Sixteen had higher validation error than the chosen settings at both delays. A training update is different from a round of calculation. Each update adjusts the model's learned values using 96 examples. During a forecast, each round uses those already-saved values and the result of the previous round. We varied the number of rounds during training from one to eight in the same sequence for both versions.

The independent Gutenberg test used 70,878 windows from 350 people who reported no conditions affecting their walk. The archive records each foot's force in its own segment. For every forecast we took eight 20 ms averages from the preceding 160 ms. The delayed version hides the four newest averages. We saved the forecasts before reading the outcomes. The measured total comes from 25 force readings in the next 100 ms at the archive's 250 readings per second. [Gutenberg study](https://doi.org/10.1038/s41597-021-01014-6) · [Versioned recordings](https://doi.org/10.6084/m9.figshare.c.5311538.v1)

## Average forecast error

The table shows how far each estimate was from the measured total. Error is averaged within each person first, then each person gets equal weight. Values are in N·s. The strongest earlier forecast in both tests was the original mixed-activity model.

| Readings available | Strongest earlier forecast | GaitRec continuation | GaitRec and Lencioni continuation |
| --- | ---: | ---: | ---: |
| All eight averages | 7.705 | 4.301 | 4.215 |
| Newest 80 ms hidden | 15.406 | 12.278 | 11.906 |

The GaitRec continuation chosen in advance reduced error by 44.2% with the full history and 20.3% with the gap. It improved the forecast for 329 and 295 people, respectively. The estimated gains were 3.404 and 3.127 N·s. The 95% intervals from 4,000 resamples of people were 3.183 to 3.626 and 2.750 to 3.514 N·s. The GaitRec and Lencioni continuation scored a little better in Gutenberg, even though it scored a little worse on the GaitRec validation people. Both versions are available for comparison. [Full scores](results.json)

## Where forecasts still miss

With the newest 80 ms hidden, the preselected model did poorly when force had risen or held steady between the first and fourth average. On 39,138 windows in that group, its average error was 17.267 N·s against 14.228 for the previous model. On the 31,740 windows with falling force, error dropped from 15.924 to 6.838 N·s. The analysis covers times while a foot was on the plate and the entire forecast interval was present in the recording. The gaps were made by hiding recorded data.

## Try a forecast

Open the browser page, select one of the treadmill recordings and choose the readings to make available. Under **Training for this version**, choose which recordings were used in the additional training. **Reveal measured impulse** shows the plate's measurement and the errors for that example. The treadmill examples are recordings used for the demonstration. The table above comes from the separate Gutenberg test.

To try your own reading, choose **Your readings**. Enter averages for each 20 ms interval in order from the oldest. Choose **Run forecast**. Below 20 N at the newest available average, the recurrent forecast holds the force steady. To run offline, extract the whole ZIP and open **index.html** or your operating system's launcher. [Offline download](https://eliminatenoise.github.io/NeuroTranslation/delayed-floor-force/recurrent/NeuroTranslate-Recurrent-Force.zip)
