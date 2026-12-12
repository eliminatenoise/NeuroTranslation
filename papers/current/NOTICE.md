# Credits, licences and notices for this edition of the papers

This file is generated from the papers' own credits table (`shared/credits.tex`), so it says what the papers
say; the table of fonts is added from the font licences that travel with the PDFs. Each paper prints the rows
it relies on; the letter after each heading says which: NeuroTranslation (N), Brain2Body (B), or both.

These papers contain no recordings. For each dataset below, this work selected trials, derived features from them and reports aggregate errors; that is what was changed. The recordings stay with the people who made them.

## Recordings of people

### BHaM Biomechanics Hand Modeling Dataset (N)

- Made by: Maximillian T. Diaz and colleagues. See the dataset description for the author list.
- Version and where: Version 6, Kaggle, <https://doi.org/10.34740/kaggle/ds/7895310>. Descriptor: <https://doi.org/10.1038/s41597-026-06939-4>.
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>.
- Used for: Forecasts during device-guided wrist flexion and extension. The study used recorded wrist movement, torque and surface muscle signals. The papers and download give aggregate errors.


### EEG-EMG-WristMotion Dataset (N, B)

- Made by: Jorge German Perez Blanco and Javier Mauricio Anteliz Ortiz
- Version and where: Version 3, Figshare, <https://doi.org/10.6084/m9.figshare.29666735.v3>. Descriptor: <https://doi.org/10.1038/s41597-026-07287-z>
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The four wrist-pointing studies (the fourth holds the wrist fits of NeuroTranslate 0.0, the general model) and one correction analysis among the fitting people: scalp EEG and forearm EMG added to a forecast of wrist angle. Pointing trials were selected; encoder angles were decoded; motion, EEG and EMG features were derived.

### A kinematic and EMG dataset of online adjustment of reach-to-grasp movements to visual perturbations (N)

- Mariusz P. Furmanek, Madhur Mangalam, Mathew Yarossi, Kyle Lockwood and Eugene Tunik
- [Figshare, version 2](https://doi.org/10.6084/m9.figshare.13377506.v2) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- [Study article](https://doi.org/10.1038/s41597-021-01107-2) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- We used optical wrist positions from the distance task to predict the wrist position 100 ms later and check how often the forecast circle enclosed it.

### KIN-MUS UJI (N)

- Made by: Néstor J. Jarque-Bou, Margarita Vergara, Joaquín L. Sancho-Bru, Verónica Gracia-Ibáñez and Alba Roda-Sales
- Version and where: Version 1.0, Zenodo, <https://doi.org/10.5281/zenodo.3469380>. Descriptor: <https://doi.org/10.1038/s41597-019-0285-1>
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The everyday-tasks study: forearm EMG added to an estimate of wrist angle. EMG features were derived and two of the publisher's calibrated glove-angle columns were used.

### A kinematic and EMG dataset for upper limb and hand movement analysis in post-stroke and healthy subjects (N)

- Made by: Francesca Lucchetti, Gaia Bailo, Monia Cabinio, Alberto Marzegan, Arturo Nuara, Federica Rossetto, Simona Squartecchia, Ilaria Carpinella, Maurizio Ferrarin and Tiziana Lencioni; the two participant records used are by Francesca Lucchetti, Tiziana Lencioni and Gaia Bailo
- Version and where: Figshare participant records HS 01 and HS 02, version 1, <https://doi.org/10.6084/m9.figshare.28596026.v1> and <https://doi.org/10.6084/m9.figshare.28596038.v1>. Dataset paper: <https://doi.org/10.1038/s41597-025-06174-3>
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The elbow study: EMG from one person fitted to elbow angle and tried on another. The two files were used unmodified.

### IACKD: Intention Action Conflict EEG-Hand Kinematics Dataset (N, B)

- Made by: Mengpu Cai, Rongrong Fu, Yaodong Wang, Bin Lu, Saiwei Guo and Fangyao Xu
- Version and where: OpenNeuro ds006840, version 1.0.0, <https://doi.org/10.18112/openneuro.ds006840.v1.0.0>. Descriptor: <https://doi.org/10.1038/s41597-026-07146-x>
- Licence: CC0 1.0. No credit is legally required; the release and its descriptor are cited.
- Used for: The three palm-position studies: scalp EEG against a task clock, EEG added to a forecast of palm position, and that forecast adjusted to a person.

### WAY-EEG-GAL (N, B)

- Made by: Matthew D. Luciw, Ewa Jarocka and Benoni B. Edin. The European Commission supported the original recordings through the WAY project (Wearable interfaces for hAnd function recoverY, FP7-ICT-288551).
- Version and where: Figshare collection, version 2, <https://doi.org/10.6084/m9.figshare.c.988376.v2>. Descriptor: <https://doi.org/10.1038/sdata.2014.47>
- Licence: The two notices disagree: each of the twelve Figshare participant records says CC0 1.0, and the descriptor paper says the data and scripts are under CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>. This work follows the stricter one: the authors are credited, the changes are listed and the WAY project is acknowledged, as the descriptor asks.
- Used for: The two pinch-and-lift studies: scalp EEG and forearm EMG added to a forecast of grip force. The sign of the stored grip force was reversed so that squeezing is positive; timed features were derived.

### HYGRIP (N, B)

- Made by: Pablo Ortega, Tong Zhao and A. Aldo Faisal wrote the acquisition paper; the data deposit names Aldo A. Faisal and Pablo Ortega
- Version and where: Figshare deposit `hygrip.h5`, version 1, <https://doi.org/10.6084/m9.figshare.12383639.v1>. Acquisition paper: <https://doi.org/10.3389/fnins.2020.00919>
- Licence: MIT for the data deposit (its terms: <https://api.figshare.com/v2/articles/12383639/versions/1>); CC BY 4.0 for the acquisition paper. Nothing from the deposit is redistributed here; its MIT notice stays with it.
- Used for: The three paced-grip studies: scalp EEG, forearm EMG and a cue-phase term added to a forecast of the grip sensor's voltage, from right-hand trials.

### Hyser: Open Access Dataset and Toolbox of High-Density Surface Electromyogram Recordings (N)

- Made by: Xinyu Jiang, Chenyun Dai, Xiangyu Liu and Jiahao Fan
- Version and where: Version 2.0.0, PhysioNet, <https://doi.org/10.13026/hxan-pe94>. Paper: <https://doi.org/10.1109/TNSRE.2021.3082551>. PhysioNet's own citation: <https://doi.org/10.1038/s44360-026-00096-z>
- Licence: Open Data Commons Attribution License 1.0, <https://opendatacommons.org/licenses/by/1-0/>. Contains information from the Hyser database, version 2.0.0, made available under the Open Data Commons Attribution License 1.0.
- Used for: The four finger-sensor studies: forearm EMG, a next-day adjustment, the other four finger sensors and a prescribed task, each scored on a forecast of the index-finger sensor's voltage.

### CEMHSEY GRASP (N, B)

- Made by: Shutian Yang, Dongxuan Li, Chen Chen and Xiangyang Zhu
- Version and where: Version 2, two Zenodo deposits, <https://doi.org/10.5281/zenodo.15077957> and <https://doi.org/10.5281/zenodo.15070187>. Acquisition paper: <https://doi.org/10.1038/s41597-025-05733-y>
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The six pinch studies: forearm EMG, the five electrode grids, error bands, new target levels, the next day and a correction learned from other people, each scored on a forecast of pinch force.

### Reach&Grasp: a multimodal dataset of the whole upper-limb during simple and complex movements (N)

- Made by: Published by IIT Dataverse; the record held here names no authors
- Version and where: Version 1.0, IIT Dataverse, <https://doi.org/10.48557/L6OWMM>
- Licence: CC BY 4.0, as declared in the dataset's metadata
- Used for: The long training run: one recording of one person (muscle activity and glove angles). Four invalid rows were excluded and features were derived.

### Daily and Sports Activities (N, B)

- Made by: Billur Barshan and Kerem Altun
- Version and where: UCI Machine Learning Repository, <https://doi.org/10.24432/C5C59F>
- Licence: CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The walking study (NeuroTranslation section 3.1 (Simple: 3.2), Brain2Body section 4.3) and the walking fits of NeuroTranslate 0.0, the general model (NeuroTranslation section 7.4). Two walking activities and the accelerometer axes of the right arm or of all five sensor units were selected, windows of 16 readings with the reading 120 ms later were cut, forecasts were fitted and errors calculated.

### Attempted finger movements recorded from two participants (Finger_RL) (N, B)

- Made by: Charles Guan, Tyson Aflalo, Kelly Kadlec and Jorge Gamez
- Version and where: DANDI Archive 000252, version 0.230408.2207, <https://doi.org/10.48324/dandi.000252/0.230408.2207>
- Licence: CC BY 4.0, as the DANDI record states, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The earlier finger classifier (one participant, one session), the later classifier (a second participant, three dates) and the simulated-hand replay of the later classifier's decisions.

## Recordings of animals

### LINK: Long-Term Intracortical Neural Activity and Kinematics (N, B)

- Made by: Hisham Temmar, Nina Gill, Yixuan Wang and colleagues; the full list of authors is in the reference
- Version and where: DANDI Archive 001201, version 0.251023.2336, <https://doi.org/10.48324/dandi.001201/0.251023.2336>
- Licence: CC BY 4.0, as the DANDI record states, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The macaque study: finger position forecast from motor-cortex recordings of one animal.

### Nonhuman Primate Reaching with Multichannel Sensorimotor Cortex Electrophysiology (N)

- Made by: Joseph E. O'Doherty, Mariana M. B. Cardoso, Joseph G. Makin and Philip N. Sabes; identified also through the Neural Latents Benchmark
- Version and where: Zenodo dataset, version 2, <https://doi.org/10.5281/zenodo.3854034>. Neural Latents Benchmark release: DANDI Archive 000129
- Licence: CC BY 4.0, as the Zenodo record states (both versions), <https://creativecommons.org/licenses/by/4.0/>
- Used for: The earlier fingertip-velocity decoder and its different-day test: two recording days of one macaque.

### Macaque reach-to-grasp recordings with muscle signals, from the FALCON benchmark (N)

- Made by: Adam G. Rouse and Marc H. Schieber recorded the data, and the archive names them as its authors; the benchmark is by Brianna M. Karpowicz, Joel Ye and colleagues
- Version and where: DANDI Archive 000941, version 0.241029.1405, <https://doi.org/10.48324/dandi.000941/0.241029.1405>. Benchmark paper: <https://doi.org/10.52202/079017-2439>
- Licence: CC BY 4.0, as the DANDI record states, <https://creativecommons.org/licenses/by/4.0/>
- Used for: The earlier decoder of muscle activity from motor-cortex recordings and the NDT3-supervised readout comparison on macaque L.

### FALCON M1-B reach-to-grasp recordings with muscle signals (N)

- Made by: Adam G. Rouse and Marc H. Schieber, with the FALCON benchmark team.
- Version and where: DANDI Archive 001209, draft calibration release. [Dandiset](https://dandiarchive.org/dandiset/001209) · [Benchmark paper](https://doi.org/10.52202/079017-2439).
- Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Used for: The unchanged L-readout test on macaque X and the compact readout fit on X. The papers and their source bundle report aggregate results for the M1 comparisons. No recordings or individual forecasts from those comparisons are distributed.

### Touch-area (area 2) recordings with whole-arm movement (N)

- Made by: Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller
- Version and where: DANDI Archive 000127, version 0.220113.0359, credited by the archive to Raeed Chowdhury and Lee Miller, <https://doi.org/10.48324/dandi.000127/0.220113.0359>. Paper: <https://doi.org/10.7554/eLife.48198>
- Licence: CC BY 4.0, as the DANDI record states, <https://creativecommons.org/licenses/by/4.0/>
- Used for: Hand and arm decoding, channel identity, simulated handle motion and first-spike forecasts. We report aggregate scores.

## Trained models

### Neural Data Transformer 3, M1-tuned weights (N)

- Made by: Joel Ye and colleagues. [Paper](https://papers.nips.cc/paper_files/paper/2025/file/a00000e6a2208172700510bcd69d48e9-Paper-Conference.pdf).
- Version and where: 45-million-parameter M1-tuned checkpoint at model repository revision `19c5771816b30249fc1d8301d5771c4374ed7e96`. [Pinned weights](https://huggingface.co/joel99/ndt3/tree/19c5771816b30249fc1d8301d5771c4374ed7e96/m1).
- Licence: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), as listed in the model repository.
- Used for: A source of calibrated forecasts for fitting and a decoder reference. This release reports aggregate results. It distributes no NDT3 weights or individual forecasts.

## Simulators and body models

### MuJoCo (N, B)

- Made by: Emanuel Todorov, Tom Erez and Yuval Tassa
- Version and where: Physics engine, version 3.14.0 in the muscle-pulse run of NeuroTranslation section 7.3; paper: <https://doi.org/10.1109/IROS.2012.6386109>
- Licence: Apache License 2.0 for the source code, as its repository states at version 3.14.0, <https://www.apache.org/licenses/LICENSE-2.0>
- Used for: The physics of the simulated hand and arm.

### MyoSuite and MyoSim (N, B)

- Made by: Vittorio Caggiano, Huawei Wang, Guillaume Durandau, Massimo Sartori and Vikash Kumar; MyoHub
- Version and where: MyoSuite paper: <https://proceedings.mlr.press/v168/caggiano22a.html>. MyoSim, version 0.2.3: <https://github.com/MyoHub/myo_sim>
- Licence: Apache License 2.0, as both repositories state (MyoSim at version 0.2.3), <https://www.apache.org/licenses/LICENSE-2.0>
- Used for: The muscle-driven hand and arm models used in the simulated-hand and simulated-arm studies.

### OpenSim and the macaque arm model (N)

- Made by: Ajay Seth and colleagues; limblab
- Version and where: OpenSim paper: <https://doi.org/10.1371/journal.pcbi.1006223>. Arm model: <https://github.com/limblab/monkeyArmModel>
- Licence: OpenSim: Apache License 2.0, as its repository states, <https://www.apache.org/licenses/LICENSE-2.0>. Arm model: MIT, as its repository states.
- Used for: The macaque arm geometry in the earlier simulated-arm study.

## Brain template

### NIMH Macaque Template, version 2.0, and its CHARM atlas (N)

- Made by: B. Jung, P. A. Taylor, J. Seidlitz, C. Sponheim, P. Perkins, L. G. Ungerleider, D. Glen and A. Messinger; released by the US National Institute of Mental Health (NIMH) through AFNI
- Version and where: NMT v2.0, symmetric, with the Cortical Hierarchy Atlas of the Rhesus Macaque (CHARM), as released by AFNI: <https://afni.nimh.nih.gov/pub/dist/atlases/macaque/nmt/>. Paper: <https://doi.org/10.1101/2020.08.05.237818>
- Licence: No licence is stated in the release or on AFNI's pages for it (read 21 November 2026). The release asks that the paper above be cited; AFNI's page for the template also asks for Seidlitz and colleagues (2018), <https://doi.org/10.1016/j.neuroimage.2017.04.063>, and its page for the atlas for Reveley and colleagues (2017), <https://doi.org/10.1093/cercor/bhw248>. Nothing from the template is redistributed here.
- Used for: The template brain of NeuroTranslation appendix B: three counts of faults in its CHARM region-boundary surface. The template was made by averaging the scans of 31 adult rhesus macaques; the papers print no image of it.

## Typefaces

### Noto Sans and Noto Sans Mono (N, B)

- Made by: The Noto Project Authors
- Version and where: <https://github.com/notofonts/latin-greek-cyrillic>
- Licence: SIL Open Font License 1.1
- Used for: The text of all four papers.

### Fira Math (N, B)

- Made by: The Fira Math authors
- Version and where: <https://github.com/firamath/firamath>
- Licence: SIL Open Font License 1.1
- Used for: The arrows in the paradigms in both papers and the equations in NeuroTranslation.

## Fonts embedded in the PDFs

| Family | Licence | Licence text | Source | Embedded in |
| --- | --- | --- | --- | --- |
| Noto Sans and Noto Sans Mono | SIL Open Font License 1.1 | [Noto-OFL.txt](third-party-notices/Noto-OFL.txt) | <https://github.com/notofonts/latin-greek-cyrillic> ([the licence as copied](https://github.com/notofonts/latin-greek-cyrillic/blob/ffaec0a756877220dbf718ce08b8479a0be82479/OFL.txt)) | all four papers |
| Fira Math | SIL Open Font License 1.1 | [FiraMath-LICENSE.txt](third-party-notices/FiraMath-LICENSE.txt) | <https://github.com/firamath/firamath> ([the licence as copied](https://github.com/firamath/firamath/blob/8f1423fbfcc659c44772d2523be82073eb26ad3a/LICENSE)) | all four editions |

Each PDF embeds Noto Sans, Noto Sans Mono and Fira Math. The seven font files themselves are in the source download, beside these two
licence texts.

## The papers' own text

The text of these papers is dedicated to the public domain under CC0 1.0, to the extent the project holds the rights. Material made by others, which is everything listed above and every publication cited, keeps its own licence and its own requirement of credit.

## Recordings in the later NeuroTranslation comparisons

These studies selected recorded samples and report combined scores. The releases below are under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

- **Rat spikes.** Justin Shin and Shantanu Jadhav recorded rats learning a W-shaped track. The manuscript's one-session comparison uses spike times to check predicted counts and the source of the first recorded spike. Earlier camera readings qualify the forecast times and supply one model input. [Single Day W-Track Learning, version 0.240511.0307](https://doi.org/10.48324/dandi.000978/0.240511.0307)
- **Melbourne treadmill walking.** Tomislav Baček deposited the raw motion and force recordings. The engineering comparison uses heel positions from cameras and vertical readings from the treadmill force plates to score one recording. [Recordings, version 1](https://doi.org/10.26188/24288265.v1) · [Acquisition methods](https://doi.org/10.1038/s41597-024-03444-4)
- **Kuopio walking.** Alexander Beattie, Matti Kortelainen, Paavo Vartiainen and Pasi Karjalainen published the Kuopio Full-Body Dataset. The walking comparison pairs tracked heel positions with measured force to prepare forecast inputs and score movement and force outcomes. [Dataset, version 1.2.1](https://doi.org/10.5281/zenodo.24194741) · [Acquisition methods](https://doi.org/10.1038/s41597-026-08550-z)
- **Utah treadmill walking.** Sarah Hood and Tommaso Lenzi deposited walking recordings from people with above-knee prostheses. Sarah Hood, Marshall K. Ishmael, Andrew Gunnell, K. B. Foreman and Tommaso Lenzi describe the study. The manuscript uses the original camera and force recordings to score separately at 1.0 and 0.6 metres per second. [Recording collection, version 1](https://doi.org/10.6084/m9.figshare.c.4962305.v1) · [Acquisition methods](https://doi.org/10.1038/s41597-020-0494-7)
- **Walking on compliant treadmill belts.** Charikleia Angelidou, Vaughn Chambers, Bradley Hobbs, Chrysostomos Karakasis and Panagiotis Artemiadis published the camera recordings. The forecasts use optical heel and belt positions to predict heel positions 100 milliseconds ahead. [Dataset, version 1](https://doi.org/10.6084/m9.figshare.27180288.v1) · [Acquisition methods](https://doi.org/10.1038/s41597-025-04433-x) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

**Area 2 next-spike comparison.** Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller recorded the macaque hand, load and cortical activity used in this example. The comparison uses 49 observed units from the Area2_Bump release. [Recording](https://doi.org/10.48324/dandi.000127/0.220113.0359) · [Study](https://doi.org/10.7554/eLife.48198) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

**Hand displacement through a simulated handle.** The handle positions, forces and Area 2 recordings used in this comparison came from Han, a macaque studied by Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller. The downloadable results give aggregate forecast errors. [7 December recording](https://doi.org/10.48324/dandi.000127/0.220113.0359) · [4 December source archive](https://doi.org/10.5061/dryad.nk98sf7q7) · [Original study](https://doi.org/10.7554/eLife.48198)

**Transfer and recorded disturbances.** The additional analyses use planar handle positions from Han, L and Chips and recorded task-event times from Han. Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller describe the apparatus and recordings in [eLife](https://doi.org/10.7554/eLife.48198). The Han 7 December export is [DANDI 000127, version 0.220113.0359](https://doi.org/10.48324/dandi.000127/0.220113.0359) (CC BY 4.0). The other recording dates are from the [Dryad deposit](https://doi.org/10.5061/dryad.nk98sf7q7) (CC0 1.0). The paper package contains aggregate errors and trial counts.

**HTML editions.** The browser articles use the same text, citations, source figures and results as the PDFs. The mathematical notation uses MathML generated with [KaTeX](https://katex.org/). The source package includes its MIT notice. The equations and the recorded measurements retain their respective source terms.
