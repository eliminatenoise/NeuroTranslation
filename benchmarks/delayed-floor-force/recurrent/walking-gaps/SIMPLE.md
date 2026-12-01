# Walking force forecasts with missing readings

NeuroTranslate predicted the total upward force on a floor plate over the next tenth of a second. Averaged over five new delays, the blend was more accurate than an earlier model. Keeping the last force average was almost as accurate overall, and the blend made a larger error at one particular delay.

## The test

The recordings came from another lab. People walked across two panels set in the floor. Each panel measured how much force reached it 450 times per second. Cameras tracked markers on the body 90 times per second. We used 677 short intervals from 168 walks by 43 people aged 13–18. We used each stretch of a plate's recording only once within a walk. The walking recordings had been set aside from both model training and decisions about which version to test. [Dataset and licence](https://zenodo.org/records/21840566) · [Data descriptor](https://doi.org/10.1038/s41597-026-08140-z)

Each forecast began with the previous 160 milliseconds of readings. The software took eight averages, each covering 20 milliseconds. To mimic a delayed signal, we removed a fixed amount from the end of that history. A 100 ms gap means the newest reading the model could use was already a tenth of a second old. The model still had to predict the same next 100 milliseconds.

The score measures how far off the forecasts were. A newton is a unit of force. A newton-second is a unit of force added up over time. A force of 200 newtons held for one tenth of a second adds up to 20 newton-seconds. We calculated that total from the 45 actual readings during each forecast, then gave each person the same weight in the reported error.

## The forecasts

The **earlier model** used the same design and trained with all the readings or with an 80 millisecond delay. A second version trained on complete history and six delays. The **route without added hold** used the earlier model when every reading was present and the version trained on more delays when readings were missing. For the five new delays, the **blend** used that same estimate for seven eighths of the prediction and the estimate from holding the last available 20 millisecond force average for one eighth. The **hold** column uses only that last available average. The **recent trend** fits a straight line to the latest two or three available averages, extends it forward, and treats any predicted force below zero as zero.

The table shows the average error in newton-seconds. Smaller numbers mean closer forecasts. The last row averages the five new delays, which are 20, 40, 60, 100, and 120 milliseconds.

| Missing history | Blend | Earlier model | Hold | Recent trend | Route without added hold |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 ms | 5.64 | 5.64 | 7.88 | 7.45 | 5.64 |
| 20 ms | 10.59 | 23.30 | 9.46 | 10.97 | 10.92 |
| 40 ms | 11.71 | 19.65 | 10.58 | 17.06 | 12.07 |
| 60 ms | 13.13 | 17.08 | 11.53 | 29.50 | 13.64 |
| 80 ms | 16.42 | 16.61 | 12.99 | 45.60 | 16.42 |
| 100 ms | 16.56 | 13.16 | 16.21 | 52.21 | 18.14 |
| 120 ms | 15.74 | 16.78 | 21.60 | 50.69 | 16.60 |
| Five new delays | 13.55 | 17.99 | 13.88 | 32.09 | 14.28 |

## What the numbers support

The blend cut error by 24.7% against the earlier model over the five new delays. Its average lead over hold was 2.4%. To see how much that result depended on who was included, we calculated the difference again 4,000 times, drawing a group from the same 43 people each time. A person could be drawn more than once. The middle 95% of those differences placed the blend anywhere from 0.78 newton-seconds worse to 1.39 better than hold. The rule for replacing the model required the whole range to show an improvement over hold.

The test also allowed at most 3% more error than the earlier model at any delay. With 100 milliseconds of missing readings, the blend had 25.9% more error. The candidate therefore missed the replacement criteria.

The team used standing and landing recordings to check which force was vertical. The written axis description says Y is up, while the exported floor is level in Z and the main upward load is in the column labelled `FZ`. We used that verified force column. The test used periods when the plate was known from the complete recording to stay loaded. The model still saw only earlier force readings. Starting and ending a contact may be harder and need another test.

The floor measures the total force that reaches a plate. It can also receive force from both feet. We used the cameras and where the force landed on the plate to look for intervals that could reliably be assigned to one foot. Only three intervals from three people met that stricter rule. When we averaged the five new delays over those three intervals, hold scored 2.48 newton-seconds and the blend scored 4.20. Three intervals leave the accuracy of a single-foot forecast unresolved.
