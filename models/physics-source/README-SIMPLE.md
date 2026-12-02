# Physics-source step S0: result (NO-GO for protocol version 1)

Simple edition · [Technical edition](README.md) · [Protocol](PROTOCOL.md) · [Protocol, Simple edition](PROTOCOL-SIMPLE.md) · [Outcome record](s0/S0-OUTCOME.json) · [Lead's decisions](s0/LEAD-DECISIONS.md) · [Lead's decisions, Simple edition](s0/LEAD-DECISIONS-SIMPLE.md)

This page gives the result of step S0. S0 is the first step of a test plan called the physics-source protocol, version 1. The result is NO-GO. A NO-GO means that the step did not meet a rule that was fixed before the work began. The work then stops and the later steps are not carried out. The lead of the track, who is responsible for this line of work, closed the step on 1 December 2026 with decision 12.

Step S0 was a feasibility step: it checked whether the planned test could be done at all. Its rule asked for at least 128 simulated bodies whose walks pass a fixed set of realism checks, all made by one method. The best method gave 11 such bodies out of 600. It gave 8 when two identical walks of one body are counted as one. Steps S1 to S6 were not started. No forecast model was trained on simulated walks. A group of measured people is set aside for the final test, and this track opened no byte of that group's files.

Three points apply to the whole page.

- Every walk value on this page is simulated. A program computes a simulated walk from a model of a body in a physics engine. It is not a measurement of a person.
- The limits that a simulated walk had to meet come from two places. Some are computed from recordings of 18 people whose data the project already uses for training, called the training people. The others are fixed values written in the protocol. This page reports no finding about measured people.
- Every number is copied from a record file, and each group of numbers names its file. Where this page and a record disagree, the record governs. The records are in the folder [`s0/`](s0/). The file [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json) gathers the outcome, names the record behind each number and gives the sha256 of each record. A sha256 is a checksum: a short code computed from a file. It changes if the file changes, so it shows that a file is still the one that was recorded.

The 18 training people are healthy adults from one public collection of recordings, called a cohort. The article that describes it is Van Criekinge T. et al., Scientific Data 10, 852 (2023), doi `10.1038/s41597-023-02767-y`, under the licence CC BY 4.0. The data are at figshare, doi `10.6084/m9.figshare.24192480.v1`, under the licence CC0 1.0 ([`PROTOCOL.md`](PROTOCOL.md), section 5.1).

The G4 walks were computed with the physics engine MuJoCo 3.17.0. The protocol fixes the software for the methods G4 and G1 as MuJoCo 3.17.0, MyoSuite 3.1.0 and myo_sim 0.2.5 (section 7.1). The file [`s0/env/freeze-B.txt`](s0/env/freeze-B.txt) lists the packages. Clock times on this page are in UTC, the world's reference time.

## 1. What the track set out to test

The project trains models of movement on recordings. It has three kinds of recordings: recordings of nerve-cell activity (neural recordings), recordings of muscle activity, and recordings of how bodies move (measured motion). The muscle recordings are surface EMG. That is the electrical activity of a muscle, picked up by sensors on the skin. EMG is not a recording from a nerve.

The project plans physics simulation as a fourth source of training data. In a physics simulation a program holds a model of a body with bones, joints and muscles. Such a model is called a musculoskeletal model. A physics engine is a program that applies the laws of mechanics in small time steps. It works out how the body moves and which forces act on it, including the force between the feet and the floor.

Protocol version 1 asks whether walking simulated with musculoskeletal models, over many simulated bodies, lowers the error of a walking-force forecast for measured people who were never used before ([`PROTOCOL.md`](PROTOCOL.md), section 1).

The forecast concerns a force plate. A force plate is a plate in the floor that measures the force of a foot stepping on it. The model forecasts the next 100 milliseconds (one tenth of a second) on one plate. It forecasts two things. The first is the impulse, which is the force added up over that time. The second is whether a new load starts on a plate that carried no load, that is, whether a foot newly steps on it.

The protocol compares two models. One is trained on measured walks only. The other is the same model trained with simulated walks added. Both get the same number of training updates, the steps in which a model is adjusted. Both also get the same number of tuned configurations, the variants of the settings that are tried.

Step S0 did not reach this question. It tested a precondition, something that has to hold first: whether a generator can supply enough simulated walks that pass a realism gate. Section 2 explains these words.

## 2. Step S0 was a go/no-go fixed in advance

A go/no-go is a rule written before the work is done. It says which result lets the work continue (go) and which result stops it (no-go). The rule is written first so that it cannot be fitted to the results afterwards.

Words used in the rule:

- **Generator.** A method that produces simulated walks. Three generators count toward the rule: G4, G1 and G1-cal. Section 3 describes each.
- **Body.** One simulated body. The protocol has a table of 1,024 simulated bodies ([`ALLOCATION.json`](ALLOCATION.json)). The bodies differ in ten properties, called factors:
  - stature (standing height);
  - body mass index (body mass in relation to height);
  - the ratio of thigh length to shank (lower leg) length;
  - foot length;
  - pelvis width;
  - muscle strength;
  - the greatest speed at which a muscle can shorten (maximum shortening velocity);
  - how quickly the contact between foot and floor responds (the contact time constant);
  - the friction between foot and floor;
  - a factor that sets the walking speed.
- **Walk.** G4 uses the bodies named B0000 to B0599. Each body walks three times, for 12 seconds each time.
- **Realism gate.** A fixed set of checks that a simulated walk must pass before it may be used for training. Each check is called a criterion. Section 3.2 lists the criteria for one walk.
- **Judge.** The program that applies the gate to a walk.

The rule is in [`PROTOCOL.md`](PROTOCOL.md), section 7.7, and in the gate file [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), field `go_no_go`. It has four parts.

1. A walk passes if it meets every per-walk criterion of the realism gate. The criteria are computed over the steady part of the walk, from 2 seconds to its end. The first 2 seconds are left out. If a walk ends at or before 3 seconds, the judge computes no steady-part number and counts every criterion as failed.
2. A body passes if at least 2 of its 3 walks pass.
3. A generator passes if it has at least 128 passing bodies and two more conditions hold. First, the passing walks of those bodies, taken together, must meet the corpus criteria. A corpus is a collection of data used for training, and section 3.1 gives these criteria. Second, the passing bodies must be spread over the table: for each of the ten factors they must cover at least 80% of the range.
4. If neither G4 nor G1 passes, G1-cal is tried once. If it also fails, the work stops, the test group stays sealed (unopened) and the negative result is published. This page is that negative result.

Coverage is worked out as follows. Each factor has a range in the table. A body's place in that range is given as a number from 0 (the low end) to 1 (the high end), called its unit coordinate. The coverage of a factor is the largest unit coordinate among the passing bodies minus the smallest. For body mass index the unit coordinate uses the value that was drawn for the body before its body mass was clipped, that is, held within fixed bounds.

The gate file was frozen on 27 November 2026 at 14:56 UTC. Frozen means written once and not changed afterwards. Its sha256 begins `89c9e3e8`. No G4 walk had been judged at that time. The only G4 walks that existed were trials of the controller on the nominal body. The nominal body is the standard body of the model, before it is scaled to a body of the table. In all of these trials the body fell within 2.02 seconds, and none was judged.

The limits of the gate come from two sources. The stance-time limits and the corpus limits are computed from recordings: from force plates 1 and 2 in the 54 walks of the 18 training people. Each of these limits is then widened by 10%. The other limits are fixed values of protocol section 7.7.

The judge is the program [`s0/gate_apply_p12.py`](s0/gate_apply_p12.py). It applies the per-walk function of [`s0/gate_apply.py`](s0/gate_apply.py) with the limits for plates 1 and 2.

## 3. The outcome is NO-GO

No generator reached 128 passing bodies.

| Generator | What it is | Passing bodies (simulated) | Needed |
| --- | --- | --- | --- |
| G4 | A simulated body follows a reference walk, built from a recorded walk of a training person, with its own simulated muscles | 11 of 600; 8 if a repeated reference is counted once | 128 |
| G1 | A simulated body is driven by reflex rules (the Song-Geyer reflex controller), and a search looks for settings with which it walks | 0: the nominal body never walked for 12 seconds | 128 |
| G1-cal | G1 with the gate's targets added to what the search aims for; one try | 0: the nominal body never walked for 12 seconds | 128 |

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `outcome`; [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `decision`; [`s0/GENERATORS-PASSED.json`](s0/GENERATORS-PASSED.json).

### 3.1 G4: one table run

G4 starts from a recorded walk of a training person. The recording is turned into a reference walk: the joint movements that the simulated body is to follow. The simulated body follows the reference with its own simulated muscles. A part of the program called the controller decides, every 10 milliseconds, how strongly each of the 80 leg muscles is switched on. The simulated body differs from the recorded person, so the result is a new simulated walk of a simulated body.

A table run is a run on the bodies that count toward the rule. G4 had one table run: bodies B0000 to B0599 with one fixed group of controller settings, named B52. That is 600 bodies and 1,800 walks of 12 seconds. The computing took 5.71 core-hours. One core-hour is one processor core working for one hour.

G4 had a time allowance of 48 hours, called its time box. The time box began on 27 November 2026 at about 13:49 UTC. The last walk of the table run finished on 28 November 2026 at 00:41 UTC, 10.88 hours into the time box.

The results, all simulated:

- 1,089 of the 1,800 walks lasted the full 12 seconds. The other 711 ended earlier, and they fail the no-fall criterion.
- 97 walks passed every per-walk criterion.
- 516 bodies had no passing walk, 73 had one, 9 had two and 2 had three. A body needs two passing walks, so 9 + 2 = 11 bodies pass by the protocol's rule.
- The second count is 8. The protocol assigns a reference walk to each walk by a hash rule, a fixed mechanical rule that nobody can steer. In 33 of the 600 bodies this rule gave the same reference walk to two of the body's three walks. The controller is deterministic: the same inputs always give the same result. Such a pair is therefore one walk counted twice. Three bodies (B0110, B0118 and B0230) pass only through such a pair. With the pair counted once, 8 bodies pass.
- The 97 passing walks use reference walks of 13 of the 18 training people.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json); [`s0/BODY-PASS-REGISTER.json`](s0/BODY-PASS-REGISTER.json) for the repeated references; [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `g4` and `time_box`.

**Coverage.** The rule asks that the passing bodies cover at least 80% (0.80) of the range of every factor. A value of 0.561 for stature means that the 11 passing bodies span 0.561 of the range of statures in the table. The 11 passing bodies reach 0.80 for 5 of the 10 factors. The rule needs all 10.

| Factor | Share of the range covered | At least 0.80 |
| --- | --- | --- |
| Stature (standing height) | 0.561 | no |
| Body mass index | 0.933 | yes |
| Thigh-to-shank ratio | 0.869 | yes |
| Foot length | 0.852 | yes |
| Pelvis width | 0.887 | yes |
| Muscle strength | 0.729 | no |
| Maximum shortening velocity | 0.971 | yes |
| Contact time constant | 0.713 | no |
| Friction | 0.656 | no |
| Speed factor | 0.753 | no |

Record: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `coverage`.

**Corpus criteria.** These two criteria look at the passing walks of the 11 passing bodies taken together. The forecast model sees its data as rows. One row, called an issue row, is one moment at which a forecast is issued, on one force plate. To get such rows from a simulated walk, the judge passes the walk over the plates of a simulated laboratory. One such pass is called a traversal. The criteria use the rows of plates 1 and 2: 4,022 simulated rows in 49 traversals.

The first criterion is called the joint box. It uses the loaded rows, which are the rows in which the mean force over the last 200 milliseconds is at least 20 newtons. Each row has three force features, each given in relation to body weight. The first is the mean force over the last 200 milliseconds. The second is the largest of the 20-millisecond force means in that time (the largest 20 ms bin). The third is the impulse over the next 100 milliseconds. For each feature the gate holds a range taken from the training people's rows. The range runs from the 5th to the 95th percentile and is widened by 10%. The 5th percentile is the value below which 5% of the rows lie. At least half (0.50) of the loaded simulated rows must lie inside all three ranges at once. The simulated share was 0.886, so the joint-box criterion is met.

The second criterion counts onsets. An onset is a new load starting on a plate that carried none: a foot newly steps on the plate. The criterion takes the mean number of onsets per traversal. It is met on plate 1 and not on plate 2. For plate 2 the simulated value was 1.102, which is 54 onsets in 49 traversals, against a largest allowed value of 1.1.

| Corpus criterion | Limit | Simulated value | Met |
| --- | --- | --- | --- |
| Joint box: share of loaded rows inside all three training-people ranges at once | at least 0.50 | 0.886 | yes |
| New-load onsets per traversal, plate 1 | 0.0 to 1.1 | 0.939 | yes |
| New-load onsets per traversal, plate 2 | 0.6 to 1.1 | 1.102 (54 onsets in 49 traversals) | no |

The record also gives the same quantities over all 97 passing walks, including the passing walks of bodies that did not pass. This is a report and enters no rule: 16,725 rows in 207 traversals, a joint-box share of 0.866, and 1.116 onsets per traversal on each of plates 1 and 2.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `corpus_over_passing_walks_of_passing_bodies` and `corpus_over_all_passing_walks_reported_only`; the limits are in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_generator`. The count of 54 onsets is the reviewer's figure, quoted in `S0-OUTCOME.json`; the result record holds the rate and the 49 traversals.

### 3.2 The criteria that G4 walks failed

Words used in this section:

- **BW** is body weight: body mass multiplied by 9.81 m/s². Forces are given as a share of body weight so that light and heavy bodies can be compared.
- A foot is **loaded** when it carries 20 newtons or more. The newton is the unit of force.
- A **stance** is one complete period in which one foot is loaded, inside the steady part of the walk. In plain words, it is one period in which the foot is on the floor.
- The **stance peak** is the largest force a foot carries during one stance.
- **Cadence** is the number of complete stances per minute, which is the number of steps per minute.
- A **stride** is two steps, one with each foot. **Double support** is the share of a stride in which both feet are loaded.
- **Flight** means that both feet are unloaded at the same moment.
- The **median** is the middle value: half of the values lie below it and half above. The **99th percentile** is the value below which 99% of the values lie, so it describes the highest stance peaks of a walk.
- The **residual** is a force and a turning force applied to the pelvis from outside, which no muscle produces. It helps the simulated body keep its balance, as a steadying hand would. Section 5 says more about it.
- **RMS** (root mean square) is a kind of average that gives large values more weight.
- **Momentum closure** is a check on the bookkeeping of the physics. Over a stretch of time, the upward force from the floor and the residual must balance body weight and the change in the body's vertical momentum.

The table lists every per-walk criterion of the gate. The medians are taken over the 1,089 walks that lasted 12 seconds. The two columns on the right count the walks that failed each criterion. A walk can fail several criteria.

| Criterion | Limit | Simulated median over lasting walks | Lasting walks failing (of 1,089) | All walks failing (of 1,800) |
| --- | --- | --- | --- | --- |
| Stance peak force | the walk's median stance peak between 1.00 and 1.30 BW, and the 99th percentile of its stance peaks at most 1.50 BW | median 1.284 BW; 99th percentile 1.889 BW | 871 | 1,582 |
| Stance time | the walk's median stance time, and at least 90% of its stances, between 0.3229 and 0.8307 seconds | no committed record gives it | 743 | 1,454 |
| Cadence | 90 to 140 steps per minute | 126.0 steps per minute | 460 | 1,166 |
| Double support | the median over the strides between 0.15 and 0.30 of the stride | 0.255 | 251 | 804 |
| Flight | both feet under 20 newtons in fewer than 0.5% of the samples | no committed record gives it | 76 | 759 |
| Speed | mean forward speed between 0.90 and 1.75 m/s | 1.100 m/s | 35 | 590 |
| No fall | a steady part of at least 8 seconds, the pelvis above 0.6 times its standing height, and no contact with the floor other than by the feet | does not apply | 0 | 711 |
| Momentum closure | the mismatch of the vertical impulse under 0.5% of body weight × duration, over the steady part and over the whole walk | no committed record gives it | 0 | 302 |
| Tracking residual | the RMS of the residual force at most 0.05 BW | 0.0458 BW | 0 | 302 |

The 302 failures of momentum closure and of the tracking residual do not mean that a computed value was out of range. They come from the rule for short walks: a walk that ended at or before 3 seconds fails every criterion. The failure register shows this for 300 of the 302 walks, which ended between 0.91 and 2.99 seconds. The other 2 walks belong to passing bodies, and no committed record gives their end times.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `failed_criteria_counts_over_all_walks`, `failed_criteria_counts_over_walks_lasting_12_s`, `medians_over_walks_lasting_12_s` and `failure_register`; the limits are in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_walk`.

Stance peak force fails most often. The simulated stance peaks are higher than the gate allows. Two figures show this. Each walk has a 99th percentile of its stance peaks, and the gate allows at most 1.50 BW. Over the lasting walks, the 25th percentile of this value is 1.543 BW: a quarter of the walks lie below 1.543 BW and three quarters lie above it. So more than three quarters of the lasting walks exceed the limit. Each walk also has a median stance peak, and the gate allows at most 1.30 BW. Over the lasting walks, the 75th percentile of this value is 1.446 BW, so a quarter of the walks lie above 1.446 BW. Of the lasting walks that fail exactly one criterion, 204 fail peak force, 50 stance time, 14 double support and 1 cadence.

Stance time fails second most often. No committed record holds the median stance time of the table run. The nearest record is a run of the same controller with the same setting on 64 other bodies of the table, kept for development. There the simulated median over 116 lasting walks is 0.6215 seconds, which is inside the limits ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), run `C01-b52-dev64-baseline`). The criterion also requires that at least 90% of a walk's stances lie inside the limits. The records do not say which part of the criterion failed.

Two further readings of the diagnostics follow. They are arithmetic on the recorded failures, not gate results.

- With the peak-force criterion left out, 60 bodies would have two walks that fail nothing else. With stance time left out as well, 148 would. The rule needs 128 with every criterion kept.
- Fewer walks last at a higher speed factor. In the lowest third of the speed-factor range 80.2% of the walks last 12 seconds, in the middle third 62.7% and in the highest third 38.7%. Fewer walks last for taller bodies too. By thirds of the stature range, from shortest to tallest, 68.3%, 60.5% and 52.7% of the walks last, and the passing bodies number 10, 1 and 0.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator.G4.diagnostics`; [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `only_failed_criterion_counts`.

### 3.3 G1 and the one G1-cal try

G1 does not follow a reference walk. It uses a published controller, the Song-Geyer reflex controller, in which each muscle is driven by reflex rules that respond to signals from the simulated body. The controller has 46 numbers, called gains, that set the strength of the reflexes. A search method called CMA-ES, a kind of evolution-strategy search, tries groups of gain sets, keeps the better ones and varies them. One simulated trial of one gain set is called a rollout.

G1 never walked the nominal body for 12 seconds. The longest the body stayed up was 3.1 seconds when the search reached its cap of 6,000 rollouts, and 4.18 seconds at 16 times the cap. Nine walks were judged and none passed: all nine fail the no-fall criterion. These nine were judged with the earlier gate file for plates 1 to 4; the no-fall criterion does not depend on the plates. The bodies of the table are meant to start from the gains of the nearest solved body, a body that already walks. No body was solved, so no table body was run. G1 used 3.84 core-hours.

G1-cal is the protocol's last resort: the same search, with the gate's targets added to what the search aims for. It was tried once, with 6,000 rollouts on the nominal body. The plan record for this try was written while the G4 table run was still going, and it allowed the try only if G4 did not meet its rules. The best rollout lasted 3.83 seconds. It fails seven criteria: no fall, speed, cadence, peak force, stance time, double support and flight. No table body was run.

The score that a search tries to raise is called its objective. The objective of this try was length-first, which means that the length of a rollout decides before anything else. Written out, it was J = t + 0.009 s × Q. Here t is the time the rollout lasted, which is a multiple of the 10-millisecond control step. Q is a number between 0 and 1 that scores speed, effort and the gate's targets for peak force, stance time and double support. The second term is at most 0.009 seconds, which is less than one control step. A longer rollout therefore always scores higher. The gate's targets rank only rollouts of equal length, in particular those that last 12 seconds. No rollout lasted 12 seconds.

An earlier G1-cal run had been made before G4 was judged. Its objective could reward falling early. Its best rollout lasted 0.99 seconds. By lead decision 2 this run is reported and is not counted as the one try.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator`; [`s0/G1CAL-PROPER-TRY-PLAN.json`](s0/G1CAL-PROPER-TRY-PLAN.json); [`s0/G1CAL-PROPER-TRY.json`](s0/G1CAL-PROPER-TRY.json). The G1 numbers come from private records of the track, which `FEASIBILITY.json` names. Those records are not in the repository.

### 3.4 Generators that were not judged

The protocol names four more generators. None of them counts toward the 128 bodies.

- G3c is a body model with legs and a torso, driven by the G4 controller. It runs only if G4 passes, so no G3c walk was made.
- G3f is a full-body model driven by the G4 controller. It was not run.
- SLIP is an optional control that models walking as a mass on springs. It was not run.
- G2 is a published walking policy trained by reinforcement learning. A policy is a trained controller, and reinforcement learning is training by trial and error in simulation. G2 was not judged, and by lead decision 9 it stands outside the go/no-go.

Record: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `generators`.

## 4. What was not done because of the NO-GO

The steps after S0 need a generator that passes. None passed.

- Steps S1 to S6 were not started. There is no simulated training corpus, no fit (no model was trained), no test and no forecast score. No model weights were trained; weights are the numbers a trained model consists of. Nothing was downloaded for these steps.
- The binding file is not in this folder and not on the main branch of the repository. The binding file is the file that fixes the last details of the test before it is run. Step S1 would have completed it and put it before a separate reviewer for admission, which is that reviewer's acceptance before the next step may start. A draft of revision 1 exists as commit `d3ec3bb`; a commit is a saved state of the repository. That commit lies on a branch that was never published, so it is not in the public repository and readers cannot open it. `s0/LEAD-DECISIONS.json` names the commit, and `s0/FEASIBILITY.json` calls the file a draft binding. The records give the test group as not bound.
- This track opened 0 bytes of the measured test group. The group is the 10 people (30 walks) that another track of the project, the walking-scale track, reserves for physics-source in its allocation. The walking-scale track reports that it read only header bytes of these people's files, the bytes at the start of a file that describe its contents, and no sample byte of a recording. This result assigns the group to no other use.

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `test_group` and `steps_after_s0`; [`s0/S0-PART-0F-RECORD.json`](s0/S0-PART-0F-RECORD.json); [`../walking-force-scale/ALLOCATION.json`](../walking-force-scale/ALLOCATION.json) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md) for the group and the header reads.

## 5. Departures from the protocol that this result has to name

A separate reviewer, who had not done the work, read the first table run and its records before lead decision 11 was taken. The reviewer accepted them and listed ten minor problems. The verdict is a private record. `S0-OUTCOME.json` gives its sha256, which begins `1658d882`, and quotes what a published negative result must say (block `review_of_the_first_table_run`). This section says it.

**The G4 controller that was judged is not the controller of protocol section 7.5.** The protocol describes two stages, repeated every 10 milliseconds.

- In the first stage a rule compares each joint with its target and works out the turning force (torque) that the joint needs to follow the reference. The rule is of the kind called proportional-derivative: the torque depends on how far the joint is from its target and on how fast that distance changes.
- In the second stage a calculation called static optimisation chooses how strongly to excite each of the 80 muscles of the leg model, called MyoLeg. It chooses the excitations that produce those torques with the least total activation, counted as the sum of the squared activations.

The protocol also allows a residual on the pelvis: a force and a moment (a turning force) applied from outside, which no muscle produces. The protocol caps it at 10% of body weight. A cap is an upper limit.

The controller that was judged is the part named `TrackerWB` of the program [`s0/g4c_control.py`](s0/g4c_control.py), with the settings file [`s0/G4-SETTING-B52.json`](s0/G4-SETTING-B52.json). Every 10 milliseconds it does three things.

1. It sets a target for each joint. A planted leg, one that stands on the floor, takes the joint angles of the reference. The foot of the swinging leg gets a target of its own: its pose in the reference, placed relative to the planted foot or feet. A balance rule, called foot-placement feedback, then shifts this target. The shift depends on the errors in the position and the velocity of the body's centre of mass, compared with the reference. Early in the swing the target is also lifted. A calculation called inverse kinematics turns the foot target into joint targets for the swinging leg.
2. It works out the acceleration it wants at each joint. This is the acceleration in the reference plus proportional-derivative terms on the joint errors. The pelvis has its own gains (correction strengths). It has no gain on horizontal position, and the upward acceleration asked of it has an upper limit.
3. It chooses the muscle activations. It first tests, in the physics engine, how a small change in each muscle's activation and in each part of the residual changes the body's accelerations. The test uses the current contacts with the floor and the way a muscle's force depends on its length and its speed. This gives a straight-line (linear) description of the body for this moment. One calculation, a bounded least-squares problem, then chooses the 80 activations and the 6 parts of the residual (three forces and three moments) together, each within fixed bounds. It picks the choice with the lowest cost. The cost adds up three things: the weighted gap between the wanted and the resulting accelerations, a penalty on the sum of the squared activations, and a penalty on the residual.

The controller that was judged therefore matches accelerations directly. It does not first work out joint torques and then run a separate static optimisation. The header of the code states that no quantity of the gate enters the cost, and that the only measured data in it are the movements of the reference (the reference kinematics).

**The residual force caps were 3% of body weight in each horizontal direction and 2.5% vertically, and the setting that fixes them was chosen because of a limit of the gate.** The controller's design values are 6%, 6% and 5%. Setting B52 halves them through a setting called the force-cap scale, `cap_scale_f`, which is 0.5. The caps on the moments are unchanged at 0.0577 × body weight × 1 m for each axis.

The header of the code, the explanation at the top of [`s0/g4c_control.py`](s0/g4c_control.py), gives the reasons for both values: lines 23-24 for the design values and lines 26-27 for the scale. With the design values the residual stays within the protocol's 10% cap. With the scale 0.5 the residual force stays within 5% of body weight at every step, which the header calls "the gate's limit on its root mean square": the gate's tracking-residual criterion allows an RMS of at most 5% of body weight (section 3.2). The value 0.5 was therefore chosen because of a limit of the gate.

The scale first appeared in engineering attempt B02 on 27 November 2026 at 21:51 UTC. That was before the table run and before lead decision 11. Every later engineering attempt kept it, B52 included, and so did every setting of the further attempt (section 6).

The three records `S0-OUTCOME.json`, `S0-PART-0F-RECORD.json` and `G4-GENERATION-PLAN.json` describe the caps of B52 as "half the protocol caps". They are in fact half the controller's design values; the protocol's cap is 10%. `S0-OUTCOME.json` corrects this in its block `appended_notes`. The values given here are those of [`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), `g4c_control.py` and `G4-SETTING-B52.json`.

**The residual sat at its cap.** In the simulated passing walks the residual was at one of its caps in a median of 97.6% of the control steps. In nearly every control step, at least one part of the residual was as large as it was allowed to be. This figure is the reviewer's own count, quoted in `S0-OUTCOME.json`; no committed record holds it. One consequence follows from the caps. The residual force can be at most √(3² + 3² + 2.5²) = 4.92% of body weight at any step. That is below the gate's limit of 5% on its RMS, the limit for which the scale 0.5 was chosen. A walk of this controller that lasts 12 seconds therefore meets the tracking-residual criterion by the way the controller is built: 0 of the 1,089 simulated lasting walks failed it.

**The references came from 54 walks.** The draft binding file lists 159 candidate reference walks: the 54 walks of the 18 training people, and 105 walks of people added from the walking-scale allocation. References had been built only for the 54, so the run applied the hash rule to those 54 ([`s0/G4-GENERATION-PLAN.json`](s0/G4-GENERATION-PLAN.json), block `protocol_run`).

**Both body counts apply:** 11 by the protocol's rule, and 8 with a repeated reference counted once (section 3.1).

**One run was judged, early in the time box.** The judged run ended 10.88 hours into the 48-hour time box. Setting B52 came out of 83 recorded engineering attempts on the nominal body. No objective of a search in these attempts held a threshold of the gate or a measured force. The gate result of every attempt was logged beside the objective, and a setting that was picked by looking at a logged gate result says so in its note ([`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), field `choice_note`). On the nominal body with all 54 references, B52 gave 46 lasting and 6 passing simulated walks. A second setting, B53, gave 42 lasting and 7 passing simulated walks.

A pilot, which is a small trial run, chose between the two settings. It used the development bodies B0600 to B0663: 64 bodies of the table outside the 600, kept for development. Each setting made 192 walks, judged with the same gate. The rule for the choice was written before the pilot and counts passing bodies first. The simulated results were these. B52 had 116 lasting walks, 6 passing walks and 1 passing body. B53 had 120 lasting walks, 12 passing walks on 12 different bodies and 0 passing bodies. B52 was chosen. The pilot walks are development walks and enter no count ([`s0/G4-PILOT.json`](s0/G4-PILOT.json)).

**The G1-cal objective was length-first** (section 3.3).

**Lead decisions that depart from the protocol.** The lead's 12 decisions are in [`s0/LEAD-DECISIONS.md`](s0/LEAD-DECISIONS.md), with a Simple edition in [`s0/LEAD-DECISIONS-SIMPLE.md`](s0/LEAD-DECISIONS-SIMPLE.md). The review says that decisions 2, 4, 7 and 8 and the controller as built need a new version of the protocol, version 2, and that decision 3 belongs there too.

| Decision | Departure |
| --- | --- |
| 2 | The early G1-cal run is not counted, and one further try was made with a corrected objective. The protocol allows one G1-cal try, run only after G4 and G1 fail. |
| 3 | The gate uses force plates 1 and 2 only. These are the plates scored by the walking-scale adapter, the program of the walking-scale track that turns a walk into the inputs and targets of the forecast. The earlier gate file for plates 1 to 4, `GATE-THRESHOLDS.json`, whose sha256 begins `85829a62`, is kept as a private record of the track; it is not in the repository. The nine G1 walks were judged with it (section 3.3). |
| 4 | Three engineered changes to the body-scaling engine, the program that scales the body model to each body of the table: an exact split of leg length between thigh and shank at constant leg length, the length range of each muscle scaled by a median length ratio for that muscle, and the maximum shortening velocity written in MuJoCo's unit. |
| 7 | A body height recorded in the standing (static) trial that lies more than 10% from the stature estimated from the motion-capture markers is replaced by that estimate. This applies to 1 of the 18 training people. For a second person, a recorded 164.5 is read as centimetres. |
| 8 | Marker variant K is a variant of the model's inputs that adds heel and toe markers. It reads markers ending at or before 160 milliseconds before the moment of the forecast (the issue time), not the 100 milliseconds of protocol section 6. |

## 6. The interrupted further attempt is development only

Lead decision 11 was recorded on 28 November 2026 at 01:15 UTC. It allowed one further engineering attempt on the G4 controller inside the time box. The attempt was limited to development bodies and the 54 training references. The decision also said what a second table run would have needed. First, a setting frozen in a plan record, a file that fixes what will be run and is committed before the run. Then at least 14 passing bodies in a confirmation pilot on 64 development bodies that had not been used.

The attempt ran on 28 November 2026 from 01:18 to 02:53 UTC and then stopped. Decision 12 gives the cause as the lead's statement: the work was interrupted for a reason unrelated to any result. The run records show the times of the first and the last run and no later run.

By then 26 development runs and 1 regression run had been made on development bodies. A regression run is a re-run that checks that the code still gives the earlier results. Of the 26 development runs, 2 used all 64 bodies and 24 used 16 of them. Every value of these runs is simulated.

Decision 11 asks for every count in two ways, so the runs are counted both ways here.

- By the protocol's body rule, 16 of the 26 runs had 0 passing bodies, 7 had 1, 2 had 2 and 1 had 3.
- With a repeated reference counted once, 16 runs had 0 passing bodies, 8 had 1, 1 had 2 and 1 had 3.

The two counts differ for one run only, the run labelled C18. By the rule it had 2 passing bodies. One of them, body B0644, passed only because the hash rule gave two of its walks the same reference, and those two walks are identical. Counted once, that body has a single passing walk and does not pass, so C18 has 1 passing body. For the best run (C21: 3 passing bodies of 16) and for the first run's controller (C01: 1 passing body of 64, and none of the 16) the two counts are the same.

No setting was frozen and no plan record was committed. No confirmation walk and no table-body walk was made.

The attempt also ran two kinds of simulation outside the 27 runs. It made 41 trace files of single walks, between 01:26 and 02:30 UTC. A trace records one walk in fine detail, every millisecond; the 41 files hold 20 distinct simulated walks of 18 development bodies on training references. It also made 32 tables of the upward force that the references' own movements ask for. These tables come from the movements alone, with no physics walk. There are 8 tables for each of 4 settings. The 8 tables of setting B52 cover all 64 development bodies. The 8 tables of each of the settings Z03, Z10 and Z30 cover only the 16 bodies of the shorter runs, the 16 bodies that 24 of the development runs used. The record `G4D-DEVELOPMENT.json` says that all 32 tables are for the 16 bodies. That is wrong for B52, as the tables themselves show; the tables are private records of the track. Decision 12 pins `G4D-DEVELOPMENT.json` by its sha256, so the record is not changed; `S0-OUTCOME.json` corrects the statement in its block `appended_notes`. All of this used development bodies only and enters no count.

Decision 11 also forbids setting a constant of the controller, of the reference builder or of a search objective from a threshold of the gate or from a measured force. The recorder, who keeps the records of the track, checked this. The recorder took every number written in the added code and every settings value that the attempt changed, compared each with every number of the gate file, and found no constant set from one ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), block `constants_check`).

That check did not look at values that the attempt took over unchanged from B52, and one of them is an exception to the ban. It is the force-cap scale 0.5, which the header of the code says was chosen to keep the residual within the gate's 5% limit (section 5). It was set before decision 11 existed, and all 36 settings files of the attempt kept it, among them the settings of all 27 runs. `G4D-DEVELOPMENT.json` still says that no constant is taken from a threshold of the gate. Decision 12 pins that file by its sha256, so it is not changed. `S0-OUTCOME.json` records the correction in its block `appended_notes`.

Work resumed on 1 December 2026. By then both limits of decision 11 had passed. Engineering had to end by 28 November 2026 at 20:00 UTC, and all computing had to end before 29 November 2026 at 13:49 UTC. Decision 12 applied the limits as written, closed the time box and let the result of the first run stand.

These simulated development runs support no claim. The best run had 3 passing bodies of 16. The first run's controller had 0 passing bodies on the same 16 and 1 on all 64 development bodies. The best run is the best of 26 runs on few bodies. Its settings were chosen with the gate's verdicts in view, and no confirmation walk tested it.

Records: [`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), blocks `runs`, `constants_check` and `diagnostics_beside_the_runs`; [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `time_box`, `development_attempt` and `appended_notes`.

## 7. Limits of the result

- **What the result says.** The G4 controller as built, in one judged run that ended 10.88 hours into its 48-hour time box, did not give 128 gate-passing bodies among these 600 simulated bodies. The reflex controllers G1 and G1-cal did not walk the nominal body for 12 seconds within their rollout limits. The time box then ended without a further judged run.
- **What the result does not say.** It does not say that simulation cannot serve as a source of training data. It does not say that muscle-driven tracking cannot pass this gate. It does not say whether simulated walks would improve the forecast. The protocol's question was not tested.
- **G4 did not use up its time box.** The last run inside the time box finished 13.08 hours into it, and the rest of the 48 hours passed with no run. The G4 that protocol section 7.5 describes was not the controller that was judged (section 5).
- **One check ran after the time box.** On 1 December 2026 the committed development code was run once with setting B52 on 8 development bodies, for 110 seconds. It gave 23 of 23 distinct walks identical to those of the first run's code. It was used for no choice and changes no result (decision 12).
- **The counts come from one run.** The controller is deterministic and was run once, on one body table, with one setting. The counts carry no estimate of how another setting, another body table or another pool of references would fare.
- **The judge sets no shortest length for a stance.** It counts every complete loaded period of a foot as one stance and one step ([`s0/gate_apply.py`](s0/gate_apply.py)). If a foot loses contact with the floor for a moment in the middle of a stance, the judge counts two short stances. That raises the cadence and shortens the stance times. The records do not say how many of the cadence and stance-time failures arise in this way.
- **The plate 2 onset criterion was missed narrowly.** There were 54 onsets in 49 traversals, against a maximum of 1.1 per traversal. With 53 onsets the criterion would have been met. The body count, 11 against 128, decides the outcome.
- **Some inputs are private.** The program that froze the gate file reads three private records. They are the training people's body descriptors, which are their body measurements; the facts about the laboratory; and the earlier gate file for plates 1 to 4, `GATE-THRESHOLDS.json`, which also judged the nine G1 walks. The gate file `s0/GATE-THRESHOLDS-P12.json` names all three by their sha256. The source records of G1 are private as well, and `s0/FEASIBILITY.json` names them by file name. None of these files is in the repository, so the gate limits cannot be recomputed from the repository alone.

## 8. What a later version would have to change

Decision 12 allows the track to resume only as a new version of the protocol, with its own admission by a separate reviewer. The review of the first run, as quoted in `S0-OUTCOME.json`, sets these conditions:

- Decisions 2, 4, 7 and 8 need protocol version 2. So does the G4 controller as built. Decision 3 is partly covered by protocol section 6 and belongs in version 2 too.
- A new revision of the binding file cannot carry them. Protocol section 4 limits the binding file to seven items, and the binding file may add no rule.
- Version 2 is needed only if the track resumes. Until then the published negative result lists these points as departures, as section 5 does.
- A further run needs its own plan record, committed first.
- A pass from a further run would be a pass chosen after a judged run. It would have to say so, and it would still need version 2.
- The one G1-cal try is spent.

The run records point to the engineering that a later version would have to change. These points are readings of the diagnostics, not gate results.

- Stance peak force first, then stance time (section 3.2). Decision 11 names the same two aims as landing force and stance time.
- Falls at the higher speed factors, and tall bodies. The stature coverage is 0.561, with 10, 1 and 0 passing bodies from the shortest third to the tallest third.
- The reference pool: references for the 105 further candidate walks, and an assignment rule that cannot give a body the same reference twice.
- The residual: its caps, a criterion that this controller can fail, and a controller whose residual is not at a cap in nearly every step.
- The stance rule of the judge, and any other change to the gate. Such a change has to be fixed before a new walk is judged, and it has to be declared as a rule chosen after these results.

## 9. Three statements in the protocol files are out of date

The protocol files are the published protocol version 1, and they are not edited, apart from one change of wording described at the end of this section. Two records fix them by sha256. `PROTOCOL.json` pins `PROTOCOL.md` in its field `companion_files`. The protocol block of `s0/LEAD-DECISIONS.json` pins both `PROTOCOL.json` and `PROTOCOL.md`. `PROTOCOL-SIMPLE.md` was published together with them, and `S0-OUTCOME.json` records the sha256 of all three files. Three of their statements no longer hold.

- Section 4 of [`PROTOCOL.md`](PROTOCOL.md) and section 5 of [`PROTOCOL-SIMPLE.md`](PROTOCOL-SIMPLE.md) say: "When this version was written, the walking-scale protocol was not yet committed." The walking-scale protocol has since been committed and published.
- The same sections place that protocol on a branch named `walking-scale-protocol`. A branch is a separate line of work in the repository. The protocol and its results are now on the main branch: [`../walking-force-scale/PROTOCOL.md`](../walking-force-scale/PROTOCOL.md) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md).
- The header of `PROTOCOL.md` says: "The Simple edition is written with the results." The Simple edition of the protocol exists as `PROTOCOL-SIMPLE.md`.

**A change of wording on 2 December 2026.** Five passages of `PROTOCOL-SIMPLE.md` named the person who made the request of 23 November 2026, or the person who would take the decisions listed in its section 14.5. The passages are in the plan in brief and in sections 2.1, 14.5 and 16. On 2 December 2026 they were reworded to remove these private references. The request, its date, the decisions and every number stay the same, and no result changed. A file's fingerprint (sha256) changes with any edit, so `S0-OUTCOME.json` now records the new fingerprint of `PROTOCOL-SIMPLE.md`, which begins `b01e3d5d`, in its blocks `protocol` and `sources`. Before the change it began `9b94c504`. A note at the end of `S0-OUTCOME.json`, in its block `appended_notes_2026_12_02`, records the two changed values. `PROTOCOL.md` and `PROTOCOL.json` are not changed, because the step S0 records and code check their fingerprints.

## 10. Records

All of these files are in the folder [`s0/`](s0/).

| Record | What it holds |
| --- | --- |
| `S0-OUTCOME.json` | The outcome, each number with the record it is copied from, the sha256 of every record, and notes added after a review |
| `FEASIBILITY.json` | The go/no-go as it was recorded on 28 November 2026, the results of each generator and the G4 diagnostics |
| `GATE-THRESHOLDS-P12.json`, `gate_apply_p12.py`, `gate_apply.py` | The frozen gate (the limits for one walk, the limits for the corpus and the go/no-go rule) and the judge |
| `G4-GENERATION-PLAN.json`, `G4-PILOT.json`, `G4-GENERATION-RESULT.json`, `BODY-PASS-REGISTER.json` | The plan, the pilot, the result and the body-by-body register of the G4 table run |
| `G4C-ENGINEERING.json`, `G4-SETTING-B52.json`, `g4c_control.py` | The G4 controller as built, its engineering attempts and its setting |
| `G1CAL-PROPER-TRY-PLAN.json`, `G1CAL-PROPER-TRY.json` | The objective and the result of the one G1-cal try |
| `G4D-DEVELOPMENT.json` | The interrupted further attempt (development only) |
| `LEAD-DECISIONS.json`, `LEAD-DECISIONS.md`, `LEAD-DECISIONS-SIMPLE.md` | The lead's 12 decisions |
| `S0-PART-0F-RECORD.json` | The state of the test group and of steps S1 onward when the feasibility record was written |
