# Physics-source step S0: the lead's decisions

Recorded 2026-11-27T14:54:53Z, before any G4 walk was generated. Protocol version 1 (`PROTOCOL.json` sha256 `6dc2af9f…`, commit `e01ae83`). These decisions enter `BINDING.json` revision 2. [Machine-readable record](LEAD-DECISIONS.json)

The ten decisions are copied word for word. The notes under each one point to the S0 records it settles; they add no rule.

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
