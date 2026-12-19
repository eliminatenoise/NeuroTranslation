# NeuroTranslate model versions · Simple

Open the [0.0 movement demo](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/) to try a forecast in your browser. The **0.1** downloads include walking models. **0.2** is the model in development, based on [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). The [grip replay](https://eliminatenoise.github.io/NeuroTranslation/grip-force-timing/) lets you see one reason for testing a small part of Qwen4 alongside the whole model.

[Technical guide](TECHNICAL.md) · [Model downloads](../README.md#current-downloads)

## 0.2 · Grip strength and contact

Imagine a gripper that takes time to close. Its last force reading is already half a second old. Even if it could reproduce the force in that reading exactly, your grip might have changed by the time the jaws met.

The replay uses a person’s recorded grip as the reference. First a model estimates how hard the person will squeeze. Then a physics engine called MuJoCo moves the simulated jaws in response to a command based on that estimate. A good estimate can still produce a poor grip if the jaws close too late.

### Compare the forecasts

1. In the [grip replay](https://eliminatenoise.github.io/NeuroTranslation/grip-force-timing/), choose **Short hinged jaws**. Set **Sensor reading age** to **500 ms old**. That hides the last half-second of readings.
2. Choose **80 ms, slower response** and **After fatigue**. Read the **Forecast** column. Each number measures how far the estimated grip missed the recorded grip, averaged without letting high and low misses cancel each other out.
3. Switch **Force forecast** to see the same movement with each estimate. Change the gripper and watch the contact columns. The jaws can deliver a different force even when the forecast stays the same.

| Readings used to make the forecast | Average error after fatigue |
|---|---:|
| Output from the first two layers of Qwen4 | 9.89 points |
| Output from all 40 layers | 10.66 points |
| The recent force readings alone | 10.22 points |

Each point is one hundredth of the person’s measured maximum grip. If a person exerted 50% of their maximum grip and the model predicted 60%, the error would be 10 points. The target was the person’s average grip from 65 to 100 milliseconds after the forecast. For contact, the replay compares the force the jaws delivered over the final 40 milliseconds of that tenth of a second with the same target.

The three methods started with the same eight force readings. Two used Qwen4 to turn the readings into numbers that a small predictor could use. The third kept eight numbers for the force history itself. Another 96 numbers let it fit a curved relationship between the earlier readings and the later grip. The researchers used recordings from three people to fit the predictors. They compared the forecasts at 4,932 times for each reading age across 36 trials from two other people. Both had taken part in earlier analyses. They kept Qwen4 itself fixed. Each person counts equally in the reported average.

The estimate based on the first two layers came closest in this example. These scores describe a [test of the original Qwen4 weights](../../docs/grip-force-timing/simple.md). They leave open how well a trained NeuroTranslate 0.2 will work for a new person.

## 0.1 · The start of a step and the load it carries

A force plate in the floor records the push under a foot. The walking model reads the last 200 milliseconds of force and electrical activity in the muscles. It forecasts the chance that the plate starts carrying weight during the next tenth of a second. It also forecasts the upward or downward force accumulated over that time.

The accumulated force is called **impulse**. A steady push of 100 newtons for a tenth of a second gives an impulse of 10 newton-seconds (N·s).

In a test at a different laboratory, eight people new to the model walked on a treadmill. Only force readings were available to the model. A simple rule extended the recent trend in force. Its average error was **9.64 N·s**. The best Research Edition setting for impulse, three passes, gave **10.69 N·s**. One pass gave the lowest squared error for the chance of a new load. [Eight-person treadmill test](../../benchmarks/expanded-walking-research/cross-lab-force/SIMPLE.md)

A pass runs the calculation through the middle 12 of the model’s 24 layers. With three passes those 12 layers run three times on the same example. The numbers learned during training stay fixed. In a separate comparison on nine walks from three people, three passes gave smaller average errors on both forecasts than two or four. Those walks had already been scored. [Pass-count comparison](../../benchmarks/expanded-walking-research/pass-count/near-three/SIMPLE.md)

Choose the base model that matches your download. The [expanded Research Edition](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/expanded-walking-2026-11-24) uses **TML-d24-varloop-research**. The [companion walking model](../neurotranslate-0.1/README.md) uses **Inkling 2 Mini**. Each download contains the parts fitted to walking. The setup instructions show where to get the rest.

## 0.0 · Try a movement forecast

Open [shared motion](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/), choose a movement and enter earlier readings or try the invented example. For the separately trained joint model, [download 0.0](../neurotranslate-0.0.zip), extract the folder and use the Demo launcher for your operating system. It runs locally with Python and NumPy. [Joint model setup](https://eliminatenoise.github.io/NeuroTranslation/joint-alpha/)

One early model learned from wrist movements recorded by a headset and from a rat moving along a track. Both tasks used the same **5,184 learned numbers** in one part of the model. That count applies to this shared part alone. In five earlier tests on new people, a simpler forecast matched it or did better. [The comparison model](../neurotranslate-0.2/PROTOCOL-SIMPLE.md#the-earlier-shared-encoder-neurotranslate-00)

## The November study

The [plan dated 28 November 2026](../neurotranslate-0.2/PROTOCOL-SIMPLE.md) used the name 0.2 for an earlier design. Its [training inventory](../neurotranslate-0.2/MIXTURE-MANIFEST.json) belongs to that study.

The plan proposes training one part of a model to recognise patterns in movement across several sources. The next step would be to hold that part fixed and train smaller parts to use its output. One test predicts where body markers will move in Gait120. The other predicts where a wrist will move in AJILE12. Both start with movement alone. Separate comparisons add electrical readings from the muscles or the surface of the brain.

A long recording can supply many short examples of the same movement. To find out whether variety helps, the plan calls for changing the mix of sources while keeping the number of examples the same. A separate comparison would change the number of examples.
