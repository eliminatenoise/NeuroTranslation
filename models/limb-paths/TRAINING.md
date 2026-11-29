# Training and evaluation

## Reproduce the compact checkpoint

Unpack the training data ZIP beside the model folder. From the model folder run:

```sh
python train.py --data ../NeuroTranslate-Limb-Path-Data --output ../refit --source pooled --threads 4
```

Use a fresh output directory. The portable program checks the fitting and development file hashes before use. It initializes the temporal blocks from the released finger checkpoint and chooses the training epoch using development recordings. The test files stay separate. The released pooled model reached the selected epoch at 13, and stopped after epoch 21. Use the fitted weights with `python forecast.py example.json --weights ../refit/pooled.safetensors --out refit-forecast.json`. The command also accepts way or cmu for the initial single-source fits. The reported CMU specialist used an additional lower-rate development-only training pass.

To score the published model on the two reserved sets, run the evaluation command below. It returns the error for each consecutive 100 ms movement and lists how many people or recording groups contribute.

```sh
python evaluate.py --data ../NeuroTranslate-Limb-Path-Data --out test-scores.json
```

[Model package](https://github.com/eliminatenoise/NeuroTranslation/releases/download/limb-paths-2026-11-30/NeuroTranslate-Limb-Paths.zip) · [Training and test windows](https://github.com/eliminatenoise/NeuroTranslation/releases/download/limb-paths-2026-11-30/NeuroTranslate-Limb-Path-Data.zip) · [Sources](NOTICE.md)
