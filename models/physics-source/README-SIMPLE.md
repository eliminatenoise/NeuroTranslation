# Physics-source step S0: result (NO-GO for protocol version 1)

Simple edition · [Technical edition](README.md) · [Protocol](PROTOCOL.md) · [Protocol, Simple edition](PROTOCOL-SIMPLE.md) · [Outcome record](s0/S0-OUTCOME.json) · [Lead's decisions](s0/LEAD-DECISIONS.md) · [Lead's decisions, Simple edition](s0/LEAD-DECISIONS-SIMPLE.md)

This page reports the first step of a planned test. The plan is called the physics-source protocol, version 1. It set out to find whether walking produced by a computer simulation can help train a model that forecasts the forces of real walking. The first step, called S0, was a check that had to succeed before the test itself could begin. It did not succeed. The plan calls this outcome NO-GO: the work stops, and the later steps are not carried out.

The check asked for at least 128 simulated bodies whose walks are realistic enough to pass a fixed set of checks. The best method produced 11 such bodies, or 8 by a stricter way of counting. Step S0 ended on 1 December 2026. Steps S1 to S6 were not started. No forecasting model was trained on simulated walks. The group of real people set aside for the final test was never opened.

Three points apply to the whole page.

- Every walk described here is simulated. A simulated walk is computed by a program from a model of a body. It is not a recording of a person, so every number that describes a walk is a simulated value.
- The limits that a simulated walk had to meet were worked out from recordings of 18 people whose data the project already uses for training (the training people), and from published research on walking. Beyond stating those limits, this page says nothing about real, measured people.
- Every number is copied from a record file, and each group of numbers names its file. If this page and a record disagree, the record is right. The records are in the folder [`s0/`](s0/). The file [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json) gathers the outcome and names the record behind each number. It also gives the sha256 of each record. A sha256 is a checksum: a short code computed from a file that changes if the file changes, so it shows that a file is still the one that was recorded.

## 1. What the track set out to test

The project builds models of movement and trains them on recordings. It has three kinds of recordings: recordings of nerve-cell activity (neural recordings), recordings of muscle activity, and recordings of how bodies move (measured motion). The muscle recordings are surface EMG, the electrical activity of a muscle picked up by sensors on the skin. EMG shows what a muscle is doing. It is not a recording from a nerve.

The project plans a fourth kind of training data: physics simulation. Here a program holds a model of a body with bones, joints and muscles, called a musculoskeletal model. A physics engine, a program that applies the laws of mechanics step by step, works out how that body moves and which forces act on it, including the force between the feet and the floor.

Protocol version 1 asked one question ([`PROTOCOL.md`](PROTOCOL.md), section 1). Suppose a model that forecasts walking forces is trained once on measured walks only, and once more with simulated walks of many simulated bodies added. Both are then tested on measured people who were never used before. The question was whether the model trained with the added simulated walks makes smaller errors.

The forecast concerns a force plate, a plate in the floor that measures the force of a foot stepping on it. The model forecasts the next 100 milliseconds (one tenth of a second) on one plate. It forecasts the impulse, which is the force added up over that time, and whether a foot newly lands on a plate that was empty. To keep the comparison fair, both models would have had the same number of training updates and the same number of tuned configurations (the same number of settings tried).

Step S0 did not reach this question. It tested something that had to hold first, which the next section describes.

## 2. Step S0 was a go/no-go fixed in advance

A go/no-go is a rule written before the work is done. It says which result lets the work continue (go) and which result stops it (no-go). Because the rule is written first, it cannot be adjusted afterwards to fit the results.

Some words used on this page:

- **Generator.** A method that produces simulated walks. Three generators count toward the rule. They are called G4, G1 and G1-cal, and section 3 describes each.
- **Body.** One simulated body. The protocol has a table of 1,024 simulated bodies. They differ in ten properties, called factors: stature (standing height), body mass index (weight in relation to height), the ratio of thigh length to shank (lower leg) length, foot length, pelvis width, muscle strength, the greatest speed at which muscles can shorten, how quickly the contact between foot and floor responds (the contact time constant), the friction between foot and floor, and a factor that sets the walking speed. The table is in [`ALLOCATION.json`](ALLOCATION.json).
- **Walk.** Each body walks three times, for 12 seconds each time.
- **Realism gate.** A fixed set of checks that a simulated walk must pass before it may be used for training. Each check is called a criterion. Section 3.2 lists them.

The rule comes from [`PROTOCOL.md`](PROTOCOL.md), section 7.7, and is repeated in the gate file [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), field `go_no_go`. It has four parts.

1. A walk passes if it meets every criterion of the realism gate. The criteria are applied to the steady part of the walk, from 2 seconds to the end. The first 2 seconds are left out.
2. A body passes if at least 2 of its 3 walks pass.
3. A generator passes if it has at least 128 passing bodies and two further conditions hold. First, the passing walks taken together must meet two more checks, called the corpus criteria (a corpus is a collection of data used for training). Second, the passing bodies must be spread out: for each of the ten factors, they must cover at least 80% of the range that the table covers.
4. If neither G4 nor G1 passes, G1-cal is tried once. If G1-cal also fails, the work stops, the test group stays sealed and the negative result is published. This page is that publication.

The gate was frozen on 27 November 2026 at 14:56 UTC. Frozen means that it was written to a file that is not changed afterwards. This was before any G4 walk had been judged. The sha256 of the gate file begins `89c9e3e8`. The limits that come from data were worked out from two force plates (plates 1 and 2) in the 54 recorded walks of the 18 training people, and each limit was then widened by 10%.

## 3. The outcome is NO-GO

No generator came near 128 passing bodies.

| Generator | What it is, in plain words | Passing bodies (simulated) | Needed |
| --- | --- | --- | --- |
| G4 | A simulated body follows a recorded walk of a training person, driven by its own simulated muscles | 11 of 600, or 8 if a walk that was made twice is counted once | 128 |
| G1 | A simulated body is driven by reflex rules, and a search looks for settings with which it walks | 0: the standard body never walked for 12 seconds | 128 |
| G1-cal | The same as G1, with the gate's targets added to what the search aims for; one try | 0: the standard body never walked for 12 seconds | 128 |

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `outcome`; [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `decision`; [`s0/GENERATORS-PASSED.json`](s0/GENERATORS-PASSED.json).

### 3.1 G4: one table run

G4 starts from a recorded walk of a training person, called a reference walk. It makes a simulated body follow that movement with its own simulated muscles. A part of the program called the controller decides, every 10 milliseconds, how strongly each of the 80 leg muscles is switched on. Because the simulated body differs from the person who was recorded, the result is a new simulated walk on a new body.

G4 was run once on the first 600 bodies of the table (B0000 to B0599), with one fixed group of settings named B52, in the physics engine MuJoCo 3.17.0. This gave 1,800 walks of 12 seconds each. The computing took 5.71 core-hours (one core-hour is one processor core working for one hour). G4 had a time allowance of 48 hours, called its time box. The last walk finished on 28 November 2026 at 00:41 UTC, 10.88 hours into the time box.

The results of that run, all simulated:

- 1,089 of the 1,800 walks lasted the full 12 seconds. In the other 711 the body fell.
- 97 walks passed every criterion.
- 516 bodies had no passing walk, 73 had one, 9 had two and 2 had three. A body needs two passing walks, so 9 + 2 = 11 bodies pass by the protocol's rule.
- The stricter count is 8. The protocol picks the reference walk for each walk by a fixed mechanical rule (a hash rule) that nobody can steer. In 33 of the 600 bodies this rule picked the same reference walk for two of the body's three walks. The controller is deterministic: the same inputs always give the same result. Those two walks are therefore identical, one walk counted twice. Three of the 11 bodies (B0110, B0118 and B0230) pass only because of such a pair. If the pair is counted as one walk, 8 bodies pass.
- The passing walks follow reference walks of 13 of the 18 training people.

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json); [`s0/BODY-PASS-REGISTER.json`](s0/BODY-PASS-REGISTER.json) for the repeated reference walks; [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `g4` and `time_box`.

**Coverage.** The rule asks that the passing bodies be spread over the table: for each factor they must cover at least 80% (0.80) of the range. A value of 0.561 for stature means that the 11 passing bodies span 56.1% of the range of statures in the table. The 11 passing bodies reach 0.80 for 5 of the 10 factors. The rule needs all 10.

| Factor | Share of the range covered | At least 0.80 |
| --- | --- | --- |
| Stature (standing height) | 0.561 | no |
| Body mass index | 0.933 | yes |
| Thigh-to-shank ratio | 0.869 | yes |
| Foot length | 0.852 | yes |
| Pelvis width | 0.887 | yes |
| Muscle strength | 0.729 | no |
| Greatest muscle shortening speed | 0.971 | yes |
| Contact time constant | 0.713 | no |
| Friction | 0.656 | no |
| Speed factor | 0.753 | no |

Record: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `coverage`.

**Corpus criteria.** These two checks look at the passing walks of the 11 passing bodies taken together. The walks are cut into plate rows, the form in which the forecasting model sees its data: one row is one moment on one force plate. A traversal is one pass of the walker over the plates. The passing walks give 4,022 simulated rows in 49 traversals.

The first check compares three force features of each row with the same features in the training people's rows. The features are the mean force over 200 milliseconds, the largest value among bins of 20 milliseconds, and the impulse over 100 milliseconds. For each feature the gate holds a range, from the 5th to the 95th percentile of the training people's rows, widened by 10%. (The 5th percentile is the value below which 5% of the rows lie.) At least half of the simulated rows in which the plate carries load must lie inside all three ranges at once. The share was 0.886, so this check is met.

The second check counts how often a foot newly lands on a plate in one traversal. For plate 1 the allowed range is 0.0 to 1.1 and the simulated value was 0.939, which is met. For plate 2 the allowed range is 0.6 to 1.1 and the simulated value was 1.102: 54 landings in 49 traversals. This is just above the limit, so the check is not met.

| Corpus criterion | Limit | Simulated value | Met |
| --- | --- | --- | --- |
| Share of loaded rows inside all three force ranges | at least 0.50 | 0.886 | yes |
| New landings per traversal, plate 1 | 0.0 to 1.1 | 0.939 | yes |
| New landings per traversal, plate 2 | 0.6 to 1.1 | 1.102 (54 in 49 traversals) | no |

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `corpus_over_passing_walks_of_passing_bodies`; the limits are in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_generator`. The count of 54 landings is the reviewer's figure, quoted in `S0-OUTCOME.json`; the result record holds the rate and the 49 traversals.

### 3.2 The main reasons a walk failed

Some words for this section:

- **BW** is body weight: body mass multiplied by 9.81 m/s². Forces are given as a share of body weight so that light and heavy bodies can be compared.
- A **stance** is one unbroken period in which a foot carries 20 newtons or more, that is, one period in which the foot is on the floor.
- The **stance peak force** is the largest force a foot carries during one stance.
- **Cadence** is the number of steps per minute.
- **Double support** is the part of a stride in which both feet are on the floor.
- The **median** is the middle value: half of the values lie below it and half above. The **99th percentile** is the value below which 99% of the values lie, so it describes the hardest landings of a walk.
- The **residual** is an outside push on the pelvis that no muscle produces. It helps the simulated body keep its balance, in the way a steadying hand would. Section 5 says more about it.

The table lists every criterion of the gate. The medians are taken over the 1,089 walks that lasted 12 seconds. The two columns on the right count how many walks failed each criterion. A walk can fail several criteria at once.

| Criterion | Limit | Simulated median over lasting walks | Lasting walks failing (of 1,089) | All walks failing (of 1,800) |
| --- | --- | --- | --- | --- |
| Stance peak force | the walk's median peak between 1.00 and 1.30 BW, and its 99th percentile at most 1.50 BW | median peak 1.284 BW; 99th percentile 1.889 BW | 871 | 1,582 |
| Stance time | the walk's median stance time, and at least 90% of its stances, between 0.3229 and 0.8307 seconds | no record gives it for this run | 743 | 1,454 |
| Cadence | 90 to 140 steps per minute | 126.0 steps per minute | 460 | 1,166 |
| Double support | 0.15 to 0.30 of the stride | 0.255 | 251 | 804 |
| Flight | both feet under 20 newtons in at most 0.5% of the samples | not in the outcome record | 76 | 759 |
| Speed | 0.90 to 1.75 m/s | 1.100 m/s | 35 | 590 |
| No fall | the pelvis stays above 0.6 times its standing height, and nothing but the feet touches the floor | does not apply | 0 | 711 |
| Momentum closure (the total floor force balances body weight and the change in the body's vertical momentum) | within 0.5% | not in the outcome record | 0 | 302 |
| Tracking residual | the average size of the residual force at most 0.05 BW | 0.0458 BW | 0 | 302 |

Records: [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), blocks `failed_criteria_counts_over_all_walks`, `failed_criteria_counts_over_walks_lasting_12_s` and `medians_over_walks_lasting_12_s`; the limits are in [`s0/GATE-THRESHOLDS-P12.json`](s0/GATE-THRESHOLDS-P12.json), block `per_walk`. The average used for the residual is the root mean square (RMS), an average that gives large values more weight.

The stance peak force is the first reason. The simulated feet land harder than the gate allows. Two figures show this. The 99th percentile of the peak force, which may be at most 1.50 BW, is above that limit in more than three quarters of the lasting walks: a quarter of the walks have a value below 1.543 BW, and the other three quarters lie above it. The median peak force, which may be at most 1.30 BW, is above 1.446 BW in a quarter of the lasting walks. Among the lasting walks that fail exactly one criterion, 204 fail the peak force, 50 the stance time, 14 double support and 1 cadence.

The stance time is the second reason. No record in the repository holds the median stance time of the 600-body run. The nearest record is a run of the same controller with the same settings on 64 other bodies of the table, kept for development. There the simulated median stance time over 116 lasting walks is 0.6215 seconds, which lies inside the limits ([`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json), run `C01-b52-dev64-baseline`). The criterion also asks that at least 90% of a walk's stances lie inside the limits. The records do not say which of the two parts of the criterion failed.

Two more readings come from the diagnostics. They are arithmetic on the recorded failures and not results of the gate.

- If the peak-force criterion is left out, 60 bodies have two walks that fail nothing else. If the stance-time criterion is left out as well, the number is 148. The rule needs 128 with every criterion kept, so these figures only show how much each criterion weighs.
- More walks end in a fall when the speed factor is higher. In the lowest third of the speed-factor range, 80.2% of the walks last 12 seconds; in the middle third 62.7%; in the highest third 38.7%. Taller bodies also do worse. By thirds of the stature range, from shortest to tallest, 68.3%, 60.5% and 52.7% of the walks last, and the passing bodies number 10, 1 and 0.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator.G4.diagnostics`; [`s0/G4-GENERATION-RESULT.json`](s0/G4-GENERATION-RESULT.json), block `only_failed_criterion_counts`.

### 3.3 G1 and the one G1-cal try

G1 does not follow a recorded walk. It uses a published controller (the Song-Geyer reflex controller) in which each muscle is driven by reflex rules that respond to signals from the simulated body. The controller has 46 numbers, called gains, that set the strength of the reflexes. A search method called CMA-ES tries groups of gain sets, keeps the better ones and varies them, looking for gains with which the body walks. One simulated trial of one gain set is called a rollout.

The search starts with the standard body of the model, called the nominal body. G1 never made the nominal body walk for 12 seconds. The longest it stayed up was 3.1 seconds when the search reached its cap of 6,000 rollouts, and 4.18 seconds when the search was given 16 times as many. Nine walks were judged and none passed; in all nine the body fell. These nine were judged with an earlier gate file that uses plates 1 to 4; the no-fall criterion does not depend on the plates. The bodies of the table are meant to start from the gains of the nearest body that already walks. No body walked, so no body of the table was run. G1 used 3.84 core-hours.

G1-cal is the protocol's last resort: the same search, with the gate's targets added to what the search aims for. It was tried once, with 6,000 rollouts on the nominal body. The plan for this try was recorded while the G4 run was still going, and it allowed the try only if G4 did not meet its rules. The best rollout lasted 3.83 seconds and fails seven criteria (no fall, speed, cadence, peak force, stance time, double support and flight). No body of the table was run.

The score that this search tried to raise, called its objective, put length first. Written out, it was J = t + 0.009 s × Q. Here t is the time the body stayed up, counted in steps of 10 milliseconds, and Q is a number between 0 and 1 that scores speed, effort and the gate's targets. Because the second part is never more than 0.009 seconds, a rollout that lasts longer always scores higher. The gate's targets decide only between rollouts of equal length, in particular between rollouts that last the full 12 seconds. No rollout lasted 12 seconds.

An earlier G1-cal run had been made before G4 was judged. Its objective could give a higher score to a body that fell early. Its best rollout lasted 0.99 seconds. By lead decision 2 this run is reported and is not counted as the one try.

Records: [`s0/FEASIBILITY.json`](s0/FEASIBILITY.json), block `per_generator`; [`s0/G1CAL-PROPER-TRY-PLAN.json`](s0/G1CAL-PROPER-TRY-PLAN.json); [`s0/G1CAL-PROPER-TRY.json`](s0/G1CAL-PROPER-TRY.json). The G1 numbers come from private records of the track, which `FEASIBILITY.json` names. Those records are not in the repository.

### 3.4 Generators that were not judged

The protocol names four more generators. None of them counts toward the 128 bodies.

- G3c is a body model with legs and a torso, driven by the G4 controller. It runs only if G4 passes, so no G3c walk was made.
- G3f is a full-body model driven by the G4 controller. It was not run.
- SLIP is an optional control that models walking as a mass on springs. It was not run.
- G2 is a published walking controller trained by reinforcement learning (trial and error in simulation). It was not judged, and by lead decision 9 it stands outside the go/no-go.

Record: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), block `generators`.

## 4. What was not done because of the NO-GO

The steps after S0 depend on a generator that passes. None passed, so none of these steps was started.

- Steps S1 to S6 were not started. The binding file, which fixes the last details before the test, was not committed. No simulated training corpus was built. No model was fitted or tested, and there are no forecast scores. No model weights (the numbers a trained model consists of) were produced, and nothing was downloaded for these steps.
- The measured test group was never bound, downloaded or read by this track. It opened 0 bytes of the group's files. The test group is the group of 10 people (30 walks) that another track of the project, the walking-scale track, set aside for physics-source in its allocation. The walking-scale track reports that it read only the header bytes at the start of these people's files and no sample of their recordings. This result assigns the group to no other use.

Records: [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `test_group` and `steps_after_s0`; [`s0/S0-PART-0F-RECORD.json`](s0/S0-PART-0F-RECORD.json); [`../walking-force-scale/ALLOCATION.json`](../walking-force-scale/ALLOCATION.json) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md) for the group and the header reads.

## 5. Departures from the protocol that this result has to name

A separate reviewer, who had not done the work, read the first G4 run and its records before lead decision 11 was taken. The reviewer accepted them and listed ten minor problems. The reviewer's verdict is a private record. `S0-OUTCOME.json` gives its sha256, which begins `1658d882`, and quotes what the verdict says a published negative result must state (block `review_of_the_first_table_run`). This section states those things.

**The G4 controller that was built is not the controller the protocol describes.** The protocol (section 7.5) describes two stages. First, a rule works out the turning force (torque) each joint needs to follow the reference walk. Second, a calculation chooses the activations of the 80 muscles that produce those torques with the least total activation (the sum of the squared activations). The protocol also allows a residual, the outside push on the pelvis that no muscle produces, of up to 10% of body weight. The controller that was judged works differently. Every 10 milliseconds it solves one combined problem that chooses the 80 muscle activations and the 6 parts of the residual (three forces and three turning moments) together. It also adjusts where the swinging foot is placed to keep balance.

**The residual was allowed less force than the protocol permits.** The residual force was limited to 3% of body weight forward, 3% sideways and 2.5% vertically. These limits, called caps, are half of the 6%, 6% and 5% of the controller's earlier design, and they are below the protocol's 10%. `S0-OUTCOME.json` describes them as "half the protocol caps". The values given here are those of [`s0/G4C-ENGINEERING.json`](s0/G4C-ENGINEERING.json), the controller code [`s0/g4c_control.py`](s0/g4c_control.py) and the settings file [`s0/G4-SETTING-B52.json`](s0/G4-SETTING-B52.json).

**The residual sat at its cap.** In the walks that passed, the residual was at one of its caps in 97.6% of the control steps (the median over the passing walks). In nearly every control step, at least one part of the push was therefore as large as it was allowed to be. This figure is the reviewer's own count, quoted in `S0-OUTCOME.json`. No record in the repository holds it. One consequence follows. With these caps the residual force stays within 5% of body weight at every step (`g4c_control.py`), and 5% of body weight is also the gate's limit for the average residual. A walk of this controller that lasts 12 seconds therefore meets the tracking-residual criterion by the way the controller is built: 0 of the 1,089 lasting walks failed it.

**The reference walks came from 54 walks, not 159.** The track's binding file, which step S1 would have committed, lists 159 candidate reference walks. Reference walks had been prepared only for the 54 walks of the 18 training people, so the run chose among those 54 ([`s0/G4-GENERATION-PLAN.json`](s0/G4-GENERATION-PLAN.json), block `protocol_run`).

**Both body counts apply.** 11 bodies pass by the protocol's rule, and 8 pass if a walk that was made twice is counted once (section 3.1).

**There was one run, early in the time box.** The judged run ended 10.88 hours into the 48-hour time box. The settings B52 were developed on the nominal body, and each attempt during that development was judged with the frozen gate. B52 was then chosen over a second group of settings, B53, by a trial run (a pilot) on 64 bodies of the table kept for development, judged with the same gate. In the pilot B52 had 1 passing body and B53 had none. The rule for choosing between them was written before the pilot ([`s0/G4-PILOT.json`](s0/G4-PILOT.json)).

**The G1-cal objective put length first** (section 3.3).

**Some of the lead's decisions depart from the protocol.** The lead is the person responsible for the track. The lead's 12 decisions are in [`s0/LEAD-DECISIONS.md`](s0/LEAD-DECISIONS.md), with a Simple edition in [`s0/LEAD-DECISIONS-SIMPLE.md`](s0/LEAD-DECISIONS-SIMPLE.md). The review says that decisions 2, 4, 7 and 8 and the controller as built need a new version of the protocol (version 2), and that decision 3 belongs in that version too.

| Decision | How it departs from the protocol |
| --- | --- |
| 2 | The early G1-cal run is not counted, and one further try was made with a corrected objective. The protocol allows one G1-cal try, made only after G4 and G1 fail. |
| 3 | The gate uses force plates 1 and 2 only, the plates that the forecasting task scores. An earlier gate file for plates 1 to 4 is kept as a record and judges nothing. |
| 4 | Three changes were made to the program that scales the body model to each body of the table: an exact way of splitting leg length between thigh and shank, a different way of setting the length range of each muscle, and the greatest muscle shortening speed written in the physics engine's own unit. |
| 7 | A recorded body height that lies more than 10% from the height estimated from the motion-capture markers is replaced by that estimate. This applies to 1 of the 18 training people. For a second person, a recorded 164.5 is read as centimetres. |
| 8 | One variant of the model's inputs (variant K) uses heel and toe marker positions that end 160 milliseconds before the moment of the forecast or earlier, not the 100 milliseconds of protocol section 6. |

## 6. The interrupted further attempt is development only

Lead decision 11 allowed one more attempt to improve the G4 controller inside the time box, using only bodies kept for development; the attempt ran on 28 November 2026 from 01:18 to 02:53 UTC and then stopped: the work was interrupted for a reason unrelated to any result (this is the lead's statement in decision 12). By then 26 development runs and one regression run (a re-run that checks that the code still gives the earlier results) had been made, no settings had been frozen, and no confirmation walk and no walk of a table body had been made; work resumed only after both time limits of decision 11 had passed, so decision 12 closed the time box and the result of the first run stands. These runs support no claim: the best one had 3 passing bodies of 16, where the first run's controller had none on the same 16 bodies and 1 on all 64 development bodies, and it is the best of 26 runs whose settings were chosen with the gate's verdicts in view.

Records: [`s0/G4D-DEVELOPMENT.json`](s0/G4D-DEVELOPMENT.json); [`s0/S0-OUTCOME.json`](s0/S0-OUTCOME.json), blocks `time_box` and `development_attempt`.

## 7. Limits of the result

This section says what the result does and does not show.

- **What the result says.** The G4 controller as built, in one judged run made 10.88 hours into its 48-hour time box, did not produce 128 gate-passing bodies among these 600 simulated bodies. The reflex controllers G1 and G1-cal did not make the nominal body walk for 12 seconds within the number of rollouts they were allowed. The time box then ended without another judged run.
- **What the result does not say.** It does not say that simulation cannot serve as a source of training data. It does not say that a muscle-driven controller cannot pass this gate. It does not say whether simulated walks would improve the forecast or not. The protocol's question was not tested.
- **G4 did not use up its time.** The last run inside the time box finished 13.08 hours into it, and the rest of the 48 hours passed with no run. The controller that was judged is also not the G4 that protocol section 7.5 describes (section 5). One code check of 110 seconds on 8 development bodies was run on 1 December 2026, after the time box had ended. It was used for no choice and changes no result (decision 12).
- **The counts come from one run.** The controller is deterministic, and it was run once, on one table of bodies, with one group of settings. The counts give no estimate of what another group of settings, another table of bodies or another set of reference walks would produce.
- **The program that judges the walks counts every loaded period of a foot as one stance and one step, however short** ([`s0/gate_apply.py`](s0/gate_apply.py)). If a foot loses contact with the floor for a moment in the middle of a stance, the program counts two short stances and one extra step. That raises the cadence and shortens the stance times. The records do not say how many of the cadence and stance-time failures arise in this way.
- **One corpus criterion was missed narrowly.** Plate 2 had 54 new landings in 49 traversals, against a limit of 1.1 per traversal. With 53 landings the criterion would have been met. The count of passing bodies, 11 against 128, is what decides the outcome.
- **Some inputs are private.** Two inputs of the gate file (the body descriptions of the training people and the facts about the laboratory) and the source records of G1 are private records. The repository names them by sha256 only, so the gate's limits cannot be recomputed from the repository alone.

## 8. What a later version would have to change

Decision 12 says that the track can be taken up again only as a new version of the protocol, with its own admission by a separate reviewer before any test. The review of the first run, as quoted in `S0-OUTCOME.json`, sets these conditions:

- Protocol version 2 must describe the G4 controller as it was built and must contain decisions 2, 3, 4, 7 and 8. A new revision of the binding file cannot carry them, because protocol section 4 limits the binding file to seven items and does not let it add a rule.
- A further run needs its own plan record, committed before the run.
- If a further run on these bodies passes, it is a pass chosen after a judged run, and the report has to say so.
- The one G1-cal try has been used.

The run records also point to what a later version would have to change in the engineering. These points are readings of the diagnostics and not results of the gate.

- The landing force comes first, then the stance time (section 3.2).
- Falls at the higher speed factors, and tall bodies: the passing bodies cover 0.561 of the stature range, and they number 10, 1 and 0 from the shortest third to the tallest third.
- The reference walks: references for the 105 further candidate walks, and a rule for assigning them that cannot give one body the same reference twice.
- The residual: its caps, a criterion that this kind of controller can fail, and a controller whose residual is not at its cap in nearly every step.
- The stance rule of the judging program, and any other change to the gate. Such a change has to be fixed before a new walk is judged, and it has to be declared as a rule chosen after these results were known.

## 9. The walking-scale protocol has since been committed and published

Section 4 of [`PROTOCOL.md`](PROTOCOL.md) and section 5 of [`PROTOCOL-SIMPLE.md`](PROTOCOL-SIMPLE.md) say: "When this version was written, the walking-scale protocol was not yet committed." They also say that this protocol is kept on a branch (a separate line of work in the repository) named `walking-scale-protocol`. Both statements are out of date. The physics-source protocol files are not edited to correct them, because `S0-OUTCOME.json` pins each of them by its sha256. The walking-scale protocol has since been committed and published, and its results are on the main branch: [`../walking-force-scale/PROTOCOL.md`](../walking-force-scale/PROTOCOL.md) and [`../walking-force-scale/README.md`](../walking-force-scale/README.md).

## 10. Records

All of these files are in the folder [`s0/`](s0/).

| Record | What it holds |
| --- | --- |
| `S0-OUTCOME.json` | The outcome, each number with the record it is copied from, and the sha256 of every record |
| `FEASIBILITY.json` | The go/no-go as it was recorded on 28 November 2026, the results of each generator and the G4 diagnostics |
| `GATE-THRESHOLDS-P12.json` | The frozen gate: the limits for one walk, the limits for the corpus and the go/no-go rule |
| `G4-GENERATION-PLAN.json`, `G4-PILOT.json`, `G4-GENERATION-RESULT.json`, `BODY-PASS-REGISTER.json` | The plan, the pilot, the result and the body-by-body register of the G4 run on 600 bodies |
| `G4C-ENGINEERING.json`, `G4-SETTING-B52.json`, `g4c_control.py` | The G4 controller as it was built, and its settings |
| `G1CAL-PROPER-TRY-PLAN.json`, `G1CAL-PROPER-TRY.json` | The objective and the result of the one G1-cal try |
| `G4D-DEVELOPMENT.json` | The interrupted further attempt (development only) |
| `LEAD-DECISIONS.json`, `LEAD-DECISIONS.md`, `LEAD-DECISIONS-SIMPLE.md` | The lead's 12 decisions |
| `S0-PART-0F-RECORD.json` | The state of the test group and of steps S1 onward when the feasibility record was written |
