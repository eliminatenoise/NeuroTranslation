# Physics-source step S0: the lead's decisions

Simple edition · [Technical edition](LEAD-DECISIONS.md) · [Machine-readable record](LEAD-DECISIONS.json)

This page restates, in plain words, the 12 decisions that the lead of the physics-source track took during step S0. The lead is the person responsible for the track. The exact wording of every decision is in the Technical edition and in the machine-readable record. If this page and those two differ, they govern.

The first ten decisions were recorded on 27 November 2026 at 14:54:53 UTC, before any G4 walk was generated. They belong to protocol version 1 (the file `PROTOCOL.json`, whose sha256 begins `6dc2af9f`, at commit `e01ae83`). The record says that these decisions enter revision 2 of `BINDING.json`, the track's binding file. The binding file is the file that fixes the last details of the test before it is run. Decision 11 was added on 28 November 2026, after the first G4 table run, and decision 12 on 1 December 2026. The sections of these two decisions give their own recording times.

Each section below gives the decision and then notes. The notes point to the records that the decision settles. They add no rule.

## Words used on this page

- **Step S0.** The first step of the physics-source protocol. It checks whether simulated walks are realistic enough to be used for training. Its outcome is a go (continue) or a no-go (stop).
- **Simulated.** Computed by a program from a model of a body. Every walk value on this page is simulated. It is not a recording of a person.
- **Training people.** The 18 named people whose measured recordings step S0 uses. Step S0 uses 54 recorded walks of these people.
- **Test group.** The measured people set aside for the final test. Their files stay sealed, which means that nobody opens them, until the protocol allows it.
- **Generator.** A method that produces simulated walks. G4 makes a simulated body follow a recorded walk of a training person (a reference walk, or reference) with its own simulated muscles; the part of the program that decides the muscle activity is called the controller. G1 drives the body by reflex rules and uses a search to find settings with which the body walks. G1-cal is G1 with the gate's targets for peak force, stance time and double support added to the objective of the search; the protocol allows it one try. G2 is a published walking controller trained by trial and error in simulation. G3c is a body model with legs and a torso, and G3f is a full-body model; both are driven by the G4 controller.
- **Realism gate.** A fixed set of checks, each called a criterion, that a simulated walk must pass. The limits of the checks are kept in a gate file. A gate file is frozen when it is written once and not changed afterwards.
- **Body table.** The protocol's table of 1,024 simulated bodies, named B0000 to B1023. A table run is a run of a generator on the bodies that count toward the go/no-go; for G4 these are B0000 to B0599. The nominal body is the standard body of the model, before it is changed into a body of the table.
- **Time box.** A fixed allowance of time for one piece of work.
- **Rollout and objective.** A search tries many settings. One simulated trial of one group of settings is a rollout. The objective is the score that the search tries to raise.
- **Force plate.** A plate in the floor that measures the force of a foot stepping on it. The laboratory has four, numbered 1 to 4.
- **sha256.** A checksum: a short code computed from a file that changes if the file changes. Only the first characters are given here.
- **Commit.** A saved state of the repository, named by a short code such as `e01ae83`.
- **Core-hour.** One processor core working for one hour.

## 1. G4 time box

G4 may use the rest of its time box of 2 days, as the protocol provides.

Notes:

- Before this record, the work on G4 consisted of three things. The marker data of the 54 training walks had been extracted (markers are small reflective balls on the skin that motion-capture cameras follow). Five versions of the reference gait cycles had been built (a gait cycle is one full stride). Five designs of the tracking controller had been tried on the nominal body with three references.
- In every one of these trials the body fell, after 0.51 to 2.02 seconds.
- None of the trials was judged against a gate file.

## 2. The early G1-cal run

The early G1-cal run does not count as the one G1-cal try that the protocol allows. There are two reasons: it ran before G4 was judged, and its objective rewarded falling early. If G4 fails, one proper G1-cal try is made, with an objective that never rewards a shorter rollout. The corrected objective has to be recorded before that try is run.

Notes:

- The early run (kept under `logs/g1cal/nominal`) stays in the S0 records as a run that is reported.
- Its best rollout ended in a fall at 0.99 seconds, after two stances. A stance is one period in which a foot is on the floor.
- When this decision was recorded, no corrected objective had been recorded yet.

## 3. Which plates the realism gate uses

The realism gate that judges every generator uses force plates 1 and 2 only. These are the plates that the bound walking-scale adapter scores. The adapter is the program of the walking-scale track that turns a walk into the inputs and targets of the forecast; bound means that the binding file fixes which adapter is used. A new gate file, `GATE-THRESHOLDS-P12.json`, is frozen now, before any G4 walk exists. It is computed from the plate 1 and plate 2 rows of the 18 training people by the same rules as before, including the widening of each limit by 10%. The gate file for plates 1 to 4 stays as a record.

Notes:

- `GATE-THRESHOLDS-P12.json` and the script that computes it are committed after this decisions file.
- `GATE-THRESHOLDS.json` (plates 1 to 4, sha256 beginning `85829a62`, frozen on 27 November 2026 at 13:47:39 UTC) stays as a record.

## 4. The scaling engine's three departures

The scaling engine is the program that changes the standard body model into each body of the table. It departs from the protocol in three places. This decision accepts all three as they were built, and records them.

- **Thigh and shank.** The table gives each body a factor f by which the ratio of thigh length to shank (lower leg) length changes. The engine multiplies the thigh length by a = (Lt + Ls) / (Lt + Ls / f) and the shank length by b = a / f, with Lt = 0.404425 m and Ls = 0.4 m. In this way the ratio changes by exactly f and the length of the whole leg stays the same. The file `PROTOCOL.json` gives another form: thigh multiplied by √f and shank divided by √f. The factors of the two forms differ by at most 5.8 × 10⁻⁴, which is less than six parts in ten thousand.
- **Length ranges of the muscles.** Each muscle in the model has a range of lengths over which it works. The physics engine, MuJoCo, normally computes this range when it builds the model, but on this model that computation does not converge, which means that it does not settle on an answer. The scaling engine therefore starts from the range and the tendon spring length that come with the model, and multiplies them by one number for each muscle. That number is a median (the middle value) taken over 16,384 joint positions: the median of the ratio between the length of the muscle and its tendon in the scaled body and the same length in the nominal body.
- **Greatest shortening speed of the muscles.** This is the third departure, described in part 0b of step S0. The table's value for the greatest speed at which a muscle can shorten is written into MuJoCo's setting `vmax`. The unit of that setting is the muscle's L0 per second, where L0 is a reference length of the muscle in MuJoCo. The value is 10 in every muscle of the nominal MyoLeg model. The unit is not the one used by another program, OpenSim, which counts in optimal fibre lengths per second.

## 5. MyoGen

MyoGen is a program that simulates EMG, the electrical activity of a muscle as sensors on the skin pick it up. The decision sets the following limits for its use.

- At most 25 core-hours.
- 6 sets of MUAPs. A MUAP (motor unit action potential) is the electrical signal of one motor unit as it appears at the skin; a motor unit is one motor nerve cell together with the muscle fibres it controls. There is one set for each of six muscles: BF (biceps femoris), GAS (gastrocnemius), RF (rectus femoris), ST (semitendinosus), TA (tibialis anterior) and VL (vastus lateralis).
- The sets are computed with the default geometry of the package and the nominal depth of the fat layer. The same sets are used for the left and the right side and for all bodies.
- The spike trains, which are the firing times of the motor units, are timed before step S2.
- Every arm that is derived from MyoGen stays private, and only its scores are published. An arm is one of the models that the test compares.

Note:

- The licence of MyoGen is AGPL-3.0-or-later. Its outputs stay out of the public folder.

## 6. CR-EMG

CR-EMG is the track's own program for simulated EMG. It is accepted as frozen, in the state of the file `cr_emg.py` whose sha256 begins `9709ac1db1f3` (the decision gives the first eight characters, `9709ac1d`). Its spectral offset is reported and is not tuned.

Note:

- The spectral offset is a difference in the frequencies that the signal contains. Part 0d of step S0 found a simulated median frequency of 86 to 100 Hz, against 66 to 94 Hz in the recordings of the training people. The simulated value is 8 to 30 Hz higher on 9 of the 12 channels.

## 7. Body heights

Each training person has a standing trial, called a static trial, with a recorded body height. The height can also be estimated from the markers. The marker estimate is the height of the highest head marker in the static trial plus 50 mm (protocol section 5.4).

The decision: if a height from the static trial is more than 10% away from the marker estimate of stature, the marker estimate replaces it. For SUBJ047 the recorded 164.5 is read as centimetres, which gives 1645 mm. For SUBJ075 the recorded 1915 mm is replaced by the marker estimate. The rule was chosen now, on training people only.

| Person | Height from the static trial | Marker estimate | Height used |
| --- | --- | --- | --- |
| SUBJ047 | 164.5 (read as centimetres) | 1664.2 mm | 1645 mm (1.2% from the estimate) |
| SUBJ075 | 1915 mm | 1620.1 mm | 1620.1 mm (the recorded value was 18.2% away) |
| The other 16 | as recorded | the two differ by at most 2.95% | as recorded |

Notes:

- The rule applies to the body vector, which is the three body measurements that the forecasting model may be given (mass, height and leg length), and to the reference stature in the rule that sets G4's target speed.
- Body weight does not change.
- The script `g4_reference.py` of part 0e took the marker estimate for SUBJ047 (1664.2 mm). G4 references built from now on use 1645 mm.

## 8. Variant K's marker lag

Variant K is a version of the forecasting task that adds heel and toe markers to the inputs. The published marker data have been smoothed by a filter. Such a filter works out each smoothed value from samples on both sides of it, so a smoothed value also depends on samples that come a little later. To keep information from the forecast window out of the inputs, variant K uses only markers that end some time before the moment of the forecast. That time is the lag.

The decision: the lag is 160 ms, by the 1% impulse-response rule, and it is fixed now.

Notes:

- The impulse response of a filter describes how far one sample spreads into its neighbours. The rule takes the smallest lag, in steps of 10 ms, beyond which at most 1% of the absolute area of that response lies.
- The filter that matches the marker data is a second-order zero-lag Butterworth filter at 5.5 Hz. The 5.5 Hz is the cutoff found from the frequency content of the training people's marker data.
- This filter leaves 3.17% of the absolute area of its impulse response beyond 100 ms, 1.04% beyond 150 ms and at most 1% beyond 160 ms.
- Variant K therefore takes heel and toe markers that end at or before t − 160 ms, where t is the moment of the forecast. This is not the 100 ms of protocol section 6.

## 9. G2

G2 stays outside the go/no-go, as the protocol says, although the licence of its policy is Apache-2.0. The policy is the trained controller that G2 uses.

Note:

- Part 0a of step S0 verified the Apache-2.0 licence at the pinned checkpoint. A checkpoint is a saved version of a trained controller, and pinned means that one exact version is fixed.

## 10. G3c and the pooled corpus

The passing walks of G3c are pooled into S\* if G4 passes and G3c passes its own rule. This repeats an earlier recorded decision. S\* is the protocol's name for the group of arms trained with simulated walks; their simulated training data pool the walks of the generators that passed the gate.

Notes:

- G3c passes if at least 75% of its 32 bodies pass the criteria for single walks and the criteria for the corpus hold. A corpus is a collection of data used for training.
- G3c does not count toward the 128 bodies of the go/no-go.
- G3f and G2 stay out of S\*.

## 11. One further G4 engineering attempt inside the time box

Recorded on 28 November 2026 at 01:15:58 UTC. This was after the first G4 table run (setting B52, 11 passing bodies of 600, simulated) and after the separate review of that run, and before any new G4 walk was generated. The decision was taken on 28 November 2026 at about 01:15 UTC. The text of decisions 1 to 10 is unchanged.

The decision has these parts.

- The G4 time box is not closed early.
- One further engineering attempt on the G4 tracking controller is made inside the time box. It aims at the landing force and the stance time.
- The attempt uses development material only: the 54 training references of the 18 known training people, and the development bodies B0600 to B0663. Development bodies are bodies of the table outside the 600 of the table run; they do not count toward the go/no-go.
- Engineering ends on 28 November 2026 at 20:00 UTC at the latest.
- The setting is then frozen in a plan record, and that record is committed before any confirmation walk.
- A confirmation pilot decides what follows. It uses development bodies B0664 to B0727: 64 bodies of the table that were not used before, with 3 walks each, chosen by the protocol's hash rule. A body passes by the protocol's rule if at least 2 of its 3 walks pass the frozen gate for plates 1 and 2. With at least 14 passing bodies, the table run on B0000 to B0599 is made once more, with the frozen setting, and judged by the same frozen gate and the same judging program. With fewer than 14, no further table run is made and the no-go of the first run stands.
- A second table run, if it is made, is the last.
- All computing ends before 29 November 2026 at 13:49 UTC.
- No constant of the controller, of the reference builder or of any search objective may be set from a threshold of the gate or from a measured force. A force target may come only from the reference's own kinematics (its recorded movement) and the body's mass.
- Whatever the outcome, the record has to say three things: that the first judged run failed with 11 passing bodies of 600 (8 when a repeated reference is counted once); that the second setting was engineered after that run, with the gate's verdicts in view; and that the controller differs from the one in protocol section 7.5.
- Every count is given in both ways: by the protocol's rule, and with a repeated reference counted once.
- The G1-cal try has been used and is not repeated.
- A pass would not open the test group. It would first need protocol version 2 and the admission of a separate reviewer. G3c would be a later step, decided by the lead.

Notes:

- The records of the first run stay as they are. A second table run, if made, gets its own run folder, its own plan record and its own body pass register (the list that says which bodies passed).
- "Repeated reference counted once" means the following. The hash rule of protocol section 7.5 picks the reference walk for each walk mechanically, and it can pick the same reference walk for two of a body's three walks. The controller is deterministic: the same inputs always give the same result. The two walks are therefore identical. The second count takes such a pair as one walk.
- `GATE-THRESHOLDS-P12.json` pins the sha256 of `LEAD-DECISIONS.json` as it was with decisions 1 to 10 (beginning `5561873e`). This decision changes neither the gate file nor the judging program.

## 12. The G4 time box is closed; step S0 ends in NO-GO for protocol version 1

Recorded on 1 December 2026 at 09:02:45 UTC. This was after the code of the further engineering attempt had been committed as development code (commit `644d329`) and its runs had been recorded in `G4D-DEVELOPMENT.json`. The decision was taken on 1 December 2026, when work resumed. The text of decisions 1 to 11 is unchanged.

The decision has these parts.

- The G4 time box is closed.
- The further engineering attempt of decision 11 began on 28 November 2026 at about 01:18 UTC and stopped at 02:53 UTC, when the work was interrupted for a reason unrelated to any result. The stop had nothing to do with any result.
- By then 26 development runs and one regression run had been made. A regression run is a re-run that checks that the code still gives the earlier results. The runs used the development bodies B0600 to B0663 (2 runs on all 64 bodies, the others on 16 of them) and the 54 training references.
- The best development run had 3 passing bodies of 16. The first run's controller had 1 passing body of 64 on the same development bodies.
- No setting was frozen and no plan record was committed. No confirmation walk on B0664 to B0727 and no walk of a table body was generated after the first table run.
- Work resumed on 1 December 2026. By then both limits of decision 11 had passed: the end of engineering (28 November 2026, 20:00 UTC) and the end of all computing (before 29 November 2026, 13:49 UTC). The limits are applied as written and are not extended.
- The result of the first table run therefore stands. Step S0 ends in NO-GO for protocol version 1, and steps S1 onward are not started.
- The measured test group stays sealed and unread.
- The development code and the run records of the attempt are kept and are labelled development only. They support no claim. The best run is the best of 26 tries on 16 bodies, so it says nothing reliable about a table run.
- If the track is taken up again, it is as a new protocol version with its own admission, as the separate review of the first run said.

Notes:

- The runs of the attempt are listed in `G4D-DEVELOPMENT.json`. Each run has one entry with the sha256 of its private run record. The sha256 of `G4D-DEVELOPMENT.json` itself begins `0057821f`. The outcome of step S0 is in `S0-OUTCOME.json`. Every value is simulated.
- The cause of the stop is the lead's statement. The run records show that the first run started on 28 November 2026 at 01:18:47 UTC, that the last run finished at 02:53:50 UTC, and that no later run exists.
- The best development run (label C21) had 3 passing bodies of 16 by the protocol's rule, and also 3 with a repeated reference counted once. The first run's controller, on all 64 development bodies, had 1 passing body by both counts (B0642). That body is not among the 16 bodies of the shorter runs. On those 16 bodies the first run's controller had no passing body.
- Every development run was judged with the frozen gate for plates 1 and 2 when it was run, and the later settings were chosen with those verdicts in view.
- Decision 11 forbids setting a constant of the controller, of the reference builder or of a search objective from a threshold of the gate or from a measured force. The recorder compared the added code and every settings file of the attempt with every number of the gate file and found no such constant. The force target comes from the body's mass and the reference's own vertical acceleration. `G4D-DEVELOPMENT.json` lists the setting values and code defaults that happen to equal a number of the gate, and says what each one is.
- Besides the 27 runs, the attempt made 41 traces of single walks on development bodies with training references, and 32 tables of the force that the references' own kinematics ask for (these tables involve no physics walk). They enter no count. `G4D-DEVELOPMENT.json` describes them.
- On 1 December 2026, before this decision was recorded, the committed development code was run once with the first run's setting B52 on 8 development bodies. The run took 110 seconds on 4 processor threads. Its purpose was to check that the code gives the same walks as the first run's code: 23 of 23 distinct walks were identical. This check was made after decision 11's limit for computing. It is not a development run, it was used for no choice, and it changes no result.
- `FEASIBILITY.json` and `S0-PART-0F-RECORD.json` describe the time box as it stood when they were written: 37 hours left, not used by those records. They are not rewritten. `S0-OUTCOME.json` says how the time box closed.
- `LEAD-DECISIONS.json` with decisions 1 to 11 had a sha256 beginning `212a9e4d`. `GATE-THRESHOLDS-P12.json` and `FEASIBILITY.json` pin the earlier sha256 of the file with decisions 1 to 10 (beginning `5561873e`). This decision changes neither the gate file nor the judging program.
