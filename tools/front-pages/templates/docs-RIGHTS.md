# Whose recordings these are, and what you may reuse

**What the project wrote is yours to take.** Its text and code are dedicated to the public domain under [CC0 1.0](LICENSE), as far as the project holds the rights.

**The recordings are not the project's to give.** Eleven open datasets carry every study of the numbered table, and seven more carry the studies published after it and the 3D recordings. Each belongs to the people named below, under the terms named below. The repository holds fitted models and summary results derived from those recordings, and some excerpts of the recordings themselves, named below under their datasets. The credit set out here travels with all of it. Fetch a recording from its own archive. A file you open in a browser page stays under the terms it came with.

## The eleven datasets of the numbered table

The study numbers are those of [the studies page](../benchmarks/README.md).

### EEG-EMG-WristMotion Dataset, version 3

Studies 1 to 3 and 28, row 29, the wrist trial example, the browser copy of study 28's models, and the wrist-angle task of the general model's shared fit ([`models/neurotranslate-0.0/`](../models/neurotranslate-0.0/)), with its browser copy ([`models/neurotranslate-browser/`](../models/neurotranslate-browser/)), the [page](shared-motion/README.md) that runs it and its forearm correction; and row 29's model, refitted on all six people ([`models/wrist-specialist/`](../models/wrist-specialist/)). Recorded and shared by Jorge German Perez Blanco and Javier Mauricio Anteliz Ortiz, under CC BY 4.0.

Changed here: pointing trials were selected, the encoder angles decoded, and motion, EEG and forearm EMG features derived for the models. Study 28 publishes its three fitted models, with the scales taken from the recordings, and [`interfaces/paired-wrist-browser/`](../interfaces/paired-wrist-browser/README.md) repacks the same fitted numbers for a web browser, as `models/neurotranslate-browser/` does for the shared fit's wrist-angle task. The shared fit's forearm correction is fitted on row 29's six people, and `models/wrist-specialist/` reuses study 1's fitted motion network with a correction fitted on the same six: all of them keep this credit and the dataset's CC BY 4.0 terms.

The [wrist trial example](../interfaces/wrist-language-motion/README.md) holds one three-second trial of the recordings themselves (participant 41, run 03, block 1, trial 1), under the same licence. Changed there: the interval was selected and the two forearm channels were subtracted.

[Deposit](https://doi.org/10.6084/m9.figshare.29666735.v3) · [Descriptor paper](https://doi.org/10.1038/s41597-026-07287-z) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### KIN-MUS UJI, version 1.0

Study 4. Recorded and shared by Néstor J. Jarque-Bou, Margarita Vergara, Joaquín L. Sancho-Bru, Verónica Gracia-Ibáñez and Alba Roda-Sales, under CC BY 4.0.

Changed here: the raw forearm EMG was selected and reduced to sixteen amplitude values per channel; two models were fitted, one on the task and its timing and one with the EMG added; the differences were averaged with each person counted equally.

[Deposit](https://doi.org/10.5281/zenodo.3469380) · [Descriptor paper](https://doi.org/10.1038/s41597-019-0285-1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### A kinematic and EMG dataset for upper limb and hand movement analysis in post-stroke and healthy subjects

Study 5. The dataset paper is by Francesca Lucchetti, Gaia Bailo, Monia Cabinio, Alberto Marzegan, Arturo Nuara, Federica Rossetto, Simona Squartecchia, Ilaria Carpinella, Maurizio Ferrarin and Tiziana Lencioni. The two participant records used, HS 01 and HS 02 (version 1), are by Francesca Lucchetti, Tiziana Lencioni and Gaia Bailo. Licence: CC BY 4.0.

Changed here: five hand-to-mouth repetitions were taken from each of the two healthy participants, with the elbow angle as stored and the EMG reduced to its amplitude over a short window.

[Dataset paper](https://doi.org/10.1038/s41597-025-06174-3) · [Record HS 01](https://doi.org/10.6084/m9.figshare.28596026.v1) · [Record HS 02](https://doi.org/10.6084/m9.figshare.28596038.v1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### IACKD: Intention Action Conflict EEG-Hand Kinematics Dataset, version 1.0.0

Studies 6 to 8. Recorded and shared by Mengpu Cai, Rongrong Fu, Yaodong Wang, Bin Lu, Saiwei Guo and Fangyao Xu, under CC0 1.0. CC0 asks for no credit. It is given here anyway.

[OpenNeuro ds006840](https://doi.org/10.18112/openneuro.ds006840.v1.0.0) · [Descriptor paper](https://doi.org/10.1038/s41597-026-07146-x) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

### Finger and forearm forecasts

EMG-FK supplies the paired measurements and BodyParts3D supplies reference bones. [Source credits and terms](../models/finger-feedback/NOTICE.md)

### Recorded hand grips

Scalp and muscle readings come from Grasping Box and WAY. The virtual hand and skull use BodyParts3D. [Source credits and licence terms](../models/grip-signals/NOTICE.md)

### Elbow and knee replay

The viewer uses licensed Fitness landmarks and BodyParts3D bones. The model was independently evaluated on SUMediPose. Its public results give group averages. [Sources and terms](../models/joint-bends/NOTICE.md)

### Phone and optical knee motion

Capital University of Physical Education and Sports supplied the recordings. BodyParts3D supplied the reference leg surfaces. The viewer credits both sources and describes the changes. [Data and model terms](../models/phone-motion/NOTICE.md)

### Joint movement forecasts

The FALCON, WAY and HVC collections supplied the paired recordings. Their original authors, measurement transformations and terms are listed with the model. [Recording and model credits](../models/joint-movement/NOTICE.md)

### Birdsong forecasts

FALCON B1 supplied public electrode and microphone recordings from a zebra finch. The study includes transformed signals, credited audio excerpts, fitting packets and model weights. [Sources and transformations](../models/birdsong/NOTICE.md)

### Grasp forecasts from brain and muscle signals

The grasp study reuses WAY-EEG-GAL and FALCON M1-A/B. It adds short credited excerpts from five public recordings alongside aggregate results and fitted weights. The scope of the earlier papers in the section below applies to those earlier editions. [Sources, licences and transformations](../models/neural-grasp/NOTICE.md)

### WAY-EEG-GAL

Studies 9 and 10. Recorded and shared by Matthew D. Luciw, Ewa Jarocka and Benoni B. Edin. The source carries two notices that disagree: each of the twelve Figshare participant records says CC0 1.0, and the descriptor paper says the data and scripts are under CC BY 4.0. The credit here follows the stricter one.

The European Commission supported the original recordings through the WAY project (FP7-ICT-288551). [The original study's acknowledgements](https://pmc.ncbi.nlm.nih.gov/articles/PMC4365902/#ack1)

Changed here: the sign of the stored grip force was reversed so that squeezing is positive, and windows of past force, motion, scalp EEG and surface EMG were taken on the stored clocks. The grip-force and contact-force readers carry fitted models and summary results derived from these recordings.

[Collection, version 2](https://doi.org/10.6084/m9.figshare.c.988376.v2) · [Descriptor paper](https://doi.org/10.1038/sdata.2014.47) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### HYGRIP

Studies 11 to 13. Pablo Ortega, Tong Zhao and A. Aldo Faisal wrote the acquisition paper. The version-1 deposit names Aldo A. Faisal and Pablo Ortega. Licence: MIT for the deposit, CC BY 4.0 for the paper. The MIT notice stays with anything redistributed from the deposit.

Changed here: right-hand trials only, and the sensor's signed voltage forecast as it was released.

[Deposit, version 1](https://doi.org/10.6084/m9.figshare.12383639.v1) · [Deposit terms](https://api.figshare.com/v2/articles/12383639/versions/1) · [Acquisition paper](https://doi.org/10.3389/fnins.2020.00919) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Hyser: Open Access Dataset and Toolbox of High-Density Surface Electromyogram Recordings, version 2.0.0

Studies 14 to 17. Contains information from the [Hyser database, PhysioNet 2.0.0](https://doi.org/10.13026/hxan-pe94), by Xinyu Jiang, Chenyun Dai, Xiangyu Liu and Jiahao Fan, made available under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/).

The finger readers contain models derived from the Hyser 2.0.0 Random dataset.

[Study and benchmark paper](https://doi.org/10.1109/TNSRE.2021.3082551) · [PhysioNet paper](https://doi.org/10.1038/s44360-026-00096-z)

### CEMHSEY GRASP, version 2

Studies 18 to 23. Recorded and shared by Shutian Yang, Dongxuan Li, Chen Chen and Xiangyang Zhu, under CC BY 4.0.

Changed here: one two-finger pinch task was used, with the gauge force as released, as a share of that day's hardest squeeze, and the forearm EMG reduced to amplitude features. The pinch readers ship invented weights, not weights fitted to these recordings.

[Deposit, part I](https://doi.org/10.5281/zenodo.15077957) · [Deposit, part II](https://doi.org/10.5281/zenodo.15070187) · [Acquisition paper](https://doi.org/10.1038/s41597-025-05733-y) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### LINK: Long-Term Intracortical Neural Activity and Kinematics

Study 24. By Hisham Temmar, Nina Gill, Yixuan Wang, Nicholas B. Mellon, Chang Liu, Luis Hernan Cubillos, Rio I. Parsons, Joseph T. Costello, Matteo Ceradini, Madison M. Kelberman, Matthew J. Mender, Aren I. Hite, Dylan M. Wallace, Samuel R. Nason-Tomaszewski, Matthew S. Willsey, Parag G. Patil, Anne W. Draelos and Cynthia A. Chestek.

Licence: CC BY 4.0, as the DANDI record states. The study's aggregate results are published with the papers ([`link-macaque.json`](../papers/current/results/link-macaque.json)); nothing from the recordings themselves is.

[DANDI 001201, version 0.251023.2336](https://dandiarchive.org/dandiset/001201/0.251023.2336)

### Reach&Grasp: a multimodal dataset of the whole upper-limb during simple and complex movements, version 1.0

Study 25. Published by IIT Dataverse, which declares CC BY 4.0. The summary file this project keeps names no authors.

Changed here: one recording was used; four invalid rows were left out, and the surface EMG was reduced to its amplitude over the trailing 40 ms.

[Dataset](https://doi.org/10.48557/L6OWMM) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Daily and Sports Activities

Study 26 and the general model's five-sensor walking fit (row 27 of the studies page). Recorded and shared by Billur Barshan and Kerem Altun through the UCI Machine Learning Repository, under CC BY 4.0.

Changed here: two walking activities were selected, and the accelerometer readings of the right-arm sensor (study 26) or of all five sensors (row 27) were cut into short histories of 16 readings, each with the reading recorded three readings ({{ lead_ms() }} ms) after its last one; forecasts were fitted and their errors computed. The five-sensor folder also holds an excerpt of the recordings themselves: 16 readings, and the reading recorded {{ lead_ms() }} ms after the last of them, from each of the five sensors in one clip of one person, under the same licence.

[Dataset](https://archive.ics.uci.edu/dataset/256/daily+and+sports+activities) · [DOI 10.24432/C5C59F](https://doi.org/10.24432/C5C59F) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Seven more datasets, behind the newer studies and the 3D recordings

These carry the studies published after the numbered table (listed at the end of [the studies page](../benchmarks/README.md)) and the [3D recordings](whole-body/README.md).

### HoloAssist

Two newer studies, [finding a hand movement from a sentence](../benchmarks/hand-language-retrieval/) and [an instructor's words and a one-second wrist forecast](../benchmarks/preceding-instructions/), the [hand search](hand-search/README.md) page that runs both, and the general model's [shared fit](../models/README.md), with its two browser copies and its [page](shared-motion/README.md). By Xin Wang, Taein Kwon, Mahdi Rad, Bowen Pan, Ishani Chakraborty, Sean Andrist, Dan Bohus, Ashley Feniello, Bugra Tekin, Felipe Vieira Frujeri, Neel Joshi and Marc Pollefeys: *HoloAssist: an Egocentric Human Interaction Dataset for Interactive AI Assistants in the Real World*, ICCV 2023, pages 20270–20281. Released under the Community Data License Agreement – Permissive, Version 2.0, which permits use and modification, and sharing the data with the agreement supplied. It places no conditions on computational results, which include fitted models.

Changed here: hand measurements, sentences written by observers and instructors' words were selected and turned into features; models were fitted and scored. The hand search keeps five stretches of one recording, with the observers' sentences and the headset's estimates of the right hand. The agreement's text sits beside each of these and stays with them when they are shared.

[Publisher](https://holoassist.github.io/) · [Paper](https://doi.org/10.1109/ICCV51070.2023.01854) · [Agreement](../benchmarks/hand-language-retrieval/CDLA-Permissive-2.0.txt)

### KIT Motion–Language Dataset

The newer study [which recording a sentence describes](../benchmarks/text-motion-retrieval/). Created by Matthias Plappert, Christian Mandery and Tamim Asfour, from movements recorded for the KIT Whole-Body Human Motion Database, which Christian Mandery, Omer Terlemez, Martin Do, Nikolaus Vahrenkamp and Tamim Asfour described. No open licence to pass on its descriptions, its movements or models fitted to them has been established, so the folder holds only the study's numerical summaries and the facts of its split. To run the study again, fetch the release from KIT.

[Dataset and citation](https://motion-annotation.humanoids.kit.edu/dataset/) · [KIT Whole-Body Human Motion Database](https://motion-database.humanoids.kit.edu/)

### Single Day W-Track Learning, version 0.240511.0307

The newer study [on brain-cell firing and a rat's movement](../benchmarks/wtrack-neural-motion/), and the general model's [shared fit](../models/README.md). By Justin Shin and Shantanu Jadhav (2024), DANDI Archive, under CC BY 4.0. No endorsement by the authors is implied.

Changed here: one rat, one session and one running period were used. 34 whole trips were selected with their original positions and spike times and put in per-trip arrays, from which past-only inputs were built, forecasts fitted and their errors computed. The selected records, the fitted weights and the forecasts keep this credit and licence.

The separate three-rat forecast used sixteen annotated trips from each of six rats. It groups spikes by brain region, pairs their timing with camera observations, and fits or tests models on different animals. Its data excerpts, results and fitted coefficients retain Shin and Jadhav’s CC BY 4.0 attribution, including the recorded trip in the browser and the offline ZIP. [Changes and source credit](../models/population-motion/NOTICE.md)

The shared fit learned from both HoloAssist and this dataset. Its fitted weights are released under CC BY 4.0, with credit to the model and to both datasets; [its data credits](../models/shared-motion-browser/DATA-CREDITS.md) give the full author lists and what was changed. Its two browser copies, [`models/shared-motion-browser/`](../models/shared-motion-browser/) and [`models/neurotranslate-browser/`](../models/neurotranslate-browser/), hold its fitted numbers for a web browser and carry the same credits, with the agreement text of HoloAssist beside them.

[Versioned dataset](https://doi.org/10.48324/dandi.000978/0.240511.0307) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Treadmill muscle and joint-angle recordings

Katmah and colleagues released these recordings through PhysioNet under CC BY 4.0. The 15-frame knee forecast derives weights and aggregate errors from six angle channels at 0.5 m/s. The four-second knee forecasts (the corrections trained for the knees, and the general model's knee task) use the two knee angles and publish derived weights and errors with the same attribution ([their terms](../models/knee-stride/RIGHTS.md)). The knee viewers open with invented values. The separate rhythm reader presents frequencies derived from 12 surface muscle channels and two reconstructed knee angles. Its reported peak rates and fitted coefficients retain CC BY 4.0 attribution. [Rhythm study and reuse terms](../models/gait-rhythm/README.md#sources-and-reuse) Obtain any recorded trial directly from the study. [Full credit and reuse terms](../models/knee-motion/RIGHTS.md) · [Original dataset](https://doi.org/10.13026/r0ea-7161)

### CMU Graphics Lab Motion Capture Database

The [3D recordings](whole-body/README.md): trials 02_06, 13_11 and 132_23. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. Carnegie Mellon permits copying, modification and redistribution of the motion recordings, including use in commercial products, and prohibits direct resale of the data, converted data included. Those terms apply to the movement files in `docs/whole-body/data/` and to their copies inside its page.

Changed here: every fourth frame was kept, with 41 named markers, rounded to 0.1 mm for storage.

The walk/run model was fitted to 31 CMU recordings. Its viewer includes two measured training excerpts, a walk from trial 07_01 and a run from 09_01. Each keeps every third frame from the selected interval and uses 18 surface landmarks. CMU’s terms apply to these excerpts, including copies inside the page and offline ZIP. [Model and data credits](../models/word-motion/RIGHTS.md)

The stride continuation viewer also carries a short walk and run excerpt. It samples the source at 20 Hz and overlays measured and predicted marker positions. CMU’s terms, including the restriction on direct resale, cover the recorded portions in both the viewer and the standalone package. [Stride data credits](../models/stride-continuation/RIGHTS.md)

[CMU terms](http://mocap.cs.cmu.edu/) · [CMU FAQ](http://mocap.cs.cmu.edu/faqs.php)

### A library of human electrocorticographic data and analyses: the finger-flexion recordings

Kai Joshua Miller deposited *A library of human electrocorticographic data and analyses* in the Stanford Digital Repository; Miller and colleagues reported the finger experiment in *Human Motor Cortical Activity Is Selectively Phase-Entrained on Underlying Rhythms* (2012). The recordings are of electrical activity picked up by electrodes laid on the surface of the brain, beside a glove's readings of five fingers. Stanford's catalogue licenses the library under CC BY-SA 4.0: credit it, say what was changed, and share what is made from it under the same or a compatible licence. Its use statement also asks that the people recorded be protected from identification.

Changed here, in both studies that use it: only the first 362 seconds of one person's recording were used; band power of the brain signal and the glove and screen-cue histories were derived from them; forecasting models were fitted and their errors published as averages. The fitted weights, the results and the example worked with those weights are under CC BY-SA 4.0; the project's own code is CC0. The recordings stay with Stanford. The archive asks that an ethics statement go with publications that use the data: it is in the study's rights file. [Stanford Digital Repository](https://purl.stanford.edu/zk881ps0522) · [Library descriptor](https://doi.org/10.1038/s41562-019-0678-3) · [Original publication](https://doi.org/10.1371/journal.pcbi.1002655) · [Terms, credit and the ethics statement](../models/cortical-glove/RIGHTS.md) · [The same for the study of how much each finger moves](../models/finger-motion/RIGHTS.md)

### Treadmill walking recorded with optical markers (Reznick and colleagues)

E. Reznick, K. Embry, R. Neuman, E. Bolívar, N. Fey and R. Gregg recorded ten adults walking on a treadmill, tracked by cameras following markers on the body. The streaming release used here, with its data dictionary, is under CC0 1.0; the article that describes the recordings is under CC BY 4.0. Changed here: level walking at a nominal 0.8 m/s was selected and the stored knee angles were compared with the forecasts of the four-second knee model, unchanged. Only scores are published. [Data and licence](https://doi.org/10.6084/m9.figshare.14558181.v1) · [How they were recorded](https://doi.org/10.1038/s41597-021-01057-9) · [The test, its scores and its credits](../models/knee-stride/external-optical/)

## One more recording, behind the portable interface source

The source in [`interfaces/experimental/portable/`](../interfaces/experimental/portable/NOTICE.md) was written for one macaque reaching recording: *Nonhuman Primate Reaching with Multichannel Sensorimotor Cortex Electrophysiology*, by Joseph E. O'Doherty, Mariana M. B. Cardoso, Joseph G. Makin and Philip N. Sabes (Zenodo, version 2, 2020), under CC BY 4.0, as the Zenodo record states. No study on the studies page uses it. The NeuroTranslation paper's earlier studies (its section 4.8) used two recording days of it, and their aggregate scores are published with the papers ([`earlier-decoding.json`](../papers/current/results/earlier-decoding.json)). Nothing from that recording, and no model fitted to it, is published here.

[Zenodo record 3854034](https://zenodo.org/records/3854034) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Three more recordings, three simulators and a template brain, behind the papers' earlier studies

The NeuroTranslation paper's earlier studies, and the two simulated hands of the Brain2Body paper, used these as well. No study on the studies page uses them (the cortical-reach and contact-forecast studies read the same laboratory's area 2 recordings from their Dryad deposit, under CC0 1.0; see their sections), and nothing from them is published here except aggregate scores, in [the papers' result files](../papers/current/results/). The papers' notice gives each with what it was used for: [papers/current/NOTICE.md](../papers/current/NOTICE.md).

- *Attempted finger movements recorded from two participants* (Finger_RL), by Charles Guan, Tyson Aflalo, Kelly Kadlec and Jorge Gamez. [DANDI 000252, version 0.230408.2207](https://doi.org/10.48324/dandi.000252/0.230408.2207). CC BY 4.0, as the DANDI record states.
- Macaque reach-to-grasp recordings with muscle signals, recorded by Adam G. Rouse and Marc H. Schieber, whom the archive names as the data's authors, and used in the FALCON benchmark of Brianna M. Karpowicz, Joel Ye and colleagues. [DANDI 000941, version 0.241029.1405](https://doi.org/10.48324/dandi.000941/0.241029.1405); [benchmark paper](https://doi.org/10.52202/079017-2439). CC BY 4.0, as the DANDI record states.
- Touch-area (area 2) recordings with whole-arm movement, by Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller; the archive credits this release to Raeed Chowdhury and Lee Miller. [DANDI 000127, version 0.220113.0359](https://doi.org/10.48324/dandi.000127/0.220113.0359); [paper](https://doi.org/10.7554/eLife.48198). CC BY 4.0, as the DANDI record states.
- MuJoCo, the physics engine, by Emanuel Todorov, Tom Erez and Yuval Tassa ([paper](https://doi.org/10.1109/IROS.2012.6386109)); MyoSuite and MyoSim, the muscle-driven hand and arm models, by Vittorio Caggiano, Huawei Wang, Guillaume Durandau, Massimo Sartori and Vikash Kumar ([MyoSuite paper](https://proceedings.mlr.press/v168/caggiano22a.html), [MyoSim 0.2.3](https://github.com/MyoHub/myo_sim)); OpenSim, by Ajay Seth and colleagues ([paper](https://doi.org/10.1371/journal.pcbi.1006223)), with limblab's macaque arm model ([MIT](https://github.com/limblab/monkeyArmModel)). MuJoCo (version 3.14.0), MyoSuite, MyoSim (version 0.2.3) and OpenSim are under the Apache License 2.0, as their repositories state; nothing of theirs is redistributed here.
- The NIMH Macaque Template, version 2.0, with its CHARM atlas, which the NeuroTranslation paper's appendix B checks for surface faults. No licence is stated in the release or on AFNI's pages for it; AFNI asks that Jung and colleagues (2020), Seidlitz and colleagues (2018) and, for the atlas, Reveley and colleagues (2017) be cited. Nothing from it is published here. [Release](https://afni.nimh.nih.gov/pub/dist/atlases/macaque/nmt/)

## Fonts in the papers

The four PDFs embed Noto Sans and Noto Sans Mono, and the two NeuroTranslation editions Fira Math as well, all under the SIL Open Font License 1.1. The licence texts travel with the papers: [credits and font licences](../papers/current/NOTICE.md). The seven font files are in the papers' source download.

## Calibrated cortical transfer and knee turning moments

The five-person model groups contacts from the Stanford FingerFlex release by the source's anatomical labels. The source-derived model weights and comparative results carry CC BY-SA 4.0. The archive's required ethics statement appears in the model methods, the browser companion and the finger-cue research note. [Full attribution and licences](../models/finger-transfer/RIGHTS.md)

The Reznick optical kinematics and inverse-dynamics estimates used by the knee-moment study are CC0. The older shared checkpoint keeps its original source terms; training an additional readout does not change the original contributions. [Authors, source fields and units](../models/neurotranslate-0.0/load/SOURCE.md) · [Shared checkpoint licences](../models/neurotranslate-0.0/NOTICE.md)

### Overground walking on two force plates

Florent Moissenet and Céline Schreiber released the version 8 walking recordings under CC BY 4.0. NeuroTranslation selected slow overground trials with documented contacts, formed histories of marker positions and right-leg muscle voltage, and fitted and assessed predictors of the subsequent plate readings. Source-derived weights and results retain the applicable attribution conditions. The shared model also keeps the terms of its earlier training sources. [Dataset authors’ licence file](walking-force/DATA-LICENCE.txt) · [Dataset and version](https://doi.org/10.6084/m9.figshare.7734767.v8) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Study article](https://doi.org/10.1038/s41597-019-0124-4) · [Shared model credits](../models/neurotranslate-0.0/NOTICE.md)

The authors’ MATLAB exporter writes a GPL-3.0-or-later software notice into the original C3D metadata. The optional ezc3d and python-c3d libraries have MIT licences and can be installed separately to check decoded recordings. The downloads contain independently written readers, new model code and invented inputs. The project dedicates its own contributions to the extent of its rights under CC0. [Export code and notice](https://github.com/fmoissenet/CGA_Rehazenter_Toolbox/blob/e35dc90c1acd24da134897fd1b4241152cff6005/exportNormalisationValues.m) · [ezc3d](https://github.com/pyomeca/ezc3d) · [python-c3d](https://github.com/EmbodiedCognition/py-c3d) · [Walking study credits](walking-force/NOTICE.md)

### The six walking landmarks and the single-point forecast

Both studies use version 8 of the Rehazenter Adult Walking Dataset by Florent Moissenet and Céline Schreiber. The authors shared their recordings under CC BY 4.0. The six-point study selected slow overground walks, calculated changes in marker position and fitted models using movement and right-leg muscle activity. The single-point study fitted a movement rule at six sites and tested it at 46 others. Public examples are invented. The authors’ original licence accompanies the fitted weights, viewer and source downloads. [Original dataset and contributors](https://doi.org/10.6084/m9.figshare.7734767.v8) · [Source article](https://doi.org/10.1038/s41597-019-0124-4) · [Original licence file](walking-landmarks/DATA-LICENCE.txt) · [Viewer credits](walking-landmarks/NOTICE.md) · [Shared model credits](../models/neurotranslate-0.0/NOTICE.md)

### The right-arm cues and elbow forecast

Patrick Ofner, Andreas Schwarz, Joana Pereira and Gernot R. Müller-Putz released the EEG and right-arm movement recordings under CC BY 4.0. These studies selected participant S1’s first three movement-execution runs, summarized the instrument readings on their native sample grids and fitted new forecasts. The elbow study used two cues and added scalp or eye measurements. The three-sensor study used seven cues and mechanical measurements. The numerical results and fitted data-derived material retain the attribution requirement. The browser examples contain invented readings. [Original data](https://doi.org/10.5281/zenodo.834976) · [Acquisition paper](https://doi.org/10.1371/journal.pone.0182578) · [CC BY 4.0](elbow-cue/DATA-LICENCE.txt) · [Viewer credits](elbow-cue/NOTICE.md)

### Cued arm movements across people

Patrick Ofner, Andreas Schwarz, Joana Pereira and Gernot R. Müller-Putz released the 2017 recordings under CC BY 4.0. This study extracts early and later elbow, forearm and glove readings from motor-execution runs, fits multiple forecasts and compares them on other people. The released data-derived weights and numerical summaries retain that attribution. The examples users can edit are invented. [Original recordings](https://doi.org/10.5281/zenodo.834976) · [Acquisition paper](https://doi.org/10.1371/journal.pone.0182578) · [Reader credits](arm-transfer/NOTICE.md) · [CC BY 4.0](arm-transfer/CC-BY-4.0.txt)

### Early scalp and eye readings in arm forecasts

Patrick Ofner, Andreas Schwarz, Joana Pereira and Gernot R. Müller-Putz released the 2017 upper-limb recordings under CC BY 4.0. The study aligns scalp, eye and movement measurements to the visual cue, fits models and compares their errors. The released weights and summaries derived from the recordings retain that credit. The example inputs are invented. [Original recordings](https://doi.org/10.5281/zenodo.834976) · [Acquisition paper](https://doi.org/10.1371/journal.pone.0182578) · [Reader credits](scalp-forecast/NOTICE.md) · [CC BY 4.0](scalp-forecast/CC-BY-4.0.txt)

### Cervical surface voltage after a wrist stimulus

Nierula and colleagues released the simultaneous surface recordings in OpenNeuro ds004388 version 1.0.0 under CC0. The two fitted models, synthetic examples, summary errors and electrode diagrams accompany a secondary analysis. [Dataset and creators](https://doi.org/10.18112/openneuro.ds004388.v1.0.0) · [Recording methods](https://doi.org/10.1371/journal.pbio.3002828) · [Reader credits](cervical-forecast/NOTICE.md)

### Rotation of a back-mounted sensor during standing and walking

Desirée Irene Gracia Laso, Eduardo Iáñez, Mario Ortiz and José M. Azorín released the source recordings under Creative Commons Attribution 4.0. The model downloads contain derived weights, aggregate scores, code and invented inputs. The acquisition program retrieves the original recordings separately from the authors’ archive. [Experiment 2, version 2](https://doi.org/10.5281/zenodo.19065545) · [Recording methods](https://doi.org/10.1038/s41597-026-07592-7) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Ultrasound tracking of the tibialis anterior

Qiang Zhang, Noor Hakam, Oluwasegun Akinniyi, Ashwin Iyer, Xuefeng Bao and Nitin Sharma released the AnkleImage data under Creative Commons Attribution 4.0. These models use derived length and angle estimates from Task 3. Downloads contain original code, trained coefficients, aggregate errors and invented inputs. The source program retrieves the selected recordings from the authors’ deposit. The article has a separate licence. [Dataset](https://doi.org/10.6019/S-BIAD1482) · [Methods article](https://doi.org/10.1038/s41597-024-04285-x) · [Dataset licence](https://creativecommons.org/licenses/by/4.0/)

### Skin electrode and pedal recordings

Qiang Zhang, Noor Hakam, Oluwasegun Akinniyi, Ashwin Iyer, Xuefeng Bao and Nitin Sharma released the AnkleImage recordings under CC BY 4.0. This study selects two Task 1 settings, fits forecasts to earlier signals and reports aggregate errors. The reader uses invented example inputs. The illustrations were drawn for this study. The original methods article carries a separate licence. [AnkleImage dataset](https://doi.org/10.6019/S-BIAD1482) · [Original methods](https://doi.org/10.1038/s41597-024-04285-x) · [Data licence](https://creativecommons.org/licenses/by/4.0/)

### Heel movement and upward force during the same walk

Florent Moissenet and Céline Schreiber released version 8 of their multimodal gait dataset under CC BY 4.0. This study derives marker histories, muscle-voltage summaries, heel displacements and plate-load means, fits predictive models and reports aggregate errors. The interactive models use invented walking histories. The Interoceptomics companion separately identifies its recorded example. [Original data](https://doi.org/10.6084/m9.figshare.7734767.v8) · [Methods and supplement](https://doi.org/10.1038/s41597-019-0124-4) · [Data licence](https://creativecommons.org/licenses/by/4.0/)

### Walking to two instructions

Céline Schreiber and Florent Moissenet released the barefoot walking recordings under CC BY 4.0. This study takes the two trial instructions and the recorded skin-marker positions, derives pelvis and heel displacement, fits short-horizon forecasts and reports aggregate errors. Both interactive forecasters use invented movement. The Interoceptomics atlas credits the recorded examples it shows. [Original data](https://doi.org/10.6084/m9.figshare.7734767.v8) · [Methods](https://doi.org/10.1038/s41597-019-0124-4) · [Data licence](https://creativecommons.org/licenses/by/4.0/)

### Visual rotation during beam walking

Steven M. Peterson and Daniel P. Ferris published the Perturbed beam-walking task as OpenNeuro ds003739 version 1.0.3 under CC0 1.0. The model uses their marker and electrode measurements to forecast movement and reports aggregate errors. The controls in the two NeuroTranslation readers use invented events. The linked Interoceptomics atlas attributes its short measured example. [Dataset](https://doi.org/10.18112/openneuro.ds003739.v1.0.3) · [Acquisition and processing](https://doi.org/10.1016/j.dib.2021.107635) · [Original balance study](https://doi.org/10.1523/ENEURO.0207-18.2018) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

### Leg-muscle activity and sacrum motion

Steven M. Peterson and Daniel P. Ferris recorded the standing and walking visual rotations. Their Perturbed beam-walking task, OpenNeuro ds003739 version 1.0.3, is licensed CC0 1.0. Both NeuroTranslation readers start with invented histories. The study reports group results. The linked Interoceptomics atlas credits its two measured examples at the point of use. [Dataset](https://doi.org/10.18112/openneuro.ds003739.v1.0.3) · [Methods](https://doi.org/10.1016/j.dib.2021.107635) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

### Wrist and sacrum forecasts

Matthew D. Luciw, Ewa Jarocka and Benoni B. Edin recorded the grasp-and-lift trials. The released Figshare participant deposits carry CC0, and the associated data paper credits its data and scripts under CC BY 4.0. Steven M. Peterson and Daniel P. Ferris recorded the balance trials and released them on OpenNeuro under CC0. The reader supplies invented histories, fitted forecasts and grouped study results. The paper source includes its font licence. [Grasp and lift](https://doi.org/10.1038/sdata.2014.47) · [Figshare collection](https://doi.org/10.6084/m9.figshare.c.988376.v2) · [Balance release 1.0.3](https://doi.org/10.18112/openneuro.ds003739.v1.0.3) · [Balance methods](https://doi.org/10.1016/j.dib.2021.107635)

### Muscle spindle firing during a stretch

Kyle P. Blum and colleagues (Blum, Campbell, Horslen, Nardelli, Housley, Cope and Ting) recorded single sensory nerve fibres of rat muscle spindles for their 2020 eLife study of spindle firing and muscle mechanics, and dedicated the data to the public domain under CC0 1.0 on Dryad. The study reads nine of the healthy recordings, scores its forecasts of the next 20 ms of spikes on the three that passed its clock checks and reports grouped results. The reader replays one recorded trial (fibre aff015, trial 1) with its tendon force and the motor's position. [Dataset and licence](https://doi.org/10.5061/dryad.vdncjsxsw) · [Article](https://doi.org/10.7554/eLife.55177) · [Open archive mirror](https://zenodo.org/records/4315453) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

### Handle, arm and area 2 recordings during a push and a reach (the cortical-reach study)

Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller recorded a macaque's handle and arm movement and the activity of area 2 for their 2020 eLife study of how area 2 encodes the movement of the whole arm, and dedicated the data to the public domain under CC0 1.0 on Dryad. This is a different deposit from the DANDI release of the same laboratory's recordings that the papers use, above, which is under CC BY 4.0. The cortical-reach study reads one session, C_20170912_COactpas, forecasts the handle's next 100 ms from it with and without the 30 units that carry a positive sort code, and reports grouped results. The reader replays one recorded trial (original 499) with its handle positions, spike counts and two arm markers. [Dataset and licence](https://doi.org/10.5061/dryad.nk98sf7q7) · [Article](https://doi.org/10.7554/eLife.48198) · [Authors' analysis code](https://github.com/raeedcho/s1-kinematics) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

### Area 2 counts on two days (the contact-forecast study)

The same Dryad deposit as the cortical-reach study, by Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller, under CC0 1.0: the contact-forecast study reads animal C's sessions of 12 and 13 September 2017 (C_20170912_COactpas and C_20170913_COactpas), counts the events at the 26 contacts the two recordings share, fits its models on the first day and reports grouped results for the second. The reader holds selected recorded histories and the counts that followed. [Dataset and licence](https://doi.org/10.5061/dryad.nk98sf7q7) · [Article](https://doi.org/10.7554/eLife.48198) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

### A cylinder carried to nine targets (the target-reach study)

Tim Sziburis, Susanne Blex, Tobias Glasmachers and Ioannis Iossifidis created the Ruhr Hand Motion Catalog, released under CC BY 4.0. The reader uses selected optical marker coordinates and forecasts derived from those measurements. The project averaged markers, derived displacements, selected trial windows and fitted models. Source data, derived model parameters and source-derived figures carry CC BY attribution. Original project code and prose are CC0 1.0. The paper also reports aggregate findings from a separate Lowlands gesture analysis. The Lowlands recordings and fitted weights are held privately. [Data deposit](https://doi.org/10.17605/OSF.IO/J3QC8) · [Original experiment](https://doi.org/10.1038/s41597-025-05576-7) · [Reader attribution](target-reach/SOURCES.txt)

### The sensor on the cylinder (the cylinder-rotation study)

The inertial-forecast models and viewer use original cylinder-mounted sensor measurements from the Ruhr Hand Motion Catalog by Sziburis, Blex, Glasmachers and Iossifidis, licensed CC BY 4.0. We selected repeated tasks, formed time windows, fitted forecasting models and measured changes in the device’s estimated orientation. Source-derived arrays, weights and figures include attribution. Original project software and prose are CC0 1.0. The public paper contains only aggregate findings from the separate private gesture experiment. [Data source](https://doi.org/10.17605/OSF.IO/J3QC8) · [Study](https://doi.org/10.1038/s41597-025-05576-7)

### Improvised gestures for a robot (the gesture tests in the target-reach and cylinder-rotation papers)

Jan de Wit, Emiel Krahmer and Paul Vogt recorded the NEMO-Lowlands iconic gesture dataset: visitors to the NEMO science museum and the Lowlands music festival in the Netherlands played charades with a robot, showing without words an object named by a word and a picture, while a depth camera recorded their movement. The target-reach and cylinder-rotation papers each report a separate test on the Lowlands recordings: from the start of a gesture and the object asked for, a forecast of where the wrists go next, on first attempts in one paper and on attempts repeated after the robot guessed wrong in the other. Jan de Wit deposited the recordings on OSF as the NEMO/Lowlands silent gesture dataset, and the deposit states no licence. The authors' article, under CC BY 4.0, points to the deposit and states no terms for the data. With no licence to pass anything on, nothing from the recordings, no label for a person and no model fitted to them is published here: only the group results in the two papers. [Deposit](https://osf.io/r59hj/) · [Article](https://doi.org/10.3758/s13428-020-01487-0)

### A reach and the later spikes (the reach-feedback study)

Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller released the recordings under CC0 1.0. The reach-feedback reader uses selected windows from macaque C on 7 September 2017. The project dedicates its own software, fitted weights, figures and prose to CC0 1.0. The paper also reproduces the apparatus (Figure 2) and workspace layout (Figure 3A) drawn by Chowdhury, Glaser and Miller. Those illustrations retain their CC BY 4.0 licence. The paper and editable source identify the resizing and crop. The 3D paths are reconstructions of the marker positions in that recording. [Dataset](https://doi.org/10.5061/dryad.nk98sf7q7) · [Original study](https://doi.org/10.7554/eLife.48198)

### The reaching model one week later

The dated arm positions, cortical event counts and OpenSim muscle–tendon path estimates used here come from the CC0 recordings by Raeed H. Chowdhury, Joshua I. Glaser and Lee E. Miller. The project dedicates its original code, fitted parameters, text and newly drawn figures to CC0 1.0. Images reproduced from the original article retain the licences identified in the paper and its editable sources. [Recording archive](https://doi.org/10.5061/dryad.nk98sf7q7) · [Original study](https://doi.org/10.7554/eLife.48198)

### One person's wrists on two recording days (the two-wrist study)

Peterson, Singh, Dichter, Scheid, Rao and Brunton released AJILE12 under CC BY 4.0. The human-wrist study selected reach annotations, paired earlier camera and electrode measurements, fitted forecasting models and reports aggregate errors. The illustrated public reader uses independently generated example measurements and model parameters. Original project code, text and original demonstration materials are dedicated to CC0 1.0. Consult the accompanying notices for the source recording licence and any attributed items. [AJILE12 data](https://doi.org/10.48324/dandi.000055/0.220127.0436) · [Original study](https://doi.org/10.1038/s41597-022-01280-y) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Camera-based forecasts tested on another person

Both people’s wrist, elbow and shoulder tracks came from the same AJILE12 release. The paper reports aggregate errors across reaches. The software distributes invented tracks and fits trained on those invented tracks. The project’s original code and text use CC0. Peterson, Singh, Dichter, Scheid, Rao and Brunton released AJILE12 under CC BY 4.0. [Versioned data](https://doi.org/10.48324/dandi.000055/0.220127.0436) · [Original methods](https://doi.org/10.1038/s41597-022-01280-y) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

### Optical landmarks across body plans

The study uses SLEAP tracking examples, TRex locust tracking and the nematode recordings released by Javer and colleagues. The source kit identifies each recording, contributor and reuse licence, including the SLEAP licence and the CC BY sources. The reader opens with invented coordinates. [Recording credits](../models/first-use-body/SOURCES.md) · [Source selection and fetcher](../models/first-use-body/sources/)

### Sorted spikes during track running

Justin Shin and Shantanu Jadhav recorded hippocampal spikes for *Single Day W-Track Learning*. The benchmark derives millisecond bins and summary scores from sorted units in that release. The interactive example uses fictional spikes. [Dataset and rights notice](../models/next-neuron-prediction/NOTICE.md) · [Original release](https://doi.org/10.48324/dandi.000978/0.240511.0307)

### Shin muscle recordings and ankle load in Maribor

Nina Murks, Matej Kramberger, Leon Kutoš, Aleš Holobar, Matjaž Divjak, Ciaran McGeady and Dario Farina released the HybridNeuro recordings under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The benchmark uses selected muscle recordings and load-cell measurements and publishes aggregate errors. [Source recordings](https://hdl.handle.net/20.500.12556/DKUM-96398) · [Benchmark](../benchmarks/maribor-ankle-load/)

## Four more sources, behind the grip, force-sensor and reaching pages and the marker model

### HD-EMG Grip Force and Muscle Fatigue (the grip force timing page)

Huiming Pan, Dongxuan Li, Chen Chen and Peter B. Shull released *HD-EMG Grip Force and Muscle Fatigue: Raw and Processed Data* under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Their record asks users to credit the dataset authors and to cite the associated paper and the dataset. The page publishes forecast errors and replay cases derived from those recordings. [Source recordings](https://doi.org/10.5281/zenodo.23256169) · [Associated paper](https://doi.org/10.1109/TNSRE.2025.3541227) · [Page](grip-force-timing/)

### Support forces of a soft bending actuator (the force sensor recovery page)

Sagar Joshi and Jamie Paik released the dataset of *Multi-DoF Force Characterization of Soft Actuators* under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The page carries selected pressure and load-cell samples from 18 recordings, fitted coefficients and trial scores. [Source recordings](https://doi.org/10.5281/zenodo.3627901) · [Experiment](https://doi.org/10.1109/LRA.2019.2927936) · [Page](force-sensor-recovery/)

### Handle force and hand position during disturbed reaches (the reach disturbance page)

Hari Teja Kalidindi and Frédéric Crevecoeur released the code and data of *Task dependent coarticulation of motor sequences* under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The page replays forecasts made from the recorded sequences in that release, as averages over groups of trials. [Original study](https://doi.org/10.7554/eLife.96854) · [Code and data](https://doi.org/10.6084/m9.figshare.24282418.v1) · [Page](reach-disturbance/)

### RoboMoCap body-marker recordings (the marker geometry model)

Mayur Deshmukh, Aaron Tung, Junyi Li, Nikash Bhardwaj, Ademi Adeniji, Vincent Liu, Michael Cho and Jiafei Duan released RoboMoCap under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The model folder carries code, fitted settings and an invented example. The publisher provides the original recordings separately. [Source paper](https://arxiv.org/abs/2611.10994) · [Dataset and licence](https://huggingface.co/datasets/BitRobot/robomocap/tree/20adb80c474c163fe451b5c4f994b665b3234024) · [Model](../models/marker-geometry/)

## Three more sources, behind the running pages and the auditory transfer test

### Bath running recordings (the running pace, incline and stride pages)

Josh Carter, Xi Chen, Dario Cazzola, Grant Trewartha and Ezio Preatoni released *Full Body Kinematics and Ground Reaction Forces of Fifty Heterogeneous Runners Completing Treadmill Running at Various Speeds and Gradients*, version 1, in the University of Bath Research Data Archive under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The archive asks users to cite the dataset as Carter, Chen, Cazzola, Trewartha and Preatoni (2024). The three pages take pelvis-marker heights from the first seconds of selected treadmill runs, forecast them 100 milliseconds ahead and publish aggregate errors. [Source recordings](https://doi.org/10.15125/BATH-01341) · [Published protocol](https://doi.org/10.7717/peerj.17896) · [Pace page](joint-alpha/missing-pelvis-markers/running-pace/) · [Incline page](joint-alpha/missing-pelvis-markers/running-incline/) · [Stride page](joint-alpha/missing-pelvis-markers/running-stride/)

### Fukuchi running recordings (the running transfer, front gap and stride pages)

Reginaldo Fukuchi, Claudiane Fukuchi and Marcos Duarte released *A public data set of running biomechanics and the effects of running speed on lower extremity kinematics and kinetics* on figshare under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Version 1 names the second author Claudiane Arakaki Fukuchi. Its figshare record gives the citation Fukuchi, Fukuchi and Duarte (2017). The running transfer page scores forecasts on version 1 and the front gap page on version 5. The stride page learned its correction from version 1, and the Kuopio jogging and Melbourne walking pages apply a correction learned from these recordings. The pages publish aggregate errors. [Version 1](https://doi.org/10.6084/m9.figshare.4543435.v1) · [Version 5](https://doi.org/10.6084/m9.figshare.4543435.v5) · [Study article](https://doi.org/10.7717/peerj.3298) · [Transfer page](joint-alpha/missing-pelvis-markers/running-transfer/) · [Front gap page](joint-alpha/missing-pelvis-markers/stride-front-gap/)

### Gerbil auditory nerve recordings (the touch transfer page)

Amarins N. Heeringa released *Single-unit auditory nerve fibre responses of young-adult and aging gerbils* on Dryad and, converted to NWB files, on the DANDI Archive, under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The Dryad record gives the citation Heeringa (2025), and the DANDI record Heeringa (2024), version 0.241205.0959. The touch transfer page forecasts spike counts in 19 of the recorded gerbils and publishes aggregate losses. [Dryad deposit](https://doi.org/10.5061/dryad.qv9s4mwn4) · [DANDI version](https://doi.org/10.48324/dandi.001262/0.241205.0959) · [Data descriptor](https://doi.org/10.1038/s41597-024-03259-3) · [Page](touch-feedback/transfer/#auditory-transfer)

## Four more sources, behind the wrist, rotated-frame reach, membrane, heel and outdoor insole pages

### Reach-to-grasp recordings (the wrist forecast and rotated-frame reach pages)

Mariusz P. Furmanek, Madhur Mangalam, Mathew Yarossi, Kyle Lockwood and Eugene Tunik released *A kinematic and EMG dataset of online adjustment of reach-to-grasp movements to visual perturbations*, version 2, on Figshare under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The wrist forecast page fits its forecasts to planar wrist coordinates from the distance-perturbation recordings and publishes fitted coefficients and aggregate tables; its illustrated paths are invented. The rotated-frame reach page publishes aggregate errors from the same recordings. [Version 2](https://doi.org/10.6084/m9.figshare.13377506.v2) · [Data descriptor](https://doi.org/10.1038/s41597-021-01107-2) · [Wrist forecast page](wrist-range/credits.html) · [Rotated-frame reach page](area2-handle-dynamics/frames/credits.html)

### Silicone membrane forces and their simulation (the membrane force page)

Gregory M. Campbell, Gentian Muhaxheri, Leonardo Ferreira Guilhoto, Christian D. Santangelo, Paris Perdikaris, James Pikul and Mark Yim measured the membrane forces and supplied the simulation for *Active Learning Design: Modeling Force Output for Axisymmetric Soft Pneumatic Actuators*. Their Dryad measurements, version 7, are under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Their compact characterization and simulated force arrays in the SPA_Design repository, at commit 46cbdb0, are under the MIT licence, copyright 2025 Gregory M. Campbell and Leonardo Ferreira Guilhoto; the page's folder keeps that notice in AUTHORS-MIT-LICENSE.txt. The page carries the retained force readings, the simulation interpolated to the recorded states and fitted coefficients, with its own drawing made from the design dimensions. [Dryad measurements](https://doi.org/10.5061/dryad.jsxksn0mt) · [Code and compact files](https://github.com/gmcampbell/SPA_Design/tree/46cbdb0bfc33fc95aeff633f1d3ac36f57d8fc69) · [Published study](https://doi.org/10.1109/LRA.2025.3605089) · [Page](membrane-force/)

### Heel motion on a treadmill of adjustable stiffness (the heel forecast page)

Charikleia Angelidou, Vaughn Chambers, Bradley Hobbs, Chrysostomos Karakasis and Panagiotis Artemiadis released their optical walking recordings, version 1, on Figshare under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The page adapts selected gait cycles: it keeps the heel marker positions, expresses time relative to each cycle and averages the three markers on each belt to obtain its height. It publishes fitted weights and development scores. [Source recordings](https://doi.org/10.6084/m9.figshare.27180288.v1) · [Study methods](https://doi.org/10.1038/s41597-025-04433-x) · [Page](heel-forecast/)

### NEWBEE outdoor walking insoles (the outdoor insole pressure page)

Viktor Losing and Martina Hasenjäger released the NEWBEE recordings, version 1, on Figshare under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The page shows the first minute of one outdoor walk, as the authors aligned it after recording; the benchmark publishes recorded excerpts, forecast errors and the tested weights. [Source recordings](https://doi.org/10.6084/m9.figshare.19834324.v1) · [Original study](https://doi.org/10.1038/s41597-022-01580-3) · [Page](outdoor-insole-pressure/) · [Benchmark](../benchmarks/outdoor-insole-pressure/)

## One published model, behind the grip force timing page

### Qwen4-35B-A3B (the grip force timing page)

Qwen published the Qwen4-35B-A3B model under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). The licence file names Alibaba Cloud as the copyright holder. The model card invites a citation: Qwen Team, *Qwen4-35B-A3B*, December 2026. The page used the model's original weights without training them and fitted two small readouts to force recordings, one on the first two layers and one on all 40. This repository holds none of the model's weights. [Model and licence](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Page](grip-force-timing/)
