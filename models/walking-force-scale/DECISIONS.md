# Walking-force quantity ladder: choices the protocol leaves to the code

[Results](README.md) · [Results, Simple edition](README-SIMPLE.md) · [Run code, Technical edition](README-CODE.md) · [Run code, Simple edition](README-CODE-SIMPLE.md) · [Protocol](PROTOCOL.md) · [Protocol, Simple edition](PROTOCOL-SIMPLE.md) · [Machine-readable protocol](PROTOCOL.json)

Protocol version 1 ([PROTOCOL.json](PROTOCOL.json)) fixes the data, the split of people into groups, the models and the scoring. It leaves 19 smaller details open: 18 to the code of the run, and one to the export of the fitted models after the run. This file lists each one: what was done, why, and which function does it. The results cite these items by their numbers. If this file and PROTOCOL.json disagree, PROTOCOL.json governs.

## Words used here

- **Stages**: the steps of the protocol, in order (protocol section 14). S0: engineering gates on the 12 earlier fit people. C1b: the separate review of the run code against the protocol. D1: the header probe, which reads only the file headers of the candidates' walks. C2: the qualification receipt and the allocation of people to groups, with their separate review. D2 and D3: the downloads of the training pool and of the evaluation group. S-b: scoring of the rungs below N_max, before any N_max forecast is opened. S-c: the final scoring of everything else. A stage whose name starts with C ends in a commit.
- **Gates G0, G1, G2**: checks in S0 that our code repeats the earlier work exactly (protocol section 13). G0 re-trains the sealed 12-person three-pass checkpoints from the earlier encoded data. G1 rebuilds the 9,946 issue rows of the 36 fit walks from the C3D files. G2 runs the whole path from the C3D files to the checkpoints.
- **Q6, QP, X**: the classes a walk or a person gets in the header probe (protocol section 4.3). Q6 passes every check, including the six-name rule: the six EMG channels `Voltage.LBF`, `LERS`, `LGAS`, `LRF`, `LST` and `RERS` are each present once, in volts. QP passes every check except the six-name rule and has at least four EMG voltage channels. X fails some other check. A person is Q6 with at least three Q6 walks.
- **TAG** and **hash order**: TAG is the fixed text `10.6084/m9.figshare.24192480.v1|walking-scale|` followed by the sha256 of PROTOCOL.json (protocol section 5.1). A hash order sorts items by the sha256 of TAG plus a label and the item, so nobody could choose or foresee the order before the protocol was final.
- **Walk**: one recorded pass along the walkway, stored as one file in the dataset's archive.
- **Issue time** and **row**: a forecast is made every 20 ms of a walk (at sample t). Each issue time gives one row per force plate (plates 1 and 2).
- **Impulse**: the force on a plate added up over the next 100 ms, in newton-seconds (N·s). **New load**: the moment a plate starts carrying a foot.
- **Support**: a row has impulse support when its impulse target can be scored, and new-load support when its new-load label can be scored (protocol section 6).
- **Rung**: one training-set size, counted in people. **Draw**: one fixed way of picking which extra people join a rung. **N_max**: the largest rung, all training people.
- **M1, M2, M3**: the three model families (the compact three-pass recurrent model, ridge and logistic regression, boosted trees). An **arm** is a variant of a family, such as S2 (force only), S4 (fixed number of rows) or S6 (EMG window ending 500 ms before the issue); protocol section 9 lists them all.
- **F4**: the published force baselines (`common-six.npz`), straight-line models stored with four penalty settings each; one setting is chosen on the training-pool people (protocol section 8). Its two earlier-EMG arms, one for impulse and one for new load, use an EMG window that ends 500 ms before the issue.
- **EMG**: muscle voltage measured on the skin. It is not a nerve recording.
- **Fit**: one model trained once on one training set. The run made 1,742 fits; FIT-COMPLETE.json lists each with the sha256 of its file. **Seed**: the number that fixes the random choices of a fit. **Weights**: the numbers a fitted model consists of.
- **Sidecar**: the protocol's word for the JSON file beside a weight file that describes it (item 19). The Simple editions of the results and of the run-code guide call it a description file.
- **safetensors**, **npz**, **ONNX**: three open file formats. A safetensors file holds named arrays of numbers and no program code. An npz file is NumPy's archive of named arrays. An ONNX file holds a fitted model as a graph of standard operations, so that programs other than the one that fitted it can run it.

## When these choices were fixed

Items 1 to 18 were written into the code before any byte of the 80 new people's recordings was read, and none of them was made by looking at a result. Items 1 to 12 and 18 were in the code reviewed at stage C1b. Items 13 to 17 are the fixes for that review's findings. They were committed after the review and before D1, and they were first reviewed with the allocation at stage C2, which found them correct.

D1 therefore ran on the code reviewed at C1b plus these fixes. Of the fixes, only items 13 and 14 change code that D1 uses, and they change only its retry and halt paths. Neither path was taken in D1: all 241 reads were first attempts, every ranged read was answered with status 206, and no local header differed from the central directory.

The first wording of this file was committed together with those fixes, before D1 began: the commit's author time is 11:54:47 UTC on 27 November 2026, and D1 started at 11:55:07 UTC. That commit was not pushed before D1, so this order rests on the local commit record, not on a public time. The first wording said that the choices were written into the code reviewed at C1b; that was wrong for items 13 to 17, as stated above. After D1 and the allocation, the file was reworded in plainer language; after the C2 review, the review history above was corrected and the word list was extended. No choice changed. The first wording has sha256 `55f8f68d9a3ffa56cd262c92e5b1a1358f51212921d1d65c13ce85fde6ae2e95` (git blob `9bc409b59bd61907a078711668a195911539fb05`) and stays in this folder's history. D1 read only the file headers of the candidates' walks. The later stages, from the training-pool download (D2) to the final scoring (S-c), ran on the same day with no choice changed. The results are in [README.md](README.md) and [README-SIMPLE.md](README-SIMPLE.md).

The commit time given above is an author time. The branch that holds these commits was later joined to the repository's main branch by a merge commit (`4762963`). A merge adds one commit and leaves the earlier ones as they are, so in the public history each of them still has its own id, author time and committer time.

Item 19 is of another kind. It was fixed on 28 November 2026, at the export of the weights, after the results had been published. It settles which fitted models are published and in which file formats. It changes no fit, no forecast and no number in the results.

## Data and indices

1. **Member and participant indices.** Each walk gets a number, its member index, and each person a participant index. These numbers only put rows in a fixed order and group them for weighting; no model sees them. The 36 walks of the 12 earlier fit people keep member indices 0 to 35, in the order of the earlier fit caches (`common.FIT12_WALKS`). The walks of the training pool and the evaluation group follow, in ascending order of subject code and then walk number. Participant indices put the 12 fit people first, in the earlier salted hash order (`common.fold_order`), then everyone else in ascending code order. With this rule the 12-person rung reproduces the sealed earlier fits row for row. (`walks.walk_table`)

2. **Positive new-load labels need a known plate state at the issue.** A row is positive when a new load starts in the next 100 ms, and negative when none does. The code makes a row positive only when the plate state at sample t is known, UNLOADED or LOADED, which is the same condition the protocol states for negative rows. The protocol text states the condition for negatives only. The code follows the published adapter (sha256 `1666536b…`, function `label_issues`), which applies it to both, and gate G1 shows that our rows are bit-identical to the published ones on the 36 fit walks. Protocol section 6 says the task is the published task unchanged, so the published rule applies. (`extract.issue_targets`)

## Training tables

3. **The training table is the union of impulse and new-load support.** A row enters a fit's training table when it has impulse support or new-load support. Rows with new-load support but no impulse support count in the new-load weights and in the prior (the weighted base rate of new loads in the training rows), but M1 never draws them, because M1 picks its training rows in proportion to impulse weight; the impulse regressions of M2 and M3 leave them out. At N = 12 there are no such rows (9,586 impulse rows, 9,150 new-load rows, 0 rows with new-load support only), so there this matches the published recipe. The published fit packet asserted that every row had impulse support. (`compact.training_table`, `threepass.TrainingBatch`)

4. **S4 size.** Arm S4 fits each model on the same number of rows at every rung, to separate more people from more rows. That number equals the size of the 12-person rung's training table (the union of item 3): 9,586 rows. Rows are ranked by the sha256 of TAG + `|example-budget|` + N, draw, subject, walk, tick and plate, and the lowest-ranked rows are kept. At N_max, which has no draws, the draw number in this text is 0. (`fit.budget_subsample`, `plan.py`)

5. **Neutral scaling in the force-only tree arm (S2-M3).** In S2 the six EMG channels are absent by design: they are entered as 0 with availability mask 0. The tree input standardises each channel by its mean and standard deviation over the available training values, which are undefined for a channel with no available value. So these six channels get centre 0 and scale 1. The other channels are standardised as published. M3 itself is untouched, and the tree gate checks it bit for bit against the sealed tree file. (`trees.fit_scaling`)

6. **Earlier-EMG arms.** S6 and the two F4 earlier-EMG arms use an EMG window that ends 500 ms before the issue. They are trained on, and compared on, rows where that earlier window is valid. The arm with EMG up to the issue is scored on the same rows, so the comparison is paired. (`compact.training_table` with `emg_mode='earlier'`; `score.py`, masks `impulse_early` and `event_early`)

## Scoring

7. **Brier floor.** The Brier score measures the new-load forecasts. The protocol makes Brier labels confirmatory only with "at least 10 with both outcomes". The code reads this as at least 10 scoreable evaluation people who each have at least one positive and one negative new-load row. (`score.py`, `both_classes`)

8. **Minimum detectable effect.** The smallest effect the test can detect uses the standard deviation of the per-person differences. The code uses the sample formula, which divides by the number of people minus one (ddof = 1). (`score.Scorer.contrast`)

9. **Sensitivity bootstrap.** Besides the primary bootstrap over people, a sensitivity check resamples people and then, for each person, the replicate fits of the rung. Its random indices come from `numpy.random.default_rng(20261128)`, one more than the primary seed 20261127, so the primary index matrices stay exactly as the protocol fixes them. (`score.hierarchical`)

10. **What stage S-b opens.** S-b scores only M1, M2 and M3 at the rungs below N_max; their forecasts are in the only file S-b can open. The secondary arms below N_max sit in the file of other forecasts and are first scored at S-c. (`issue.group_of`)

## Header probe and downloads

11. **Extra walks.** When one of a person's first three walks is not Q6, every further numbered walk of that person (the 4th and, if present, the 5th) is probed, lowest number first, even if the 4th alone would be enough. The protocol allows at most 8 such requests. (`qualify.probe_person`)

12. **Pacing.** Requests start at least 1.1 s apart, rather than 1.0 s, so that network delays cannot bring two requests closer than 1 s at the server. Candidates are probed in ascending code order. (`fetch.Client`)

13. **One retry per read.** A read is one redirect from the stable address (a request that returns a short-lived signed storage address) and one ranged GET (a request for a stated span of bytes). If either answers 429 (too many requests) or 5xx (a server error), the whole read is tried once more after 60 s, starting again at the stable address with a fresh redirect, because the signed address lives about 10 s. A second 429 or 5xx in that read halts the stage. (`fetch.Client.read`)

14. **Local-header mismatch.** Each file in the archive starts with a local header that repeats its name, compression method, CRC-32 checksum and sizes, which the archive's central directory also lists. A local header that differs from the central directory is a failed download check and halts the stage in D1, D2 and D3 alike. In D1 it is never turned into a walk verdict, and no QUALIFICATION.json is written. (`qualify.probe_walk`, `fetch.whole_member`)

## Gates and storage

15. **Reference checkpoints.** Gates G0 and G2 check each sealed three-pass reference checkpoint (seeds 20261124 to 20261126) against its sha256 pin in PROTOCOL.json before comparing tensors. The LSTM checkpoints replayed beside them are not protocol models and have no pin; their sha256 is recorded in the gate receipt. (`gates.part_a`)

16. **Reload equality.** Each saved checkpoint is reloaded and its forecasts are recomputed on every row of its training table (in the gates, the whole 12-person table) before its record is written. (`fit._fit_job`, `gates.part_a`)

17. **Custody folders.** Evaluation walks (D3) and their receipts go to `eval-walks/`, and the EVAL-* arrays to `eval-arrays/`, inside the private folder. The physics-source track may be given read access to `walks/` (the training pool's decoded walks) and `arrays/` (the TRAIN-* arrays, which hold the rows of the 12 earlier fit people and of the training pool), and is never given the evaluation folders, fits or forecasts. (`common.PRIVATE_FOLDERS`)

18. **Forecast precision and disk.** Forecasts are stored as 64-bit floats. Before D1, for the largest case of Q = 80 qualified people (24 evaluation people), they were estimated at roughly 0.5 GB uncompressed. The actual Q is 65, with 20 evaluation people, and the same estimate gives roughly 0.45 GB. The decoded walks of the training pool and the evaluation group add 258,302,336 bytes (from ALLOCATION.json), so the private folder was expected to exceed the protocol's estimate of under 0.7 GB. After the run it holds 1,005,701,390 bytes: the forecasts take 408,303,877, the fits 266,748,297, the decoded walks of the training pool 165,541,248, the decoded walks of the evaluation group with their download records 92,820,207, the arrays 71,913,957 and the other download records 373,804. This changes storage only, not any number. (`issue.py`)

## Export of the weights

19. **Which fits are published, and in which form.** Protocol section 18 promises "the M1 N_max checkpoint (seed 20261124) without metadata plus its sidecar, the M3 N_max trees as ONNX checked against scikit-learn, and the M2 N_max coefficients". N_max is 47 people. The run made many fits at that rung: 50 of M1 with seeds 20261124 to 20261173, one each of M2 and M3, and the secondary arms and the control C4. The export takes the narrowest reading, exactly one fit of each family:

    - M1: the fit `M1|N047|dx|r00`, the first of the 50, because 20261124 is the only seed the protocol names. The published file is the sealed file itself, byte for byte; it already has no metadata block. The scores the results give for M1 are means over the 50 fits, and the results hold no score for this fit alone.
    - M2: the fit `M2|N047|dx`, the only M2 fit of the main ladder at that rung. Its two coefficient vectors and two intercepts are stored as 64-bit numbers in one npz file, value for value as scikit-learn holds them. The sealed file is a joblib file, which can run code when it is loaded, and stays private.
    - M3: the fit `M3|N047|dx`, likewise the only one. Its two tree models are converted to two ONNX graphs that work with 32-bit numbers, in the same way as the project's earlier tree export (F2). Such graphs do not repeat scikit-learn's 64-bit forecasts bit for bit; [weights/WEIGHTS.json](weights/WEIGHTS.json) gives the measured differences.

    No secondary arm, no control, no other seed and no fit of a smaller rung is published. A wider reading, for example all 50 M1 fits, would have published more than the protocol names. The choice was made after the results were known. It selects among fits that FIT-COMPLETE.json had already sealed, and the published files can be checked against the sha256 values in that file. (the files in `weights/`; `weights/weights_check.py`, `tests/test_weights.py`)

## Correction of 2 December 2026

This is a correction of records, not a choice. The download note (`lease_note`) of four records began with a quotation of a private instruction: `QUALIFICATION.json`, the first line of `receipts/D1-walks.jsonl`, `receipts/D2-RECEIPT.json` and `receipts/D3-RECEIPT.json`. On 2 December 2026 that opening clause was reworded to remove the quotation. All four notes now begin with the same statement of fact: "Downloads of openly licensed data for model training were authorised by the project on 27 November 2026, subject to a separate reviewer's admission of each track". The rest of each note is as recorded.

No other byte of these records changed, apart from the sha256 pins that name a changed file. Those pins form a chain from `QUALIFICATION.json` through `ALLOCATION.json`, the two download receipts, `FIT-COMPLETE.json`, the three sidecars, `weights/WEIGHTS.json`, `FORECASTS-SEAL.json`, `P2-TREND-PREDICTION.json` and `RESULTS.json` to `RESULTS-SUPPLEMENT.json`; each was set to the new sha256. No number, result, group, fit, forecast, choice of this file or protocol rule changed. The run-code guides give the details ([README-CODE.md](README-CODE.md#correction-of-2-december-2026), [README-CODE-SIMPLE.md](README-CODE-SIMPLE.md#correction-of-2-december-2026)).

| File | What changed | sha256 before | sha256 after |
| --- | --- | --- | --- |
| `QUALIFICATION.json` | download note | `bf9e042fcd3d599614a0866ce1fc1342b61d63648325961157d6c9c7d6a85137` | `52c605a2d33472d4ac813251836a8cfea98dedc8fb69bf6fe0cfde9c79d13fb1` |
| `receipts/D1-walks.jsonl` | download note (first line) | `d08e0979c24239e9a3b97196c3f2eec197f03ca63656a0dd4a12004f3f4f5849` | `3c6198e445b352daf302c1c4200de43b7f3066c0182e7eaaeeb203f8968d8afe` |
| `receipts/D2-RECEIPT.json` | download note; `allocation_sha256` | `824b2541851751339f43ff4a56b6d47bb44226d44fa343626c68f1e730357181` | `3c38739e543d7a3a7a6b0155e0dac7f163903ff7a6c009189caff82964c48161` |
| `receipts/D3-RECEIPT.json` | download note; `allocation_sha256` | `fc1cd6df1b070b4588a2c57e7c06894cc70b7da3f8168ec1603255e8882f1607` | `f3b0dc904e98f1fb8f94a83a48e6e78a7206d323ce9aec80c395b6c81d2d25eb` |
| `ALLOCATION.json` | `qualification_sha256` | `d1f28610855bf01587bf6286e50f2596bc67fafc6d99dc020459b63553822e08` | `9226ba8ceb36de2c99b4d9ff811e94e6096ce026a07de5c7a95e17c8cbe8311b` |
| `FIT-COMPLETE.json` | `allocation_sha256` | `7280ea43b4b4ac084e51cc709e7ce6ff059d9fcf49740c6681c852d887bf8b57` | `66dc796af5dc169ba50b473e2380a63b87224797db9408a924433394f0ccbd1d` |
| `FORECASTS-SEAL.json` | `fit_complete_sha256` | `98a0b76f7e0eacba02c6014704bd241fbd02ef490e8ca16a3fda1fac124bc2e2` | `3ea838277a1b8e27e8c80e14b2d1e5eedddda4e3ef876d1dcbf9ce1a00e340e4` |
| `P2-TREND-PREDICTION.json` | `fit_complete_sha256`, `forecasts_seal_sha256` | `e8d1c45724945306a2d9112b9d36009209406e810552215a0b1006112cf951e2` | `dd3637e78063fd0413f70cccd5af296df881718669d9ec11eb49626cbb5b5efb` |
| `RESULTS.json` | `p2_sha256`, `fit_complete_sha256`, `forecasts_seal_sha256` | `e7cf4061709d035b249bc941b9238b706b964d2bb6e6f286d1150d307f443c1f` | `53dab9cf56fe6b82d83dc88532ac17aba1b1b8e629063f6683359372152b6997` |
| `RESULTS-SUPPLEMENT.json` | `results_sha256`, `p2_sha256`, `fit_complete_sha256`, `forecasts_seal_sha256` | `cd90082cc9f62f8e5d7bcc7f6209dde04bc26ccd773b4f05a64610efae08bec8` | `ba8775e301576b9d4b80091fc582d3c180a85a755e3cba805d791c827ecb75c8` |
| `weights/M1-N047-seed-20261124.json` | `fit_complete_sha256`, `allocation_sha256` | `ac41a06a522b5ff1ff780fa19272b5dc5abe4050fb7d3fcf24e6d3f616cbc521` | `1e76874eab8303e0b74c8b8ccb20a087587c0bf080645b91b4cee19bad6c4a65` |
| `weights/M2-N047.json` | `fit_complete_sha256`, `allocation_sha256` | `68869c23fa8c7be307ddcb8cc1de5288ce1ac03420c038a790b6ab6e04cbd351` | `d2c249e3a759edba7d474111c221277ec571e1755c3207523ff4eb4e5138f13f` |
| `weights/M3-N047.json` | `fit_complete_sha256`, `allocation_sha256` | `d95b50b08b5bb36db0632a9772130f88e4adf78b7bd6252d1173a513a5559f5e` | `d2dcbc6e308b5faf8700f74dd7aab585dbbfa62cc8cfd5226b47f9a16ce7285e` |
| `weights/WEIGHTS.json` | `sealed_records_sha256` of `ALLOCATION.json`, `FIT-COMPLETE.json` and `FORECASTS-SEAL.json`; the sha256 of the three sidecars | `a5e71bea922430ff9c81617378acade72f6fbfa94e773ae2f5dc38517ae25bcc` | `424236c8239adfc8e3a137186826ba977bbe8c792b3fd93c64afc5cf49782fb1` |

## Wording change of 2 December 2026

This is a change of wording, not a choice. Some sentences of the protocol's two editions and of the two run-code guides named the person who would admit the earlier roster, give the download lease, admit or allow the optional F5 scoring, or take the decisions listed in protocol section 20. On 2 December 2026 they were reworded to remove these private references; they now name the same steps without naming a person. No stage, condition, decision, number, date, section number or result changed. `PROTOCOL.json` is not changed, because its sha256 is the salt of every hash order (TAG). None of the four files below is pinned by sha256 in another record.

| File | Passages reworded | sha256 before | sha256 after |
| --- | --- | --- | --- |
| `PROTOCOL.md` | sections 3.3, 4.1, 8, 19 and the title of section 20 | `2cc5245f8f0c3d28063c5fa2f7b16ade3db755e1b60338110bcab633b3a78243` | `bb8893bf0b8812773f491f7255c2ea302d80ae2497dcc144068f99c978dc387b` |
| `PROTOCOL-SIMPLE.md` | the plan in brief, the word list, sections 3.3, 4.1, 8, 19 and the title of section 20 | `826e9bdef5693de28eb7c5aea0119af433695b5c35feafae8e8a246dd990c066` | `2336e06b6565040fe08c20dfde9e9e05252ea22b9b271a119fe9102918abf415` |
| `README-CODE.md` | what stage D1 needs | `df09fd0ad9c5ff3f65cfeffd5d6f4069d17dd0e28160f90b6ae67e88501e0f7c` | `5f6962c32a2aa6a1fd06e243aea5574424c9ae8861f41890ca8fb02a8025d5dc` |
| `README-CODE-SIMPLE.md` | the word list and what stage D1 needs | `a7c06208e39a8d722f425e4c779f1ce7cf79e7b87028b08600d2052100c49496` | `a68b9f150d3ef518e401b91db256fdc07b076b434daf463b28b1fe5fa2b3f489` |
