# Hand movement in daily tasks · Simple

[Technical](TECHNICAL.md) · [Model files](README.md) · [Sources](NOTICE.md)

## Run the example

The program estimates the angles a glove will measure three tenths of a second from now. It uses eight sets of recent readings from five places on the hand. The download includes the program, both trained versions and an example with invented readings.

1. Extract the download and open a terminal in the extracted folder. Use a Python installation with the package installer `pip` available.
2. Run `python -m pip install -r requirements.txt` to set up the packages. On Windows you can use `py -3` in place of `python`.
3. Run `python predict.py` to print a guess for each of the five angles. The result includes the glove's channel numbers, the predicted angles in degrees and how far ahead the program predicted.
4. Run `python predict.py --mode pose-emg` to try the version that also reads forearm electrodes. The example includes invented electrical readings for that test.

If your system uses `python3`, use that command in place of `python`. The included Linux, Mac and Windows launchers run the same example from a terminal. On Linux use `sh run-linux.sh`, on Mac use `sh run-macos.command`, and on Windows open Command Prompt and run `run-windows.cmd`.

## Supply measurements from your own recording

Open `example.json` to see the format. In `angles_deg` put eight rows in time order, with one row every 50 milliseconds. Each row needs the same five calibrated glove readings, in channel order 2, 5, 7, 10 and 13. Use the latest reading available at each row's time. The eighth row is the moment when you want the program to make a prediction.

The two-sensor version also needs `emg_rms_microvolts`. It has twelve values in each row, one for each surface electrode channel. An electrode measures tiny changes in voltage at the skin. To summarize that voltage over the interval preceding a row, take the average of the squared measurements and then its square root. Record the result in microvolts. This tells the program about recent electrical activity. The output still gives glove angles. To run a file called `my-hand.json`, use `python predict.py my-hand.json`. Add `--mode pose-emg` for the two-sensor version. [Exact input details](TECHNICAL.md)

## How the two kinds of practice were compared

The recordings come from MyoKi, a study of hand movements in everyday tasks. Twenty people supplied the examples from which the program learned. Six other people supplied readings used to choose which stage of training to keep and how many times each prediction should pass through the same part of the model. Nine people were kept aside for testing.

Both expanded versions kept the same 5,122 short examples from the original four tasks. The first expanded set added more examples of those four tasks. The second added examples from twelve other activities. Both received 4,376 extra examples with the same count from each person and repetition. This comparison gives the training sets the same amount of data and changes the kinds of practice in it.

For each input type the release averages the answers of three fitted networks. Each network has 14,565 learned numbers and each fit made 1,200 training updates. Six development participants helped choose whether to use one, two or four passes through the part that compares earlier readings. The saved weights keep all the original single-precision numbers from the fits. To score a prediction the test used the reading at 300 milliseconds or the first available reading up to 8 milliseconds later.

## Results on the reserved recordings

The team scored 759 forecasts for familiar tasks and 7,902 for five unfamiliar task variants across 126 trials of daily activities. The variants included different ways of dusting and turning screws, and using a mouse. The programme had tested related activities in earlier work. The recordings and exact task variants in this test were fresh. Each repetition counts equally within a task, each task counts equally within a person's score, and each person counts equally in the final average.

For the unfamiliar tasks, repeating the latest angles gave an average absolute error of **7.80°**. The original four-task models scored **8.40°** from the glove alone and **8.44°** with the electrodes. With the same number of added examples, the glove-only model scored **7.85°** with more practice on four tasks and **7.19°** with more kinds of activity. The wider training also helped the version that reads forearm electrodes, from **8.51°** to **7.73°**. The glove-only model gave the lowest average error and is the default.

To get a sense of variation across people, the study repeatedly drew nine participants from the same group with repeats allowed and recalculated the differences. The middle 95% of those comparisons put the unfamiliar-task gain from wider training at **0.39° to 1.01°** for the glove and **0.47° to 1.11°** for both sensors. The wider glove model beat repeating the last reading by **0.61°**, with a range of **0.18° to 1.05°** better. The two-sensor model's average was **0.07°** better, with a range from **0.67° worse to 0.82° better**. Giving each group of unfamiliar activities equal weight put the two-sensor model behind repeating the angles by **0.13°**.

On familiar tasks, repeating the latest reading scored **6.80°**. With the glove alone the scores were **6.61°** for the original fit, **6.44°** with more repetitions and **6.60°** with more kinds of activity. With both sensors those scores were **6.62°**, **6.54°** and **6.77°**. Each comparison uses the same measured future readings. A result from different gloves, electrode positions or kinds of activity needs its own check. [All comparisons and ranges](TECHNICAL.md)
