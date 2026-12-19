# NeuroTranslate model versions · Technical

[Simple guide](SIMPLE.md) · [Model downloads](../README.md#current-downloads)

## 0.2 · Qwen4 and simulated grip

NeuroTranslate 0.2 is in development. Its base model is [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). The [grip replay](https://eliminatenoise.github.io/NeuroTranslation/grip-force-timing/#technical) reports a separate experiment with fixed Qwen4 weights. Only the force predictors were fitted to these recordings. MuJoCo simulated the grippers.

All three predictors used eight trailing force bins. Two took features from Qwen4 after 2 or 40 layers. The third used 96 radial and eight linear features of force history. Training used three participants. Development scoring used 36 trials from two previously studied participants, with 4,932 forecast times per sensor age. The target was mean recorded grip 65–100 ms after each forecast, normalised by measured maximum grip.

Select **Short hinged jaws**, **500 ms old**, **80 ms, slower response** and **After fatigue**. The **Forecast** column gives mean absolute errors of **9.89**, **10.66** and **10.22** percentage points of maximum grip for the two-layer, 40-layer and force-history predictors respectively. Errors are averaged within each trial and then by participant. The contact columns compare mean simulated force over 60–100 ms with the recorded 65–100 ms target. Selecting another gripper changes the simulated mechanics while retaining the force forecast. [Method](../../docs/grip-force-timing/technical.md) · [Aggregate results](https://eliminatenoise.github.io/NeuroTranslation/grip-force-timing/results.json)

A test of a trained NeuroTranslate 0.2 checkpoint on new participants remains open.

## 0.1 · Walking checkpoints

The [expanded Research Edition](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/expanded-walking-2026-11-24) uses **TML-d24-varloop-research**. The [companion walking adapter](../neurotranslate-0.1/README.md) uses the separately trained **Inkling 2 Mini**. The walking task uses 200 ms of muscle activity and vertical plate force to forecast new-load probability and signed vertical impulse over the next 100 ms.

A pass in the expanded model traverses the middle 12 of 24 decoder layers with fixed weights at inference. In the [force-only treadmill comparison](../../benchmarks/expanded-walking-research/cross-lab-force/TECHNICAL.md) on eight new participants, linear extrapolation from the last two force means gave **9.64 N·s** mean absolute impulse error. The best Research Edition setting for impulse gave **10.69 N·s** at three passes. One pass minimised squared error for the new-load probabilities. On [nine previously scored walks](../../benchmarks/expanded-walking-research/pass-count/near-three/TECHNICAL.md) from three participants, three passes reduced the average error on both outcomes relative to two or four.

## 0.0 · Compact models

[Shared motion](https://eliminatenoise.github.io/NeuroTranslation/shared-motion/) runs in the browser. The [0.0 ZIP](../neurotranslate-0.0.zip) includes a separately trained joint model. Its [Demo launchers](https://eliminatenoise.github.io/NeuroTranslation/joint-alpha/) require Python and NumPy.

The [November comparator](../neurotranslate-0.2/PROTOCOL.json) uses the 5,184-parameter encoder in `movement-weights.npz`, shared between HoloAssist wrist tracking and W-track distance in one rat. Simpler forecasts matched or beat this encoder in the five cited unseen-person tests. Other 0.0 models have their own weights.

## November 2026 protocol

The [28 November protocol](../neurotranslate-0.2/PROTOCOL.md) and [training mixture](../neurotranslate-0.2/MIXTURE-MANIFEST.json) retain their original 0.2 designation. The protocol proposes training one encoder across sources, then freezing it before fitting task-specific adapters and readouts.

The two proposed primary human tests use movement history to predict marker displacement in Gait120 and wrist displacement in AJILE12. Secondary comparisons add surface electromyography or cortical surface potentials. The design varies source diversity at fixed window count and tests the effect of window count separately.
