# Physics-source step S0: the lead's decisions

Recorded 2026-11-27T14:54:53Z, before any G4 walk was generated. Protocol version 1 (`PROTOCOL.json` sha256 `6dc2af9f…`, commit `e01ae83`). These decisions enter `BINDING.json` revision 2. [Machine-readable record](LEAD-DECISIONS.json)

The ten decisions are copied word for word. The notes under each one point to the S0 records it settles; they add no rule. Decision 11 was appended on 28 November 2026, after the first G4 table run; its section gives its own recording time.

## 1. G4 time box

> G4 gets the rest of its 2-day protocol time box.

Before this record, G4 work consisted of the marker extraction of the 54 training walks, five versions of the reference gait cycles, and trials of five tracking designs on the nominal body with three references. Every trial fell between 0.51 and 2.02 s. None was judged against a gate file.

## 2. The early G1-cal run

> The early G1-cal run does not count as the protocol's one G1-cal try: it ran before G4 was judged and its objective rewarded falling early; if G4 fails, one proper G1-cal try is made with an objective that never rewards a shorter rollout (record the corrected objective before running it).

The early run (`logs/g1cal/nominal`) stays in the S0 records as a reported run. Its best rollout fell at 0.99 s with two stances. No corrected objective is recorded yet.

## 3. Which plates the realism gate uses

> The realism gate that judges every generator uses plates 1 and 2 only, the plates the bound walking-scale adapter scores: freeze GATE-THRESHOLDS-P12.json from the 18 training people's plate 1-2 rows by the same rules (10% widening) now, before any G4 walk exists; the plates 1-4 file stays as a record.

`GATE-THRESHOLDS-P12.json` and the script that computes it are committed after this file. `GATE-THRESHOLDS.json` (plates 1 to 4, sha256 `85829a62…`, frozen 2026-11-27T13:47:39Z) stays as a record.

## 4. The scaling engine's three departures

> The scaling engine's three departures are accepted as engineered and recorded (exact constant-leg-length thigh/shank split; length ranges scaled by the per-muscle median length ratio; the third as described in part 0b).

- Thigh and shank: thigh a = (Lt + Ls) / (Lt + Ls / f), shank b = a / f, with Lt = 0.404425 m and Ls = 0.4 m. The ratio changes by exactly f and the leg length stays the same. The factors differ from the `PROTOCOL.json` form (thigh × √f, shank / √f) by at most 5.8 × 10⁻⁴.
- Length ranges: MuJoCo's compile-time computation does not converge on this model. Each muscle's shipped range and tendon spring length are multiplied by the median, over 16,384 joint configurations, of its scaled-to-nominal muscle-tendon length ratio.
- The third (part 0b): the table's maximum shortening velocity is written into MuJoCo's `vmax`, whose unit is the muscle's L0 per second (10 in every nominal MyoLeg muscle), not OpenSim's optimal fibre lengths per second.

## 5. MyoGen

> MyoGen: at most 25 core-hours, 6 MUAP sets (BF, GAS, RF, ST, TA, VL) at the package-default geometry and the nominal fat depth, shared by both sides and all bodies; time the spike trains before S2; all MyoGen-derived arms stay private, scores only.

MyoGen is AGPL-3.0-or-later; its outputs stay out of the public folder.

## 6. CR-EMG

> CR-EMG is accepted as frozen (9709ac1d); its spectral offset is reported, not tuned.

`cr_emg.py` sha256 `9709ac1db1f3…`. Part 0d measured a simulated median frequency of 86 to 100 Hz against 66 to 94 Hz in the training people: 8 to 30 Hz higher on 9 of 12 channels.

## 7. Body heights

> Body descriptors: a static-trial height more than 10% away from the marker-estimated stature is replaced by the marker estimate (SUBJ047 164.5 read as cm is 1645 mm; SUBJ075 1915 mm becomes the marker estimate), chosen now on training people only.

The marker estimate is the highest static-trial head marker plus 50 mm (protocol section 5.4).

| Person | Static-trial height | Marker estimate | Height used |
| --- | --- | --- | --- |
| SUBJ047 | 164.5 (read as cm) | 1664.2 mm | 1645 mm (1.2% from the estimate) |
| SUBJ075 | 1915 mm | 1620.1 mm | 1620.1 mm (the recorded value was 18.2% away) |
| The other 16 | recorded | within 2.95% | recorded |

This applies to the body vector and to the reference stature in the G4 target-speed rule. Body weight does not change. The part 0e `g4_reference.py` takes the marker estimate for SUBJ047 (1664.2 mm); G4 references built from now on use 1645 mm.

## 8. Variant K's marker lag

> Variant K's lag: 160 ms (the 1% impulse-response rule), fixed now.

The matched filter (second-order zero-lag Butterworth at 5.5 Hz, the cutoff measured from training-people marker spectra) leaves 3.17% of its absolute impulse-response area beyond 100 ms, 1.04% beyond 150 ms and at most 1% beyond 160 ms. Variant K therefore takes heel and toe markers ending at or before t − 160 ms, not the 100 ms of protocol section 6.

## 9. G2

> G2 stays outside the go/no-go, as the protocol says, although the policy's licence is Apache-2.0.

Part 0a verified the Apache-2.0 licence at the pinned checkpoint.

## 10. G3c and the pooled corpus

> G3c's passing walks pool into S* if G4 passes and G3c passes its own rule (the earlier recorded decision).

G3c passes if at least 75% of its 32 bodies pass the per-walk criteria and the corpus criteria hold. It does not count toward the 128-body go/no-go. G3f and G2 stay out of S\*.

## 11. One further G4 engineering attempt inside the time box

Recorded 2026-11-28T01:15:58Z, after the first G4 table run (setting B52, 11 passing bodies of 600, simulated) and the separate review of it, and before any new G4 walk was generated. Decided on 28 November 2026 at about 01:15 UTC. The text above this section describes decisions 1 to 10 and is unchanged.

> The G4 time box is not closed early. One further engineering attempt on the G4 tracking controller is made inside the box, aimed at landing force and stance time, on development material only: the 54 training references of the 18 known training people and development bodies B0600 to B0663. Engineering ends at 2026-11-28T20:00Z at the latest. The setting is then frozen in a plan record committed before any confirmation walk. A confirmation pilot on development bodies B0664 to B0727 (64 bodies of the table, not used before, 3 walks each by the protocol's hash rule) decides: with at least 14 passing bodies by the protocol's rule (at least 2 of 3 walks passing the frozen plates 1-2 gate) the table run on B0000 to B0599 is made once more with the frozen setting and judged by the same frozen gate and judge; with fewer, no further table run is made and the first run's no-go stands. A second table run, if made, is the last. All computing ends before 2026-11-29T13:49Z. No constant of the controller, the reference builder or any search objective may be set from a gate threshold or from a measured force; a force target may come only from a reference's own kinematics and the body's mass. Whatever the outcome, the record says that the first judged run failed with 11 passing bodies of 600 (8 when a repeated reference is counted once), that the second setting was engineered after that run with gate verdicts in view, and that the controller differs from protocol 7.5. Every count is given both by the protocol's rule and with a repeated reference counted once. The G1-cal try is spent and is not repeated. A pass would not open the test group: it would need protocol version 2 and a separate reviewer's admission first, and G3c would be a later step decided by the lead.

Notes, which add no rule:

- The first run's records stay as they are. A second table run, if made, gets its own run folder, plan record and body pass register.
- "Repeated reference counted once": the hash rule of protocol section 7.5 can draw the same reference walk for two of a body's three walks; the controller is deterministic, so the two walks are identical. The second count takes such a pair as one walk.
- `GATE-THRESHOLDS-P12.json` pins the hash of `LEAD-DECISIONS.json` as it was with decisions 1 to 10 (`5561873e…`). The gate file and the judge are not changed by this decision.

## 12. The G4 time box is closed; step S0 ends in NO-GO for protocol version 1

Recorded 2026-12-01T09:02:45Z, after the code of the further engineering attempt was committed as development code (commit `644d329`) and its runs were recorded in `G4D-DEVELOPMENT.json`. Decided on 1 December 2026, when work resumed. The text above this section describes decisions 1 to 11 and is unchanged.

> The G4 time box is closed. The further engineering attempt of decision 11 began at about 2026-11-28T01:18Z and stopped at 2026-11-28T02:53Z, when the work was interrupted for a reason unrelated to any result; the stop had nothing to do with any result. By then 26 development runs and one regression run had been made on development bodies B0600 to B0663 (2 runs on all 64 bodies, the others on 16 of them) with the 54 training references. The best development run had 3 passing bodies of 16; the first run's controller had 1 passing body of 64 on the same development bodies. No setting was frozen, no plan record was committed, and no confirmation walk on B0664 to B0727 and no table-body walk was generated after the first table run. Work resumed on 1 December 2026, after both limits of decision 11 had passed (engineering end 2026-11-28T20:00Z; all computing before 2026-11-29T13:49Z). The limits are applied as written and are not extended. The first table run's result therefore stands: step S0 ends in NO-GO for protocol version 1, and steps S1 onward are not started. The measured test group stays sealed and unread. The development code and run records of the attempt are kept and labelled development only; they support no claim, and the best run is the best of 26 tries on 16 bodies, so it says nothing reliable about a table run. If the track is taken up again, it is as a new protocol version with its own admission, as the separate review of the first run said.

Notes, which add no rule:

- The runs of the attempt are listed in `G4D-DEVELOPMENT.json`, one entry per run with the sha256 of its private run record (the sha256 of `G4D-DEVELOPMENT.json` itself begins `0057821f`). The outcome of step S0 is in `S0-OUTCOME.json`. Every value is simulated.
- The cause of the stop is the lead's statement. The run records show that the first run started at 2026-11-28T01:18:47Z, that the last run finished at 2026-11-28T02:53:50Z, and that no later run exists.
- The best development run (label C21) had 3 passing bodies of 16 by the protocol's rule, and 3 with a repeated reference counted once. The first run's controller on all 64 development bodies had 1 passing body by both counts (B0642). That body is not among the 16 bodies of the shorter runs; on those 16 the first run's controller had no passing body.
- Every development run was judged with the frozen plates 1-2 gate when it was run, and the later settings were chosen with those verdicts in view.
- Decision 11 forbids setting a constant of the controller, the reference builder or a search objective from a gate threshold or a measured force. The recorder compared the added code and every settings file of the attempt with every number of the gate file and found no such constant. The force target comes from the body's mass and the reference's own vertical acceleration. `G4D-DEVELOPMENT.json` lists the setting values and code defaults that happen to equal a gate number, with what each one is.
- Besides the 27 runs, the attempt made 41 single-walk traces on development bodies with training references, and 32 tables of the force that the references' own kinematics ask for (no physics walk). They enter no count; `G4D-DEVELOPMENT.json` describes them.
- On 1 December 2026, before this decision was recorded, the committed development code was run once with the first run's setting B52 on 8 development bodies (110 s on 4 processor threads), to check that it gives the same walks as the first run's code: 23 of 23 distinct walks were identical. This check was made after decision 11's limit for computing. It is not a development run, it was used for no choice, and it changes no result.
- `FEASIBILITY.json` and `S0-PART-0F-RECORD.json` describe the time box as it stood when they were written (37 hours left, not used by those records). They are not rewritten; `S0-OUTCOME.json` says how the box closed.
- `LEAD-DECISIONS.json` with decisions 1 to 11 had sha256 `212a9e4d…`. `GATE-THRESHOLDS-P12.json` and `FEASIBILITY.json` pin the earlier hash of the file with decisions 1 to 10 (`5561873e…`). The gate file and the judge are not changed by this decision.
