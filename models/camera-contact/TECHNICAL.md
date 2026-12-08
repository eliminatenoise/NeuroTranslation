# Technical

## Run a recorded forecast

The complete ZIP includes frozen DINOv2-Small weights, feature projections, the temporal checkpoint, linear controls and sample input. Git source users can fetch the same image weights with --fetch-vision. This CPU build was tested with Python 3.13.15. Compatible packages require Python 3.12 or later.

On Linux or Windows with Python 3.13, first install the CPU build with the command below. On a Mac with Apple silicon and macOS 14 or later, the same index provides a native wheel. Then install the remaining requirements and run the example. Windows can use py -3.13 in place of python. The recorded viewer also opens on computers without a compatible training wheel.

~~~sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.14.1
~~~

~~~sh
python -m pip install -r requirements.txt
python predict.py --file example.npz --source gala --side right --mode rgb
~~~

## Refit the model

The numerical training ZIP contains fitting and development data. The command verifies its fingerprint, selects the number of passes using development recordings and writes the new weights to the chosen working directory. The next command runs that fit’s attention prediction. The shipped blend is specific to its released weights. Keep each fit in a separate folder.

~~~sh
python train.py --fetch --work training-run --variant dino-low --threads 2
python predict.py --fit-dir training-run/model/fits/dino-low --file example.npz --source gala --mode rgb
~~~

For a local training ZIP, replace --fetch with --data PATH/NeuroTranslate-Camera-Contact-Training.zip. [Input columns](INPUTS.md) and the [machine-readable schema](input-columns.json) give the original feature, units and missing-data convention for every slot.

## Signal and controls

Select a source recording, hand and issue time. The displayed outputs were issued at 10 Hz sensor sampling and 500 ms issue spacing from nine elapsed samples. The viewer shows the +300 ms mean-hand-touch forecast. Galafinger reports mean local normal force across five fingertips (N). OpenGraph reports mean readings from 80 tactile cells per hand (source units). The literal hold uses the last observed touch. Selection seeks to the issue frame. Galafinger estimates 100–200 ms video-to-sensor alignment uncertainty. The estimated result and its independent later reference are presented separately.

C → Follow an image point uses an existing camera stream or local clip. F accepts “follow an image point” and “replay my point trace”. Click the image, or use arrows then Enter. Image pyramids, normalized patch correlation, an ambiguity check and a reverse match control return eligibility. Tracking ends on a failed match, a seek, a discontinuity or a source change. Displacement is measured in the displayed image plane.

## Optical tracking

In 64 HOT3D clips the source hand mechanism and camera calibration provided starting positions and later reference projections. The profile was selected on three people and tested on ten others. At 400 ms, 1,690 of 3,314 eligible points returned. Counting losses at the last accepted location, mean error was 27.43 pixels versus 41.14 for initial-position hold on a 640-pixel long edge. The paired reduction was 13.72 pixels (95% participant interval 11.11–16.12), with lower error for every held participant. Mean error on returned points alone was 7.19 pixels. The test had reference-supplied starts and used intervening images.

Projected index-angle error across the scorable triples increased to 34.61° from 14.77° with initial-angle hold. A separate gloved-video test of the ordinary hand detector returned only two observations across 12,314 sampled frames, yielding zero eligible force forecasts in 6,442 scheduled hand histories.

## Model, splits and transfer

A fixed DINOv2-Small encoder supplies a global image descriptor and two lateral descriptors from images resized from 96 pixels wide by 54 high to 126 wide by 70 high. Fitting-only linear projections reduce the features. A 95,572-parameter recurrent predictor initialized from the physical-grasp encoder uses two passes through two attention blocks and autoregressive readouts at 100/300/600 ms. Controls include raw hold or fitting median, damped change and regularized linear regression. Development data select the mixture separately by source, input set, horizon and target group.

Source sets contain 72 OpenGraph episodes (two recording dates), 37 Galafinger episodes (one operator), and 199 PsiBot SynData clips (eight tasks). SynData’s 256 tactile channels have no verified per-digit force calibration. Of 54,302 hand frames, 49,243 had qualifying tactile readings, 4,498 belonged to omitted chunks and 561 had no elapsed nonfill value in their stored clip/chunk. Evaluation averages hands, episodes within task and tasks. Development scoring pools eligible hand-times within a clip. Date and task splits do not identify held people.

At +300 ms, OpenGraph RGB versus fitting median scored 42.62/114.11 on five same-date reserved episodes and 108.88/131.20 on all 44 next-date episodes. A fitting side-specific median scored 115.21 on the new date. Touch hold and full fusion scored 28.04/35.29. On newly held Galafinger tasks RGB/median was 0.561/0.472 N. On two held SynData tasks RGB/median was 3.818/4.821 source units. Touch hold scored 0.595.

External EgoPressure evaluation was restricted to the frozen Galafinger RGB score. The independent event was total measured pad force ≥1 N at +300 ms. Of 2,550 issues in 126 trials from 21 participants, 2,479 had a reference and 719 met the threshold. After calculating AUC within each of the 84 mixed-class trials and averaging by hand and participant, the model scored 0.539 (95% person interval 0.510–0.569) against 0.652 for lower image motion. The paired difference was −0.114 (−0.165 to −0.052). Pooling trials within hand before scoring gave AUC 0.530/0.548. A rank comparison provides no personal force calibration.

## 3D mechanism

Each digital ITW hand has 30 revolute and five fixed joints. The viewer applies the source wrist poses and ordered joint coordinates for 40 consecutive 10 Hz frames. Meshes were simplified from the publisher’s CAD and the compact asset quantizes surface positions. All ten terminal fingertip coordinates were checked against the published retargeted arrays. This tests agreement within a digital mechanism. Biological joint movement and muscle tension would each need a separate measurement.

[Open the study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/camera-contact/) · [Sources and licences](NOTICE.md)
