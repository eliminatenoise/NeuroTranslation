# Physics-source step S0: the lead's decisions

Simple edition · [Technical edition](LEAD-DECISIONS.md) · [Machine-readable record](LEAD-DECISIONS.json)

This page gives, in plain words, the 12 decisions that the lead of the physics-source track took during step S0. The lead is responsible for the track and decides the points that the protocol leaves open. Decisions 1 to 10 settled open points of step S0. Decision 11 allowed one further engineering attempt. Decision 12 closed step S0 with the result NO-GO: the step did not meet its rule, and the later steps were not started.

The exact wording of every decision is in the Technical edition and in the machine-readable record. Where this page differs from them, they govern. Each section below gives the decision first and then notes. The notes point to the records that the decision settles. They add no rule. Every walk value on this page is simulated. The result of step S0 is on the result page ([Simple edition](../README-SIMPLE.md), [Technical edition](../README.md)).

When the decisions were recorded:

- Decisions 1 to 10 were recorded on 27 November 2026 at 14:54:53 UTC. UTC is the world's reference time. The record says that this was before any G4 walk was generated. Trials of the G4 controller had been made by then, and decision 1 lists them. In every trial the body fell within 2.02 seconds. None was judged.
- The decisions belong to protocol version 1. That is the file `PROTOCOL.json`, whose sha256 begins `6dc2af9f`, at commit `e01ae83`.
- The record says that these decisions enter revision 2 of `BINDING.json`. That file is the track's binding file, which fixes the last details of the test before it is run.
- Decision 11 was added on 28 November 2026, after the first G4 table run. Decision 12 was added on 1 December 2026. The sections of these two decisions give their own recording times.
- On 1 December 2026, after a separate review, the Technical edition was corrected in a declared and dated edit. Its opening lines now name all 12 decisions and the earlier controller trials. One word in the note under decision 6 was changed from "measured" to "computed", because the value it describes is simulated. Its notes under decision 12 were rewritten, and a few notes marked with that date were added. The text of the decisions is unchanged. The same corrections are made on this page.

## Words used on this page

- **Step S0.** The first step of the physics-source protocol, which is the test plan of the track. Step S0 checks whether enough simulated walks are realistic enough to be used for training. Its outcome is a go (continue) or a no-go (stop). The rule that decides this is called the go/no-go. It asks for at least 128 simulated bodies that pass.
- **Parts 0a to 0f.** Step S0 was done in parts with these names.
- **Simulated.** Computed by a program from a model of a body. A simulated value is not a recording of a person.
- **Training people.** The 18 people whose recordings step S0 may use. Step S0 uses 54 recorded walks of these people.
- **Test group.** The measured people set aside for the final test. Their files stay sealed: nobody opens them until the protocol allows it.
- **Generator.** A method that produces simulated walks. The decisions name these generators:
  - G4 makes a simulated body follow a reference walk with its own simulated muscles. A reference walk, or reference, is built from a recorded walk of a training person. The part of the program that decides the muscle activity is called the controller.
  - G1 drives the body by reflex rules. A search looks for settings with which the body walks.
  - G1-cal is G1 with the gate's targets added to what the search aims for. The protocol allows it one try.
  - G2 is a published walking controller that was trained by trial and error in simulation.
  - G3c is a body model with legs and a torso. G3f is a full-body model. Both are driven by the G4 controller.
- **Realism gate.** A fixed set of checks that a simulated walk must pass. Each check is called a criterion. The limits of the checks are kept in a gate file. A file is frozen when it is written once and not changed afterwards. The judge is the program that applies the gate to a walk.
- **Body table.** The protocol's table of 1,024 simulated bodies, named B0000 to B1023. A table run is a run of a generator on the bodies that count toward the go/no-go. For G4 these are B0000 to B0599. The nominal body is the standard body of the model, before it is scaled to a body of the table.
- **Time box.** A fixed allowance of time for one piece of work.
- **Rollout and objective.** A search tries many groups of settings. One simulated trial of one group is a rollout. The objective is the score that the search tries to raise.
- **Force plate.** A plate in the floor that measures the force of a foot stepping on it. The laboratory of the recordings has four, numbered 1 to 4.
- **sha256.** A checksum: a short code computed from a file. It changes if the file changes. This page gives only its first characters.
- **Commit.** A saved state of the repository, named by a short code such as `e01ae83`.
- **Core-hour.** One processor core working for one hour.

## 1. G4 time box

G4 gets the rest of the 2-day time box that the protocol gives it.

Notes:

- Before this record, the work on G4 consisted of three things. First, the marker data of the 54 training walks had been extracted. Markers are small reflective balls fixed to the body, which motion-capture cameras follow. Second, five versions of the reference gait cycles had been built. A gait cycle is one full stride. Third, five designs of the tracking controller had been tried on the nominal body with three references.
- In every one of these trials the body fell, between 0.51 and 2.02 seconds after the start.
- None of the trials was judged against a gate file.

## 2. The early G1-cal run

The early G1-cal run does not count as the one G1-cal try that the protocol allows. The decision gives two reasons. The run was made before G4 was judged, and its objective rewarded falling early. If G4 fails, one proper G1-cal try is made. Its objective must never reward a shorter rollout. The corrected objective has to be recorded before that try is run.

Notes:

- The early run stays in the S0 records as a reported run. The record names it `logs/g1cal/nominal`.
- Its best rollout ended in a fall at 0.99 seconds, after two stances. A stance is one period in which a foot is on the floor.
- When this decision was recorded, no corrected objective had been recorded yet.

## 3. Which plates the realism gate uses

The realism gate that judges every generator uses force plates 1 and 2 only. These are the plates that the bound walking-scale adapter scores. The adapter is a program of the walking-scale track, another track of the project. It turns a walk into the inputs and targets of the forecast. Bound means that the binding file names this adapter.

A new gate file, `GATE-THRESHOLDS-P12.json`, is frozen at the time of this decision, before any G4 walk exists. It is computed from the rows of plates 1 and 2 of the 18 training people. A row is one moment at which a forecast is issued, on one plate. The rules are the same as for the earlier gate file, and one of them widens each limit by 10%. The earlier gate file, for plates 1 to 4, stays as a record.

Notes:

- `GATE-THRESHOLDS-P12.json` and the script that computes it are committed after the decisions file.
- `GATE-THRESHOLDS.json` is the gate file for plates 1 to 4. Its sha256 begins `85829a62`. It was frozen on 27 November 2026 at 13:47:39 UTC, and it stays as a record.
- `GATE-THRESHOLDS.json` is a private record of the track: it is kept, but it is not in the repository. The program that froze `GATE-THRESHOLDS-P12.json` reads it, and the nine walks of the generator G1 were judged with it.

## 4. The scaling engine's three departures

The scaling engine is the program that scales the standard body model to each body of the table. It departs from the protocol in three places. The decision accepts all three as they were built and records them.

- **Thigh and shank.** The table gives each body a factor f. The ratio of thigh length to shank (lower leg) length is to change by this factor. The engine multiplies the thigh length by a = (Lt + Ls) / (Lt + Ls / f) and the shank length by b = a / f. Here Lt = 0.404425 m and Ls = 0.4 m are the thigh and shank lengths of the nominal body. The ratio then changes by exactly f, and the length of the whole leg stays the same. The file `PROTOCOL.json` gives another form: the thigh multiplied by √f and the shank divided by √f. The factors of the two forms differ by at most 5.8 × 10⁻⁴, which is less than six parts in ten thousand.
- **Length ranges of the muscles.** Each muscle of the model has a range of lengths over which it works. The physics engine, MuJoCo, normally computes this range when it builds the model. On this model that computation does not converge: it does not settle on an answer. The scaling engine therefore keeps the range and the tendon spring length that are shipped with the model, and it multiplies them by one number for each muscle. To get this number, the engine compares the length of the muscle with its tendon in the scaled body and in the nominal body, at 16,384 joint positions. The number is the median, the middle value, of these 16,384 length ratios.
- **Greatest shortening speed of the muscles.** This is the third departure, described in part 0b of step S0. The table gives each body a greatest speed at which its muscles can shorten. The engine writes this value into MuJoCo's setting `vmax`. The unit of `vmax` is the muscle's L0 per second, where L0 is the muscle's reference length in MuJoCo. In every muscle of the nominal MyoLeg model, the leg model used here, `vmax` is 10. Another program, OpenSim, uses a different unit: optimal fibre lengths per second.

## 5. MyoGen

MyoGen is a program that simulates EMG. EMG is the electrical activity of a muscle as sensors on the skin pick it up. The decision sets these limits for the use of MyoGen.

- MyoGen may use at most 25 core-hours.
- It computes 6 sets of MUAPs. A MUAP (motor unit action potential) is the electrical signal of one motor unit as it appears at the skin. A motor unit is one motor nerve cell together with the muscle fibres it controls. There is one set for each of six leg muscles: BF (biceps femoris), GAS (gastrocnemius), RF (rectus femoris), ST (semitendinosus), TA (tibialis anterior) and VL (vastus lateralis).
- The sets are computed with the default geometry of the package and the nominal depth of the fat layer under the skin. The same sets are used for the left and the right side and for all bodies.
- Before step S2, the computing of the spike trains is timed, to learn how long it takes. Spike trains are the firing times of the motor units.
- Every arm that is derived from MyoGen stays private, and only its scores are published. An arm is one of the models that the test compares.

Note:

- The licence of MyoGen is AGPL-3.0-or-later. Its outputs stay out of the public folder.

## 6. CR-EMG

CR-EMG is the track's own program for simulated EMG. The decision accepts it as frozen, in the state of the file `cr_emg.py` whose sha256 begins `9709ac1d`. Its spectral offset is reported and is not tuned.

Note:

- The spectral offset is a difference between the frequencies in the simulated signal and the frequencies in recorded EMG. It is given here by the median frequency, the frequency that divides the power of a signal into two equal halves. Part 0d of step S0 found a simulated median frequency of 86 to 100 Hz. In the recordings of the training people the median frequency is 66 to 94 Hz. The simulated value is 8 to 30 Hz higher on 9 of the 12 channels. A channel is the signal of one sensor.

## 7. Body heights

Each training person has a standing trial, called a static trial, with a recorded body height. The height can also be estimated from the markers. The marker estimate is the height of the highest head marker in the static trial plus 50 mm (protocol section 5.4).

The decision: a height from the static trial that lies more than 10% away from the marker estimate of stature is replaced by the marker estimate. For the person with the code SUBJ047, the recorded 164.5 is read as centimetres, which gives 1645 mm. For the person with the code SUBJ075, the recorded 1915 mm is replaced by the marker estimate. The rule was chosen at the time of this decision, on training people only.

| Person | Height from the static trial | Marker estimate | Height used |
| --- | --- | --- | --- |
| SUBJ047 | 164.5 (read as centimetres) | 1664.2 mm | 1645 mm (1.2% from the estimate) |
| SUBJ075 | 1915 mm | 1620.1 mm | 1620.1 mm (the recorded value was 18.2% away) |
| The other 16 | as recorded | at most 2.95% from the recorded height | as recorded |

Notes:

- The rule applies in two places. The first is the body vector: the three body measurements (mass, height and leg length) that the forecast model may be given. The second is the reference stature in the rule that sets G4's target speed.
- Body weight does not change.
- The script `g4_reference.py`, as it stood in part 0e, took the marker estimate for SUBJ047 (1664.2 mm). G4 references built after this decision use 1645 mm.

## 8. Variant K's marker lag

Variant K is a version of the forecast task that adds heel and toe markers to the inputs. The protocol uses it only if the walking-scale track admits no marker inputs.

The published marker data have been smoothed by a filter. A smoothing filter of this kind works out each smoothed value from the samples on both sides of it. A smoothed value therefore also depends on samples that come a little later. The forecast must not receive anything from the time that it forecasts. Variant K therefore uses only markers that end some time before the moment of the forecast. That time is the lag.

The decision: the lag is 160 ms, by the 1% impulse-response rule, and it is fixed at the time of this decision.

Notes:

- The impulse response of a filter describes how far one sample spreads into its neighbours. The rule takes the smallest lag, in steps of 10 ms, beyond which at most 1% of the absolute area of that response lies.
- The filter that matches the marker data is a second-order zero-lag Butterworth filter at 5.5 Hz. A Butterworth filter is a common smoothing filter. Zero-lag means that it runs over the data forwards and backwards, so that it does not shift the signal in time. The 5.5 Hz is the cutoff found from the frequency content of the training people's marker data.
- This filter leaves 3.17% of the absolute area of its impulse response beyond 100 ms, 1.04% beyond 150 ms and at most 1% beyond 160 ms.
- Variant K therefore takes heel and toe markers that end at or before t − 160 ms, where t is the moment of the forecast. Protocol section 6 says 100 ms.

## 9. G2

G2 stays outside the go/no-go, as the protocol says. This holds although the licence of its policy is Apache-2.0, a licence that allows reuse. The policy is the trained controller that G2 uses.

Note:

- Part 0a of step S0 verified the Apache-2.0 licence at the pinned checkpoint. A checkpoint is a saved version of a trained controller. Pinned means that one exact version is fixed.

## 10. G3c and the pooled corpus

The passing walks of G3c are pooled into S\* if G4 passes and G3c passes its own rule. This repeats an earlier recorded decision. S\* is the protocol's name for the models trained with simulated walks. Their simulated training data are the pooled walks of the generators that passed the gate.

Notes:

- G3c passes if two things hold. At least 75% of its 32 bodies pass the criteria for single walks, and the corpus criteria hold. A corpus is a collection of data used for training. The corpus criteria are checks on the passing walks taken together.
- G3c does not count toward the 128 bodies of the go/no-go.
- G3f and G2 stay out of S\*.

## 11. One further G4 engineering attempt inside the time box

This decision was recorded on 28 November 2026 at 01:15:58 UTC. That was after the first G4 table run (setting B52, 11 passing bodies of 600, simulated) and after the separate review of that run. It was before any new G4 walk was generated. The decision was taken on 28 November 2026 at about 01:15 UTC. The text of decisions 1 to 10 is unchanged.

The decision has these parts.

- The G4 time box is not closed early.
- One further engineering attempt on the G4 tracking controller is made inside the time box. It aims at the landing force and the stance time.
- The attempt uses development material only. This is the 54 training references of the 18 known training people, and the development bodies B0600 to B0663. Development bodies are bodies of the table outside the 600 of the table run. They do not count toward the go/no-go.
- Engineering ends on 28 November 2026 at 20:00 UTC at the latest.
- The setting is then frozen in a plan record. A plan record is a file that fixes what will be run. It is committed before any confirmation walk.
- A confirmation pilot decides what follows. A pilot is a small trial run. This one uses the development bodies B0664 to B0727: 64 bodies of the table that were not used before, with 3 walks each. The protocol's hash rule assigns the reference of each walk. A body passes by the protocol's rule if at least 2 of its 3 walks pass the frozen gate for plates 1 and 2.
- With at least 14 passing bodies in the pilot, the table run on B0000 to B0599 is made once more. It uses the frozen setting and is judged by the same frozen gate and the same judge. With fewer than 14, no further table run is made and the no-go of the first run stands.
- A second table run, if it is made, is the last.
- All computing ends before 29 November 2026 at 13:49 UTC.
- No constant of the controller, of the reference builder or of any search objective may be set from a threshold of the gate or from a measured force. A force target may come only from the reference's own kinematics and the body's mass. The kinematics of a reference are its movements.
- Whatever the outcome, the record has to say three things. The first judged run failed with 11 passing bodies of 600, or 8 when a repeated reference is counted once. The second setting was engineered after that run, with the gate's verdicts in view. The controller differs from the one in protocol section 7.5.
- Every count is given in two ways: by the protocol's rule, and with a repeated reference counted once.
- The G1-cal try is spent and is not repeated.
- A pass would not open the test group. It would first need protocol version 2 and the admission of a separate reviewer. Admission is that reviewer's acceptance before a step may start. G3c would be a later step, decided by the lead.

Notes:

- The records of the first run stay as they are. A second table run, if made, gets its own run folder, its own plan record and its own body pass register. The register is the list that says which bodies passed.
- "Repeated reference counted once" means the following. The hash rule of protocol section 7.5 is a fixed mechanical rule that picks the reference walk for each walk. It can pick the same reference walk for two of a body's three walks. The controller is deterministic: the same inputs always give the same result. The two walks are therefore identical. The second count takes such a pair as one walk.
- `GATE-THRESHOLDS-P12.json` pins the sha256 of `LEAD-DECISIONS.json` as it was with decisions 1 to 10. That sha256 begins `5561873e`. This decision changes neither the gate file nor the judge.

## 12. The G4 time box is closed; step S0 ends in NO-GO for protocol version 1

This decision was recorded on 1 December 2026 at 09:02:45 UTC. By then the code of the further engineering attempt had been committed as development code (commit `644d329`), and its runs had been recorded in `G4D-DEVELOPMENT.json`. The decision was taken on 1 December 2026, when work resumed. The text of decisions 1 to 11 is unchanged.

The decision has these parts.

- The G4 time box is closed.
- The further engineering attempt of decision 11 began on 28 November 2026 at about 01:18 UTC. It stopped at 02:53 UTC on the same day, when the work was interrupted for a reason unrelated to any result.
- By then 26 development runs and one regression run had been made. A regression run is a re-run that checks that the code still gives the earlier results. The runs used the development bodies B0600 to B0663 and the 54 training references. Two runs used all 64 bodies, and the others used 16 of them.
- The best development run had 3 passing bodies of 16. The first run's controller had 1 passing body of 64 on the same development bodies.
- No setting was frozen and no plan record was committed. After the first table run, no confirmation walk on B0664 to B0727 and no walk of a table body was generated.
- Work resumed on 1 December 2026. By then both limits of decision 11 had passed: the end of engineering (28 November 2026, 20:00 UTC) and the end of all computing (before 29 November 2026, 13:49 UTC). The limits are applied as written and are not extended.
- The result of the first table run therefore stands. Step S0 ends in NO-GO for protocol version 1, and steps S1 onward are not started.
- The measured test group stays sealed and unread.
- The development code and the run records of the attempt are kept and are labelled development only. They support no claim. The best run is the best of 26 tries on 16 bodies, so it says nothing reliable about a table run.
- If the track is taken up again, it is as a new protocol version with its own admission, as the separate review of the first run said.

Notes:

- The runs of the attempt are listed in `G4D-DEVELOPMENT.json`. Each run has one entry, with the sha256 of its private run record. The sha256 of `G4D-DEVELOPMENT.json` itself begins `0057821f`. The outcome of step S0 is in `S0-OUTCOME.json`. Every value is simulated.
- The cause of the stop is the lead's statement. The run records show three things: the first run started on 28 November 2026 at 01:18:47 UTC, the last run finished at 02:53:50 UTC, and no later run exists.
- The best development run has the label C21. It had 3 passing bodies of 16 by the protocol's rule, and also 3 with a repeated reference counted once. The first run's controller, on all 64 development bodies, had 1 passing body by both counts (B0642). That body is not among the 16 bodies of the shorter runs. On those 16 bodies the first run's controller had no passing body. So when the decision says "1 passing body of 64 on the same development bodies", it means the whole group B0600 to B0663. On the same 16 bodies the comparison is 3 passing bodies for the best run against 0 for the first run's controller.
- Every development run was judged with the frozen gate for plates 1 and 2 when it was run. The later settings were chosen with those verdicts in view.
- Decision 11 forbids setting a constant of the controller, of the reference builder or of a search objective from a threshold of the gate or from a measured force. The recorder keeps the records of the track. The recorder took every number written in the added code and every settings value that the attempt changed, and compared each one with every number of the gate file, looking for equal numbers. None of them was set from a number of the gate. `G4D-DEVELOPMENT.json` lists the setting values and code defaults that happen to equal a number of the gate, and it says what each one is.
- That check did not look at values that the attempt took over unchanged from the first run's setting B52. One of those values is an exception to the ban. It is the force-cap scale, `cap_scale_f`, which is 0.5. This setting halves the upper limits (caps) on the residual force. The residual is a steadying force applied to the pelvis from outside, which no muscle produces. The header of the program `g4c_control.py`, the explanation at its top, says on lines 26-27 that the value 0.5 keeps the residual force within 5% of body weight at every step, and that 5% is the gate's limit on the residual. (The gate limits the root mean square of the residual, a kind of average that gives large values more weight.) So the value was chosen because of a limit of the gate. It first appeared on 27 November 2026 in engineering attempt B02, before decision 11 existed, and all 36 settings files of the attempt kept it.
- The force target of the attempt comes from the body's mass and the reference's own vertical acceleration.
- Besides the 27 runs, the attempt made two other things. It made 41 trace files of single walks on development bodies with training references; a trace records one walk in fine detail, and the 41 files hold 20 distinct simulated walks of 18 development bodies. It also made 32 tables of the force that the references' own kinematics ask for; these tables involve no physics walk. Neither enters a count. `G4D-DEVELOPMENT.json` describes them.
- On 1 December 2026, before this decision was recorded, the committed development code was run once with the first run's setting B52 on 8 development bodies. The run took 110 seconds on 4 processor threads. Its purpose was to check that the code gives the same walks as the first run's code. It did: 23 of 23 distinct walks were identical. This check was made after decision 11's limit for computing. It is not a development run, it was used for no choice, and it changes no result.
- `FEASIBILITY.json` and `S0-PART-0F-RECORD.json` describe the time box as it stood when they were written: 37 hours left, which those records did not use. They are not rewritten. `S0-OUTCOME.json` says how the time box closed.
- `LEAD-DECISIONS.json` with decisions 1 to 11 had a sha256 that begins `212a9e4d`. `GATE-THRESHOLDS-P12.json` and `FEASIBILITY.json` pin the earlier sha256 of the file with decisions 1 to 10, which begins `5561873e`. This decision changes neither the gate file nor the judge.
- Added on 1 December 2026, a correction. The first version of the Technical notes said that the recorder "found no such constant". The recorder's check covered only values that the attempt added or changed, so it missed the force-cap scale taken over from B52, described above. `G4D-DEVELOPMENT.json` (its block `constants_check`) says the same thing. Decision 12 pins that file by its sha256, so it is not changed. `S0-OUTCOME.json` records the correction in its block `appended_notes`.
- Added on 1 December 2026, on the wording. The text of decision 12 in the record says twice that the stop had nothing to do with any result. `S0-OUTCOME.json` pins `LEAD-DECISIONS.json` by its sha256, so the text stays as it was recorded.
