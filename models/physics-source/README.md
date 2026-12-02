# Physics-source step S0: result (NO-GO for protocol version 1)

Technical edition · [Simple edition](README-SIMPLE.md) · [Protocol](PROTOCOL.md) · [Protocol, Simple edition](PROTOCOL-SIMPLE.md) · [Outcome record](s0/S0-OUTCOME.json) · [Lead's decisions](s0/LEAD-DECISIONS.md) · [Lead's decisions, Simple edition](s0/LEAD-DECISIONS-SIMPLE.md)

Step S0 of the physics-source protocol, version 1, ended in NO-GO. Lead decision 12 closed it on 1 December 2026. S0 was a feasibility step with a go/no-go rule fixed in advance: one generator of simulated walks had to give at least 128 simulated bodies that pass a realism gate. The best generator gave 11 of 600 bodies, or 8 when two identical walks of one body are counted as one. Steps S1 to S6 were not started. No forecast model was trained on simulated walks. This track opened no byte of the measured test group.

Every walk value on this page is simulated: it is computed from a body model in a physics engine and is not a measurement of a person. The gate limits come from recordings of 18 training people and from fixed values in the protocol. This page reports no finding about measured people. Where this page and a record disagree, the record governs. The records are in [`s0/`](s0/). [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json) gathers the outcome, names the record behind each number and gives the sha256 of each record.

The 18 training people are healthy adults of one public cohort: Van Criekinge T. et al., Scientific Data 10, 852 (2023), doi `10.1038/s41597-023-02767-y`, CC BY 4.0; data at figshare, doi `10.6084/m9.figshare.24192480.v1`, CC0 1.0 ([`PROTOCOL.md`](PROTOCOL.md), section 5.1). G4 ran in MuJoCo 3.17.0. The protocol's environment for G4 and G1 is MuJoCo 3.17.0, MyoSuite 3.1.0 and myo_sim 0.2.5 (section 7.1; package list in [`s0/env/freeze-B.txt`](s0/env/freeze-B.txt)).

## 1. What the track set out to test

The project trains movement models on three kinds of recordings: neural recordings, muscle recordings and measured motion. The muscle recordings are surface EMG, the electrical activity of muscle recorded at the skin. EMG is not a nerve recording. The project plans physics simulation as a fourth source of training data: walking computed with a musculoskeletal model (bones, joints and muscles) in a physics engine.

Protocol version 1 asks whether walking simulated with musculoskeletal models, over many simulated bodies, lowers the error of a walking-force forecast for measured people who were never used before ([`PROTOCOL.md`](PROTOCOL.md), section 1). The forecast covers the next 100 ms on one force plate: the impulse (force integrated over time) and whether a new load starts on an unloaded plate. The comparison is with the same model trained on measured walks only, with the same number of training updates and the same number of tuned configurations.

Step S0 did not reach this question. It tested a precondition: whether a generator can supply enough simulated walks that pass a realism gate.

## 2. Step S0 was a go/no-go fixed in advance

A generator is a method that produces simulated walks. Three generators count toward the rule: G4, G1 and G1-cal (section 3). Bodies come from a table of 1,024 simulated bodies ([`ALLOCATION.json`](ALLOCATION.json)). The table varies ten factors: stature, body mass index, thigh-to-shank ratio, foot length, pelvis width, muscle strength, maximum muscle shortening velocity, foot-floor contact time constant, friction and a walking-speed factor. G4 uses bodies B0000 to B0599, with three walks of 12 s each.

The rule ([`PROTOCOL.md`](PROTOCOL.md), section 7.7; [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), field `go_no_go`):

- A walk passes if it meets every per-walk criterion of the realism gate (table in section 3.2). The criteria are computed over the steady part of the walk, from 2 s to its end. For a walk that ends at or before 3 s the judge computes no steady-part number and counts every criterion as failed.
- A body passes if at least 2 of its 3 walks pass.
- A generator passes with at least 128 passing bodies, if the passing walks of those bodies meet the corpus criteria (section 3.1) and the passing bodies cover at least 80% of every factor range. The coverage of a factor is the largest minus the smallest unit coordinate among the passing bodies. The unit coordinate runs from 0 to 1 over the factor's range in the table; for body mass index it is the drawn value before body mass is clipped.
- If neither G4 nor G1 passes, G1-cal is tried once. If it also fails, the work stops, the test group stays sealed and the negative result is published. This page is that negative result.

The gate file was frozen on 27 November 2026 at 14:56 UTC (sha256 `89c9e3e8…`), before any G4 walk had been judged. The only G4 walks that existed then were controller trials on the nominal body, the model before it is scaled to a table body. All of them fell within 2.02 s and none was judged. The stance-time limits and the corpus limits are computed from plates 1 and 2 in the 54 walks of the 18 training people and widened by 10%. The other limits are fixed values of protocol section 7.7. The judge is [`s0/gate_apply_p12.py`](s0/gate_apply_p12.py); it applies the per-walk function of [`s0/gate_apply.py`](s0/gate_apply.py) with the limits for plates 1 and 2.

## 3. The outcome is NO-GO

| Generator | What it is | Passing bodies (simulated) | Needed |
| --- | --- | --- | --- |
| G4 | Muscle-driven tracking of reference walks built from recorded walks of training people | 11 of 600; 8 if a repeated reference is counted once | 128 |
| G1 | Song-Geyer reflex controller with gains found by an evolution-strategy search | 0: the nominal body never walked for 12 s | 128 |
| G1-cal | G1 with the gate's targets added to the search objective; one try | 0: the nominal body never walked for 12 s | 128 |

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `outcome`; [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `decision`; [`s0/GENERATORS-PASSED.json`](s0/GENERATORS-PASSED.json).

### 3.1 G4: one table run

G4 was run once: bodies B0000 to B0599 with setting B52, 600 bodies, 1,800 walks of 12 s, 5.71 core-hours. G4's time box is 48 hours and began on 27 November 2026 at about 13:49 UTC. The last walk finished on 28 November 2026 at 00:41 UTC, 10.88 hours into the box. The results, all simulated:

- 1,089 of the 1,800 walks lasted 12 s. The other 711 ended earlier and fail the no-fall criterion.
- 97 walks passed every per-walk criterion.
- 516 bodies had no passing walk, 73 had one, 9 had two and 2 had three. By the protocol's rule 9 + 2 = 11 bodies pass.
- The protocol's hash rule assigns a reference walk to each walk. It drew the same reference for two of a body's three walks in 33 of the 600 bodies. The controller is deterministic, so such a pair is one walk counted twice. Counting it once leaves 8 passing bodies: B0110, B0118 and B0230 pass only through a repeated reference.
- The 97 passing walks use references of 13 of the 18 training people.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json); [`s0/BODY-PASS-REGISTER.json`](s0/BODY-PASS-REGISTER.json) for the repeated references; [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `g4` and `time_box`.

**Coverage.** The 11 passing bodies cover at least 80% of the range for 5 of the 10 factors. The rule needs all 10.

| Factor | Share of the range covered | At least 0.80 |
| --- | --- | --- |
| Stature | 0.561 | no |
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

**Corpus criteria.** The judge passes each passing walk over the plates of a simulated laboratory. One pass is a traversal. An issue row is one forecast issue time on one plate. The criteria are judged over the rows of plates 1 and 2 from the passing walks of the 11 passing bodies: 4,022 simulated rows in 49 traversals. The joint-box criterion is met. The onset criterion is met on plate 1 and not on plate 2.

| Corpus criterion | Limit | Simulated value | Met |
| --- | --- | --- | --- |
| Joint box: share of loaded rows (200 ms history mean at least 20 N) inside all three training-people ranges at once. Each range runs from the 5th to the 95th percentile, widened by 10%. The features are the 200 ms mean force, the largest 20 ms bin and the 100 ms impulse, each relative to body weight. | at least 0.50 | 0.886 | yes |
| New-load onsets per traversal, plate 1 | 0.0 to 1.1 | 0.939 | yes |
| New-load onsets per traversal, plate 2 | 0.6 to 1.1 | 1.102 (54 onsets in 49 traversals) | no |

The record also gives the same quantities over all 97 passing walks, as a report that enters no rule: 16,725 rows in 207 traversals, joint-box share 0.866, and 1.116 onsets per traversal on each of plates 1 and 2.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `corpus_over_passing_walks_of_passing_bodies` and `corpus_over_all_passing_walks_reported_only`; limits in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_generator`. The count of 54 onsets is the reviewer's figure, quoted in `S0-OUTCOME.json`; the result record holds the rate and the 49 traversals.

### 3.2 The criteria that G4 walks failed

BW is body weight (body mass × 9.81 m/s²). A foot is loaded when it carries 20 N or more. A stance is one complete loaded period of one foot inside the steady part. Cadence is the number of complete stances per minute. The medians are taken over the 1,089 walks that lasted 12 s. A walk can fail several criteria.

| Criterion | Limit | Simulated median over lasting walks | Lasting walks failing (of 1,089) | All walks failing (of 1,800) |
| --- | --- | --- | --- | --- |
| Stance peak force | per-walk median of the stance peaks 1.00 to 1.30 BW, and their 99th percentile at most 1.50 BW | median 1.284 BW; 99th percentile 1.889 BW | 871 | 1,582 |
| Stance time | median, and at least 90% of stances, within 0.3229 to 0.8307 s | no committed record gives it | 743 | 1,454 |
| Cadence | 90 to 140 steps/min | 126.0 steps/min | 460 | 1,166 |
| Double support | median over strides 0.15 to 0.30 of the stride | 0.255 | 251 | 804 |
| Flight | both feet under 20 N in fewer than 0.5% of samples | no committed record gives it | 76 | 759 |
| Speed | mean forward speed 0.90 to 1.75 m/s | 1.100 m/s | 35 | 590 |
| No fall | steady part of at least 8 s, pelvis above 0.6 × standing pelvis height, no floor contact other than the feet | does not apply | 0 | 711 |
| Momentum closure | vertical impulse mismatch under 0.5% of body weight × duration, over the steady part and over the whole walk | no committed record gives it | 0 | 302 |
| Tracking residual | RMS of the residual force at most 0.05 BW | 0.0458 BW | 0 | 302 |

The 302 failures of momentum closure and of the tracking residual come from the rule for short walks, not from a computed value out of range: a walk that ended at or before 3 s fails every criterion. The failure register shows this for 300 of the 302 walks, which ended between 0.91 and 2.99 s. The other 2 belong to passing bodies, and no committed record gives their end times.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `failed_criteria_counts_over_all_walks`, `failed_criteria_counts_over_walks_lasting_12_s`, `medians_over_walks_lasting_12_s` and `failure_register`; limits in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_walk`.

Stance peak force fails most often. The simulated stance peaks are higher than the gate allows. The per-walk 99th percentile of the stance peak, limited to 1.50 BW, has its 25th percentile over the lasting walks at 1.543 BW, so more than three quarters of the lasting walks exceed the limit. The per-walk median peak, limited to 1.30 BW, has its 75th percentile at 1.446 BW. Of the lasting walks that fail exactly one criterion, 204 fail peak force, 50 stance time, 14 double support and 1 cadence.

Stance time fails second most often. No committed record holds the stance-time median of the table run. The nearest record is the same controller and setting on the 64 development bodies: there the simulated median over 116 lasting walks is 0.6215 s, inside the limits ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), run `C01-b52-dev64-baseline`). The criterion also requires at least 90% of a walk's stances inside the limits. The records do not say which part of the criterion failed.

Two further readings of the diagnostics follow. They are arithmetic on the recorded failures, not gate results.

- With the peak-force criterion left out, 60 bodies would have two walks that fail nothing else. With stance time left out as well, 148 would. The rule needs 128 with every criterion kept.
- Fewer walks last at a higher speed factor: 80.2% in the lowest third of the speed-factor range, 62.7% in the middle third and 38.7% in the highest third. By stature third, from shortest to tallest, 68.3%, 60.5% and 52.7% of walks last, and the passing bodies number 10, 1 and 0.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator.G4.diagnostics`; [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `only_failed_criterion_counts`.

### 3.3 G1 and the one G1-cal try

G1 is the Song-Geyer reflex controller with its 46 gains searched by CMA-ES, an evolution-strategy search. A rollout is one simulated trial of one gain set. G1 never walked the nominal body for 12 s. The best survival was 3.1 s at the cap of 6,000 rollouts and 4.18 s at 16 times the cap. Nine walks were judged and none passed: all nine fail the no-fall criterion. They were judged with the earlier gate file for plates 1 to 4; the no-fall criterion does not depend on the plates. Table bodies start from the nearest solved body. No body was solved, so no table body was run. G1 used 3.84 core-hours.

G1-cal was tried once: 6,000 rollouts on the nominal body. Its plan record was written while the G4 table run was going and allowed the try only if G4 did not meet its rules. The best rollout lasted 3.83 s and fails seven criteria: no fall, speed, cadence, peak force, stance time, double support and flight. No table body was run.

The objective of this try was length-first: J = t + 0.009 s × Q. Here t is the rollout length, a multiple of the 10 ms control step, and Q, between 0 and 1, scores speed, effort and the gate's targets for peak force, stance time and double support. The second term is smaller than one control step, so a longer rollout always scores higher. The gate's targets rank only rollouts of equal length, in particular those that last 12 s. No rollout lasted 12 s.

An earlier G1-cal run was made before G4 was judged, with an objective that could reward falling early. Its best rollout lasted 0.99 s. By lead decision 2 it is reported and not counted as the one try.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator`; [`s0/G1CAL-PROPER-TRY-PLAN.json`](s0/G1CAL-PROPER-TRY-PLAN.json); [`s0/G1CAL-PROPER-TRY.json`](s0/G1CAL-PROPER-TRY.json). The G1 numbers come from private records of the track, which `FEASIBILITY.json` names. Those records are not in the repository.

### 3.4 Generators that were not judged

None of these four counts toward the 128 bodies.

- G3c is a legs-and-torso body model driven by the G4 controller. It runs only if G4 passes, so no G3c walk was made.
- G3f is a full-body model driven by the G4 controller. It was not run.
- SLIP is an optional control that models walking as a mass on springs. It was not run.
- G2 is a published walking policy trained by reinforcement learning. It was not judged and stands outside the go/no-go by lead decision 9.

Record: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `generators`.

## 4. What was not done because of the NO-GO

- Steps S1 to S6 were not started. There is no simulated training corpus, no fit, no test and no forecast score. No model weights were trained and nothing was downloaded for these steps.
- The binding file is not in this folder and not on the main branch. Step S1 would have completed it and put it before a separate reviewer for admission. A draft of revision 1 is commit `d3ec3bb` of an unpublished branch and is not in the public repository; `s0/LEAD-DECISIONS.json` names the commit, and `s0/FEASIBILITY.json` calls the file a draft binding. The records give the test group as not bound.
- This track opened 0 bytes of the measured test group. The group is the 10 people (30 walks) that the walking-scale allocation reserves for physics-source. The walking-scale track reports that it read only header bytes of these people's files and no sample byte. This result assigns the group to no other use.

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `test_group` and `steps_after_s0`; [`s0/S0-PART-0F-RECORD.json`](s0/S0-PART-0F-RECORD.json); [`../walking-force-scale/ALLOCATION.json`](../walking-force-scale/ALLOCATION.json) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md) for the group and the header reads.

## 5. Departures from the protocol that this result has to name

A separate reviewer read the first table run and its records before lead decision 11. The reviewer accepted them and listed ten minor problems. The verdict is a private record. `S0-OUTCOME.json` gives its sha256 (`1658d882…`) and quotes what a published negative result must say (block `review_of_the_first_table_run`). This section says it.

**The G4 controller that was judged is not the controller of protocol section 7.5.** The protocol describes two stages every 10 ms. Proportional-derivative joint targets give joint torques. Static optimisation then chooses the 80 MyoLeg muscle excitations that produce those torques with the least summed squared activation. The protocol allows a residual on the pelvis, an external force and moment that no muscle produces, capped at 10% of body weight. The controller that was judged is class `TrackerWB` of [`s0/g4c_control.py`](s0/g4c_control.py) with setting [`s0/G4-SETTING-B52.json`](s0/G4-SETTING-B52.json). Every 10 ms it does three things:

1. It sets joint targets. A planted leg takes the reference joint angles. The swing foot's target is its reference pose placed relative to the planted foot or feet. Foot-placement feedback shifts this target by the position and velocity errors of the centre of mass, and the target is lifted early in swing. Leg inverse kinematics turns the foot target into joint targets.
2. It forms desired accelerations: the reference accelerations plus proportional-derivative terms on the joint errors. The pelvis has its own gains, with no horizontal position gain and an upper limit on the desired upward acceleration.
3. It linearises the constrained forward dynamics, with the current contacts and the muscle force-length-velocity relation, by finite differences in each muscle activation and each residual component. One bounded least-squares problem then chooses the 80 activations and the 6 residual components together. Its cost is the weighted acceleration mismatch, a penalty on summed squared activation and a penalty on the residual.

The problem matches accelerations directly. It does not pass through joint torques and a separate static optimisation. The code header states that no gate quantity enters the cost, and no measured-data term other than the reference kinematics.

**The residual force caps were 3% of body weight in each horizontal direction and 2.5% vertically, and the scale that sets them was chosen from a gate limit.** The controller's design values are 6%, 6% and 5%; setting B52 halves them through its force-cap scale `cap_scale_f` = 0.5. The moment caps are unchanged at 0.0577 × body weight × 1 m per axis. By the code header ([`s0/g4c_control.py`](s0/g4c_control.py)), the design values keep the residual within the protocol's 10% cap (lines 23-24), and the scale 0.5 keeps the residual force within 5% of body weight at every step, "the gate's limit on its root mean square" (lines 26-27). The scale was introduced in engineering attempt B02 on 27 November 2026 at 21:51 UTC, before the table run and before lead decision 11. Every later engineering attempt kept it, B52 included, and so did every setting of the further attempt (section 6). `S0-OUTCOME.json`, `S0-PART-0F-RECORD.json` and `G4-GENERATION-PLAN.json` describe the caps of B52 as "half the protocol caps"; they are half the controller's design values. `S0-OUTCOME.json` corrects this in its block `appended_notes`. The values here are those of [`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), `g4c_control.py` and `G4-SETTING-B52.json`.

**The residual sat at its cap.** In the simulated passing walks the residual was at one of its caps in a median of 97.6% of control steps. This is the reviewer's own count, quoted in `S0-OUTCOME.json`; no committed record holds it. With these caps the residual force is at most √(3² + 3² + 2.5²) = 4.92% of body weight at any step, below the gate's 5% limit on its root mean square, the limit the scale 0.5 was chosen for. A walk of this controller that lasts 12 s therefore meets the tracking-residual criterion by construction: 0 of 1,089 simulated lasting walks failed it.

**References came from 54 walks.** The draft binding file lists 159 candidate reference walks: the 54 walks of the 18 training people and 105 walks of people added from the walking-scale allocation. References exist only for the 54, so the run applied the hash rule to those 54 ([`s0/G4-GENERATION-PLAN.json`](s0/G4-GENERATION-PLAN.json), block `protocol_run`).

**Both body counts apply:** 11 by the protocol's rule and 8 with a repeated reference counted once (section 3.1).

**One run was judged, early in the time box.** The judged run ended 10.88 hours into the 48-hour box. Setting B52 came out of 83 recorded engineering attempts on the nominal body. No search objective held a gate threshold or a measured force. The gate result of every attempt was logged beside the objective, and a setting picked by looking at a logged gate result says so in its note ([`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), field `choice_note`). On the nominal body with all 54 references, B52 gave 46 lasting and 6 passing simulated walks, and a second setting, B53, gave 42 and 7. A pilot on development bodies B0600 to B0663 chose between them: 64 bodies outside the 600, 192 walks per setting, judged with the same gate. The choice rule was written before the pilot and counts passing bodies first. In the simulated pilot B52 had 116 lasting walks, 6 passing walks and 1 passing body, and B53 had 120 lasting walks, 12 passing walks on 12 different bodies and 0 passing bodies. The pilot walks are development walks and enter no count ([`s0/G4-PILOT.json`](s0/G4-PILOT.json)).

**The G1-cal objective was length-first** (section 3.3).

**Lead decisions that depart from the protocol** ([`s0/LEAD-DECISIONS.md`](s0/LEAD-DECISIONS.md)). The review says decisions 2, 4, 7 and 8 and the controller as built need protocol version 2, and that decision 3 belongs there too.

| Decision | Departure |
| --- | --- |
| 2 | The early G1-cal run is not counted; one further try was made with a corrected objective. The protocol allows one G1-cal try, run only after G4 and G1 fail. |
| 3 | The gate uses plates 1 and 2 only, the plates the walking-scale adapter scores. The earlier gate file for plates 1 to 4, `GATE-THRESHOLDS.json` (sha256 `85829a62…`), is kept as a private record and is not in the repository; the nine G1 walks were judged with it (section 3.3). |
| 4 | Three engineered changes to the body-scaling engine: an exact thigh and shank split at constant leg length, muscle length ranges scaled by a per-muscle median length ratio, and the maximum shortening velocity written in MuJoCo's unit. |
| 7 | A static-trial height more than 10% from the marker estimate of stature is replaced by the marker estimate. This applies to 1 of the 18 training people; for a second, a recorded 164.5 is read as centimetres. |
| 8 | Marker variant K reads heel and toe markers ending at or before 160 ms before the issue time, not the 100 ms of protocol section 6. |

## 6. The interrupted further attempt is development only

Lead decision 11, recorded on 28 November 2026 at 01:15 UTC, allowed one further engineering attempt on the G4 controller inside the time box. The attempt was limited to development bodies and the 54 training references. A second table run would have needed a setting frozen in a committed plan record and then at least 14 passing bodies in a confirmation pilot on 64 unused development bodies.

The attempt ran on 28 November 2026 from 01:18 to 02:53 UTC and then stopped. Decision 12 gives the cause as the lead's statement: the work was interrupted for a reason unrelated to any result. The run records show the first and last run times and no later run.

By then 26 development runs and 1 regression run had been made on development bodies: 2 development runs on all 64 bodies and 24 on 16 of them. Every value of these runs is simulated. Counted by the protocol's body rule, 16 of the 26 runs had 0 passing bodies, 7 had 1, 2 had 2 and 1 had 3. Counted with a repeated reference counted once, 16 had 0, 8 had 1, 1 had 2 and 1 had 3. The two counts differ only for run C18, which has 2 passing bodies by the rule and 1 counted once, because body B0644 passes only through a repeated reference. The best run (C21: 3 of 16) and the first run's controller (C01: 1 of 64, 0 of the 16) give the same count both ways. No setting was frozen and no plan record was committed. No confirmation walk and no table-body walk was made.

The attempt also simulated outside the 27 runs: 41 single-walk trace files, holding 20 distinct walks of 18 development bodies on training references (01:26 to 02:30 UTC), and 32 tables of the vertical force that the references' own kinematics ask for (no physics walk). The tables cover 4 settings, 8 tables each: B52 on all 64 development bodies, and Z03, Z10 and Z30 on the 16 bodies of the shorter runs. `G4D-DEVELOPMENT.json` says that all 32 are for the 16 bodies; the tables themselves, private records of the track, show that this is wrong for B52. Decision 12 pins that file, so `S0-OUTCOME.json` corrects it in its block `appended_notes`. The traces and the tables used development bodies only and enter no count.

Decision 11 forbids setting a constant of the controller, the reference builder or a search objective from a gate threshold or a measured force. The recorder, who keeps the track's records, compared each numeric literal of the added code and each changed setting value with every number of the gate file and found no constant set from one ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), block `constants_check`). That check did not cover values inherited unchanged from B52, and one inherited value is an exception to the ban: the force-cap scale 0.5, which the code header gives as chosen to keep the residual within the gate's 5% limit (section 5). It was set before decision 11, and all 36 settings files of the attempt kept it, among them the settings of all 27 runs. `G4D-DEVELOPMENT.json` still says that no constant is taken from a gate threshold. Decision 12 pins that file by sha256, so it is not changed; `S0-OUTCOME.json` records the correction in its block `appended_notes`.

Work resumed on 1 December 2026, after both limits of decision 11 had passed: engineering by 28 November 2026 at 20:00 UTC, and all computing before 29 November 2026 at 13:49 UTC. Decision 12 applied the limits as written, closed the time box and let the first run's result stand.

These simulated development runs support no claim. The best run had 3 passing bodies of 16. The first run's controller had 0 passing bodies on the same 16 and 1 on all 64 development bodies. The best run is the best of 26 runs on few bodies, its settings were chosen with gate verdicts in view, and no confirmation walk tested it.

Records: [`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), blocks `runs`, `constants_check` and `diagnostics_beside_the_runs`; [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `time_box`, `development_attempt` and `appended_notes`.

## 7. Limits of the result

- **What the result says.** The G4 controller as built, in one judged run that ended 10.88 hours into its 48-hour time box, did not give 128 gate-passing bodies among these 600 simulated bodies. The reflex controllers G1 and G1-cal did not walk the nominal body for 12 s within their rollout limits. The time box then ended without a further judged run.
- **What the result does not say.** It does not say that simulation cannot serve as a training source. It does not say that muscle-driven tracking cannot pass this gate. It does not say whether simulated walks would improve the forecast. The protocol's question was not tested.
- **G4 did not use up its time box.** The last run inside the box finished 13.08 hours into it, and the rest of the 48 hours passed with no run. The G4 of protocol section 7.5 was not the controller judged (section 5).
- **One check ran after the box.** On 1 December 2026 the committed development code was run once with setting B52 on 8 development bodies, for 110 s. It gave 23 of 23 distinct walks identical to the first run's code. It was used for no choice and changes no result (decision 12).
- **The counts come from one run.** The controller is deterministic and was run once, on one body table, with one setting. The counts carry no estimate of how another setting, body table or reference pool would fare.
- **The judge sets no minimum stance duration.** It counts every complete loaded period of a foot as one stance and one step ([`s0/gate_apply.py`](s0/gate_apply.py)). A brief loss of contact inside a stance therefore gives two short stances and a higher cadence. The records do not say how many cadence and stance-time failures arise this way.
- **The plate 2 onset criterion was missed narrowly.** There were 54 onsets in 49 traversals against a maximum of 1.1 per traversal; 53 would have met it. The body count, 11 against 128, decides the outcome.
- **Some inputs are private.** Three inputs of the gate freeze are private records: the training people's body descriptors, the laboratory facts and the earlier plates 1-4 gate file `GATE-THRESHOLDS.json`, which also judged the nine G1 walks. `s0/GATE-THRESHOLDS-P12.json` names all three by sha256. The source records of G1 are private as well; `s0/FEASIBILITY.json` names them by file name. The gate limits cannot be recomputed from the repository alone.

## 8. What a later version would have to change

Decision 12 allows the track to resume only as a new protocol version with its own admission by a separate reviewer. The review of the first run, as quoted in `S0-OUTCOME.json`, sets these conditions:

- Decisions 2, 4, 7 and 8 need protocol version 2. So does the G4 controller as built. Decision 3 is partly covered by protocol section 6 and belongs in version 2 too.
- A revision of the binding file cannot carry them: protocol section 4 limits the binding file to seven items, and the binding file may add no rule.
- Version 2 is needed only if the track resumes. Until then the published negative result lists these points as departures (section 5).
- A further run needs its own plan record, committed first.
- A pass from a further run would be a pass chosen after a judged run. It would have to say so, and it would still need version 2.
- The one G1-cal try is spent.

The run records point to the engineering that a later version would have to change. These are readings of the diagnostics, not gate results.

- Stance peak force first, then stance time (section 3.2). Decision 11 names the same two aims as landing force and stance time.
- Falls at the higher speed factors, and tall bodies: stature coverage is 0.561, with 10, 1 and 0 passing bodies by stature third.
- The reference pool: references for the 105 further candidate walks, and an assignment rule that cannot give a body the same reference twice.
- The residual: its caps, a criterion that this controller can fail, and a controller whose residual is not at a cap in nearly every step.
- The stance rule of the judge, and any other gate change. Such a change has to be fixed before a new walk is judged and declared as a rule chosen after these results.

## 9. Three statements in the protocol files are out of date

The protocol files are the published protocol version 1 and are not edited, apart from one change of wording described at the end of this section. `PROTOCOL.json` pins `PROTOCOL.md` by sha256 (field `companion_files`), and the protocol block of `s0/LEAD-DECISIONS.json` pins `PROTOCOL.json` and `PROTOCOL.md`. `PROTOCOL-SIMPLE.md` was published with them, and `S0-OUTCOME.json` records the sha256 of all three. Three of their statements no longer hold.

- Section 4 of [`PROTOCOL.md`](PROTOCOL.md) and section 5 of [`PROTOCOL-SIMPLE.md`](PROTOCOL-SIMPLE.md) say: "When this version was written, the walking-scale protocol was not yet committed." The walking-scale protocol has since been committed and published.
- The same sections place that protocol on a branch named `walking-scale-protocol`. The protocol and its results are now on the main branch: [`../walking-force-scale/PROTOCOL.md`](../walking-force-scale/PROTOCOL.md) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md).
- The header of `PROTOCOL.md` says: "The Simple edition is written with the results." The Simple edition of the protocol exists as `PROTOCOL-SIMPLE.md`.

**Change of wording, 2 December 2026.** Five passages of `PROTOCOL-SIMPLE.md` (the plan in brief, section 2.1, section 14.5 and section 16) named the person who made the request of 23 November 2026 or who would take the decisions listed in section 14.5. They were reworded to remove these private references. The request, its date, the decisions and every number are unchanged, and no result changed. `S0-OUTCOME.json` records the new sha256 of `PROTOCOL-SIMPLE.md`, `b01e3d5debcef9e5b9e92b4cae195da1c4c1602b05a0cabe2cc93f20780939cd`, in its blocks `protocol` and `sources`; before the change it was `9b94c504defb590af4a1cf345abf66a59c1d33b092ff5e84c5408d417ac73d69`. Its block `appended_notes_2026_12_02` records the two updated values. `PROTOCOL.md` and `PROTOCOL.json` are not changed, because the step S0 records and code check their sha256.

## 10. Records

| Record in [`s0/`](s0/) | What it holds |
| --- | --- |
| `S0-OUTCOME.json` | The outcome, each number with the record it is copied from, the sha256 of every record, and notes appended after a review |
| `FEASIBILITY.json` | The go/no-go as recorded on 28 November 2026, per-generator results and G4 diagnostics |
| `GATE-THRESHOLDS-P12.json`, `gate_apply_p12.py`, `gate_apply.py` | The frozen gate (per-walk limits, corpus limits and the go/no-go rule) and the judge |
| `G4-GENERATION-PLAN.json`, `G4-PILOT.json`, `G4-GENERATION-RESULT.json`, `BODY-PASS-REGISTER.json` | Plan, pilot, result and per-body register of the G4 table run |
| `G4C-ENGINEERING.json`, `G4-SETTING-B52.json`, `g4c_control.py` | The G4 controller as built, its engineering attempts and its setting |
| `G1CAL-PROPER-TRY-PLAN.json`, `G1CAL-PROPER-TRY.json` | Objective and result of the one G1-cal try |
| `G4D-DEVELOPMENT.json` | The interrupted further attempt (development only) |
| `LEAD-DECISIONS.json`, `LEAD-DECISIONS.md`, `LEAD-DECISIONS-SIMPLE.md` | The lead's 12 decisions |
| `S0-PART-0F-RECORD.json` | State of the test group and of steps S1 onward at the feasibility record |
