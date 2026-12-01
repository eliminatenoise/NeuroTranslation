# Physics-source step S0: result (NO-GO for protocol version 1)

Technical edition · [Simple edition](README-SIMPLE.md) · [Protocol](PROTOCOL.md) · [Protocol, Simple edition](PROTOCOL-SIMPLE.md) · [Outcome record](s0/S0-OUTCOME.json) · [Lead's decisions](s0/LEAD-DECISIONS.md) · [Lead's decisions, Simple edition](s0/LEAD-DECISIONS-SIMPLE.md)

Step S0 of the physics-source protocol, version 1, ended on 1 December 2026 in NO-GO. S0 was a feasibility step with a go/no-go rule fixed in advance: one simulator had to produce at least 128 simulated bodies whose walks pass a realism gate. The best simulator produced 11 (8 by a stricter count). Steps S1 to S6 were not started, no forecast model was trained on simulated walks, and the measured test group was never opened.

Every walk value in this file is simulated: it is computed from a body model in a physics engine and is not a measurement of a person. The limits of the gate come from recordings of the 18 training people and from the gait literature. This file makes no statement about measured people. Where this text and a record disagree, the record governs. The records are in [`s0/`](s0/). [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json) gathers the outcome, names the record behind each number and gives the sha256 of each record.

## 1. What the track set out to test

The project trains movement models on three kinds of recordings: neural recordings, muscle recordings (surface EMG, the electrical activity of muscle recorded at the skin; it is not a nerve recording) and measured motion. Physics simulation is planned as a fourth source of training data: walking computed with a musculoskeletal model (bones, joints and muscles) in a physics engine.

Protocol version 1 asked one question ([`PROTOCOL.md`](PROTOCOL.md), section 1): whether walking simulated with musculoskeletal models, over many simulated bodies, lowers the error of a walking-force forecast for measured people who were never used before. The forecast covers the next 100 ms of one force plate: its impulse (force summed over time) and whether a new load starts on an empty plate. The comparison would have been against the same model trained on measured walks only, with the same number of training updates and tuned configurations.

Step S0 did not reach that question. It tested the precondition described next.

## 2. Step S0 was a go/no-go fixed in advance

A generator is a method that produces simulated walks. Three generators count toward the rule: G4, G1 and G1-cal (section 3). Bodies come from a table of 1,024 simulated bodies that vary ten factors: stature, body mass index, thigh-to-shank ratio, foot length, pelvis width, muscle strength, muscle maximum shortening velocity, foot-floor contact time constant, friction and a walking-speed factor ([`ALLOCATION.json`](ALLOCATION.json)). Each body gets three walks of 12 s.

The rule ([`PROTOCOL.md`](PROTOCOL.md), section 7.7; [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), field `go_no_go`):

- A walk passes if it meets every per-walk criterion of the realism gate (table in section 3.2) over its steady part, from 2 s to the end.
- A body passes if at least 2 of its 3 walks pass.
- A generator passes with at least 128 passing bodies whose passing walks meet the corpus criteria and that cover at least 80% of every factor range.
- If neither G4 nor G1 passes, G1-cal is tried once. If it also fails, the work stops, the test group stays sealed and the negative result is published.

The gate file was frozen on 27 November 2026 at 14:56 UTC (sha256 `89c9e3e8…`), before any G4 walk had been judged. Its data-derived limits come from plates 1 and 2 of the 18 training people (54 walks), widened by 10%.

## 3. The outcome is NO-GO

| Generator | What it is | Passing bodies (simulated) | Needed |
| --- | --- | --- | --- |
| G4 | Muscle-driven tracking of recorded reference walks of training people | 11 of 600; 8 if a repeated reference is counted once | 128 |
| G1 | Reflex controller whose gains are found by an evolution-strategy search | 0: the nominal body never walked for 12 s | 128 |
| G1-cal | G1 with the gate's targets added to the search objective, one try | 0: the nominal body never walked for 12 s | 128 |

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `outcome`; [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `decision`; [`s0/GENERATORS-PASSED.json`](s0/GENERATORS-PASSED.json).

### 3.1 G4: one table run

G4 was run once, on bodies B0000 to B0599 with setting B52 in MuJoCo 3.17.0: 600 bodies, 1,800 walks of 12 s, 5.71 core-hours. The last walk finished on 28 November 2026 at 00:41 UTC, 10.88 hours into G4's 48-hour time box.

- 1,089 of the 1,800 walks lasted 12 s. The other 711 fell.
- 97 walks passed every per-walk criterion.
- 516 bodies had no passing walk, 73 had one, 9 had two and 2 had three. By the protocol's rule 11 bodies pass.
- The protocol's hash rule, which assigns reference walks to bodies, drew the same reference for two of a body's three walks in 33 of the 600 bodies. The controller is deterministic, so such a pair is one walk counted twice. Counting it once leaves 8 passing bodies: B0110, B0118 and B0230 pass only through a repeated reference.
- The passing walks use references of 13 of the 18 training people.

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

**Corpus criteria.** These are judged over the plate rows of the passing walks of the 11 passing bodies: 4,022 simulated rows in 49 traversals (a traversal is one pass over the plates). One of the two criteria is met.

| Corpus criterion | Limit | Simulated value | Met |
| --- | --- | --- | --- |
| Share of loaded rows that lie inside all three force-feature ranges of the training people (5th to 95th percentile, widened by 10%; the features are the 200 ms mean force, the largest 20 ms bin and the 100 ms impulse) | at least 0.50 | 0.886 | yes |
| New-load onsets per traversal, plate 1 | 0.0 to 1.1 | 0.939 | yes |
| New-load onsets per traversal, plate 2 | 0.6 to 1.1 | 1.102 (54 onsets in 49 traversals) | no |

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `corpus_over_passing_walks_of_passing_bodies`; limits in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_generator`. The count of 54 onsets is the reviewer's figure, quoted in `S0-OUTCOME.json`; the result record holds the rate and the 49 traversals.

### 3.2 The main reasons a walk failed

BW is body weight (body mass × 9.81 m/s²). A stance is one complete period in which a foot carries 20 N or more. The medians are taken over the 1,089 walks that lasted 12 s.

| Criterion | Limit | Simulated median over lasting walks | Lasting walks failing (of 1,089) | All walks failing (of 1,800) |
| --- | --- | --- | --- | --- |
| Stance peak force | per-walk median 1.00 to 1.30 BW and 99th percentile at most 1.50 BW | median 1.284 BW; 99th percentile 1.889 BW | 871 | 1,582 |
| Stance time | median, and at least 90% of stances, within 0.3229 to 0.8307 s | no record gives it for this run | 743 | 1,454 |
| Cadence | 90 to 140 steps/min | 126.0 steps/min | 460 | 1,166 |
| Double support | 0.15 to 0.30 of the stride | 0.255 | 251 | 804 |
| Flight | both feet under 20 N in at most 0.5% of samples | not in the outcome record | 76 | 759 |
| Speed | 0.90 to 1.75 m/s | 1.100 m/s | 35 | 590 |
| No fall | pelvis above 0.6 × standing pelvis height and no floor contact other than the feet | does not apply | 0 | 711 |
| Momentum closure | within 0.5% | not in the outcome record | 0 | 302 |
| Tracking residual | residual force RMS at most 0.05 BW | 0.0458 BW | 0 | 302 |

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `failed_criteria_counts_over_all_walks`, `failed_criteria_counts_over_walks_lasting_12_s` and `medians_over_walks_lasting_12_s`; limits in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_walk`.

Stance peak force is the first reason. The simulated feet land harder than the gate allows: the per-walk 99th percentile of the stance peak is above its 1.50 BW limit in more than three quarters of the lasting walks (its 25th percentile over walks is 1.543 BW), and the per-walk median peak has its 75th percentile at 1.446 BW, above the 1.30 BW limit. Of the lasting walks that fail exactly one criterion, 204 fail the peak force, 50 the stance time, 14 double support and 1 cadence.

Stance time is the second reason. No committed record holds the stance-time median of the table run. The nearest record is the same setting and controller on the 64 development bodies, where the simulated median over 116 lasting walks is 0.6215 s, inside the limits ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), run `C01-b52-dev64-baseline`). The criterion also requires at least 90% of a walk's stances to lie inside the limits; the records do not say which part of the criterion failed.

Two further readings of the diagnostics, which are arithmetic on the recorded failures and not gate results:

- With the peak-force criterion left out, 60 bodies would have two walks that fail nothing else. With stance time left out as well, 148. The rule needs 128 with every criterion kept.
- Falls rise with the speed factor: 80.2% of walks last in the lowest third of the speed-factor range, 62.7% in the middle third and 38.7% in the highest third. By stature third, 68.3%, 60.5% and 52.7% of walks last, and the passing bodies number 10, 1 and 0.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator.G4.diagnostics`; [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `only_failed_criterion_counts`.

### 3.3 G1 and the one G1-cal try

G1 is the Song-Geyer reflex controller with its 46 gains searched by CMA-ES, an evolution-strategy search. It never walked the nominal (standard) body for 12 s: the best survival was 3.1 s at the cap of 6,000 rollouts and 4.18 s at 16 times the cap. A rollout is one simulated trial of a gain set. Nine walks were judged and none passed; all nine fail the no-fall criterion. They were judged with the earlier gate file for plates 1 to 4; the no-fall criterion does not depend on the plates. Table bodies start from the nearest solved body, and no body was solved, so no table body was run. G1 used 3.84 core-hours.

G1-cal was tried once: 6,000 rollouts on the nominal body. Its plan record was written while the G4 table run was still going and allowed the try only if G4 did not meet its rules. The best rollout lasted 3.83 s and fails seven criteria (no fall, speed, cadence, peak force, stance time, double support and flight). No table body was run. The objective of this try was length-first: J = t + 0.009 s × Q, where t is the rollout length in steps of 10 ms and Q, between 0 and 1, scores speed, effort and the gate's targets. A longer rollout therefore always scores higher, and the gate's targets act only among rollouts of equal length, in particular among those that last 12 s. No rollout lasted 12 s.

An earlier G1-cal run was made before G4 was judged, with an objective that could reward falling early. Its best rollout lasted 0.99 s. By lead decision 2 it is reported and not counted as the one try.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator` (the G1 numbers come from private records of the track that this file names; they are not in the repository); [`s0/G1CAL-PROPER-TRY-PLAN.json`](s0/G1CAL-PROPER-TRY-PLAN.json); [`s0/G1CAL-PROPER-TRY.json`](s0/G1CAL-PROPER-TRY.json).

### 3.4 Generators that were not judged

G3c (a legs-and-torso body model driven by the G4 controller) runs only if G4 passes, so no G3c walk was made. G3f (a full-body model driven by the G4 controller) and the optional SLIP control (spring-mass walking) were not run. G2 (a published reinforcement-learning walking policy) was not judged and stands outside the go/no-go by lead decision 9. None of the four counts toward the 128 bodies. Record: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `generators`.

## 4. What was not done because of the NO-GO

- Steps S1 to S6 were not started. The binding file was not committed, and there is no simulated training corpus, no fit, no test and no forecast score. No model weights were trained and nothing was downloaded for these steps.
- The measured test group was never bound, downloaded or read by this track: 0 of its bytes were opened. It is the group of 10 people (30 walks) that the walking-scale allocation reserves for physics-source. The walking-scale track reports that it read only header bytes of these people's files and no sample byte. This result assigns the group to no other use.

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `test_group` and `steps_after_s0`; [`s0/S0-PART-0F-RECORD.json`](s0/S0-PART-0F-RECORD.json); [`../walking-force-scale/ALLOCATION.json`](../walking-force-scale/ALLOCATION.json) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md) for the group and the header reads.

## 5. Departures from the protocol that this result has to name

A separate reviewer read the first table run and its records before lead decision 11 and accepted them with ten minor problems. The verdict is a private record; `S0-OUTCOME.json` gives its sha256 (`1658d882…`) and quotes what a published negative result must say (block `review_of_the_first_table_run`).

**The G4 controller as built is not the controller of protocol section 7.5.** The protocol describes proportional-derivative joint targets that give joint torques, followed by static optimisation of 80 muscle excitations, with a pelvis residual (an external force and moment that no muscle produces) capped at 10% of body weight. The controller that was judged solves one bounded least-squares problem every 10 ms for the 80 muscle activations and the 6 residual components together, with foot-placement feedback. Its residual force caps are 3%, 3% and 2.5% of body weight (forward, lateral, vertical): half of the 6%, 6% and 5% of its earlier design, and below the protocol's 10%. `S0-OUTCOME.json` words this as "half the protocol caps"; the values here are those of [`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), [`s0/g4c_control.py`](s0/g4c_control.py) and [`s0/G4-SETTING-B52.json`](s0/G4-SETTING-B52.json).

**The residual sat at its cap.** In the passing walks the residual was at one of its caps in a median of 97.6% of control steps. This is the reviewer's own count, quoted in `S0-OUTCOME.json`; no committed record holds it. With these caps the residual force stays within 5% of body weight at every step (`g4c_control.py`), the gate's limit on its root mean square, so a lasting walk of this controller meets the tracking-residual criterion by construction (0 of 1,089 failed it).

**References came from 54 walks.** The track's binding file, which step S1 would have committed, lists 159 candidate reference walks. References exist only for the 54 walks of the 18 training people, so the run applied the hash rule to those 54 ([`s0/G4-GENERATION-PLAN.json`](s0/G4-GENERATION-PLAN.json), block `protocol_run`).

**Both body counts apply:** 11 by the protocol's rule and 8 with a repeated reference counted once (section 3.1).

**One run, early in the time box.** The judged run ended 10.88 hours into the 48-hour box. Setting B52 was engineered on the nominal body with each attempt judged by the frozen gate, and was chosen over setting B53 by a pilot on 64 development bodies judged with the same gate (1 passing body against 0); the choice rule was written before the pilot ([`s0/G4-PILOT.json`](s0/G4-PILOT.json)).

**The G1-cal objective was length-first** (section 3.3).

**Lead decisions that depart from the protocol** ([`s0/LEAD-DECISIONS.md`](s0/LEAD-DECISIONS.md)). The review says decisions 2, 4, 7 and 8 and the controller as built need protocol version 2, and that decision 3 belongs there too.

| Decision | Departure |
| --- | --- |
| 2 | The early G1-cal run is not counted; one further try was made with a corrected objective. The protocol allows one G1-cal try, run only after G4 and G1 fail. |
| 3 | The gate uses plates 1 and 2 only, the plates the walking-scale adapter scores. The gate file for plates 1 to 4, frozen earlier, is kept as a record and judges nothing. |
| 4 | Three engineered changes to the body-scaling engine: an exact thigh and shank split at constant leg length, muscle length ranges scaled by a per-muscle median length ratio, and the maximum shortening velocity written in MuJoCo's unit. |
| 7 | A static-trial height more than 10% from the marker estimate of stature is replaced by the marker estimate. This applies to 1 of the 18 training people; for a second, a recorded 164.5 is read as centimetres. |
| 8 | Marker variant K reads heel and toe markers ending at or before 160 ms before the issue time, not the 100 ms of protocol section 6. |

## 6. The interrupted further attempt is development only

Lead decision 11 allowed one further engineering attempt on the G4 controller inside the time box, on development bodies only; it ran on 28 November 2026 from 01:18 to 02:53 UTC and then stopped: the work was interrupted for a reason unrelated to any result (the lead's statement in decision 12). By then 26 development runs and one regression run existed, no setting had been frozen, and no confirmation walk or table-body walk had been made; work resumed only after both limits of decision 11 had passed, so decision 12 closed the box and the first run's result stands. These runs support no claim: the best had 3 passing bodies of 16, where the first run's controller had none on the same 16 and 1 on all 64 development bodies, and it is the best of 26 runs chosen with gate verdicts in view.

Record: [`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json); [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `time_box` and `development_attempt`.

## 7. Limits of the result

- The result says that the G4 controller as built, in one judged run made 10.88 hours into its 48-hour time box, did not produce 128 gate-passing bodies among these 600 simulated bodies, and that the reflex controllers G1 and G1-cal did not walk the nominal body for 12 s within their rollout limits. The time box then ended without a further judged run.
- The result does not say that simulation cannot serve as a training source, that muscle-driven tracking cannot pass this gate, or that simulated walks would or would not improve the forecast. The protocol's question was not tested.
- G4 did not use up its time box: the last run inside it finished 13.08 hours into it, and the rest passed with no run. The G4 of protocol section 7.5 was not the controller judged (section 5). One code check of 110 s on 8 development bodies was run on 1 December 2026, after the box had ended; it was used for no choice and changes no result (decision 12).
- The counts come from one run of a deterministic controller on one body table with one setting. They carry no estimate of how another setting, body table or reference pool would fare.
- The judge counts every complete loaded period of a foot as one stance and one step, with no minimum duration ([`s0/gate_apply.py`](s0/gate_apply.py)). A brief loss of contact inside a stance therefore gives two short stances and a higher cadence. The records do not say how many cadence and stance-time failures arise this way.
- The plate 2 onset criterion was missed narrowly: 54 onsets in 49 traversals against a maximum of 1.1 per traversal; 53 would have met it. The body count is the binding failure.
- Two inputs of the gate file (the training people's body descriptors and the laboratory facts) and the source records of G1 are private records named by sha256. The gate limits cannot be recomputed from the repository alone.

## 8. What a later version would have to change

Decision 12 allows the track to resume only as a new protocol version with its own admission by a separate reviewer. The review of the first run, as quoted in `S0-OUTCOME.json`, requires:

- Protocol version 2 states the G4 controller as built and carries decisions 2, 3, 4, 7 and 8. A revision of the binding file cannot carry them, because protocol section 4 limits the binding to seven items and lets it add no rule.
- A further run has its own plan record committed first.
- A pass from a further run on these bodies is a pass chosen after a judged run and has to say so.
- The one G1-cal try is spent.

The run records point to the engineering a later version would have to change. These are readings of diagnostics, not gate results:

- Landing force first, then stance time (section 3.2).
- Falls at the higher speed factors, and tall bodies: stature coverage is 0.561, with 10, 1 and 0 passing bodies by stature third.
- The reference pool: references for the 105 further candidate walks, and an assignment rule that cannot give a body the same reference twice.
- The residual: its caps, a criterion that this controller can fail, and a controller that does not sit at its cap in nearly every step.
- The stance rule of the judge and any other gate change, fixed before a new walk is judged and declared as a rule chosen after these results.

## 9. The walking-scale protocol has since been committed and published

Section 4 of [`PROTOCOL.md`](PROTOCOL.md) and section 5 of [`PROTOCOL-SIMPLE.md`](PROTOCOL-SIMPLE.md) say: "When this version was written, the walking-scale protocol was not yet committed." They also place that protocol on a branch named `walking-scale-protocol`. Both statements are out of date. The physics-source protocol files are pinned by sha256 in `S0-OUTCOME.json` and are not edited. The walking-scale protocol has since been committed and published, and its results are on the main branch: [`../walking-force-scale/PROTOCOL.md`](../walking-force-scale/PROTOCOL.md) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md).

## 10. Records

| Record in [`s0/`](s0/) | What it holds |
| --- | --- |
| `S0-OUTCOME.json` | The outcome, each number with the record it is copied from, and the sha256 of every record |
| `FEASIBILITY.json` | The go/no-go as recorded on 28 November 2026, per-generator results and G4 diagnostics |
| `GATE-THRESHOLDS-P12.json` | The frozen gate: per-walk limits, corpus limits and the go/no-go rule |
| `G4-GENERATION-PLAN.json`, `G4-PILOT.json`, `G4-GENERATION-RESULT.json`, `BODY-PASS-REGISTER.json` | Plan, pilot, result and per-body register of the G4 table run |
| `G4C-ENGINEERING.json`, `G4-SETTING-B52.json`, `g4c_control.py` | The G4 controller as built and its setting |
| `G1CAL-PROPER-TRY-PLAN.json`, `G1CAL-PROPER-TRY.json` | Objective and result of the one G1-cal try |
| `G4D-DEVELOPMENT.json` | The interrupted further attempt (development only) |
| `LEAD-DECISIONS.json`, `LEAD-DECISIONS.md`, `LEAD-DECISIONS-SIMPLE.md` | The lead's 12 decisions |
| `S0-PART-0F-RECORD.json` | State of the test group and of steps S1 onward at the feasibility record |
