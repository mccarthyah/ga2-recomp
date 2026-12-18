# Quartet cave boulder checkpoint

The no-practice-lock native route in [the cave-crossing report](quartet-cave-crossing.md) has been extended to **frame 44820** and independently reproduced from boot. The scene at 44520 and 44820 shows an apparent rolling boulder. This is not a verified clear or verified jump/landing; candidate damage and counter bytes are not validated life or HP oracles. The full no-lock quartet clear and matched MAME/native Stern Stage 4 comparison remain open.

From frame 3201 onward, the audited run has no missing player-associated slots, no zero candidate damage bytes, and candidate counters continuously equal to 2; the input log contains no late Starts or health/magic practice locks. Boot replay matched the endpoint state exactly. Screenshots, selected native checkpoints, exact inputs, full trace, and six additional 72-case sweep matrices are archived in `playtest-checkpoints/quartet/cave-boulder/` and `playtest-reports/evidence/quartet-cave-boulder/`; audit JSONs are beside this report.

| End frame | Action case | Qualifying endpoints in prior matrix |
|---:|---|---:|
| 43620 | `d128-p24-w4-s0` | 4/72 from 43320 |
| 43920 | `d64-p24-w8-s0` | 1/72 from 43620 |
| 44120 | `d128-p24-w8-s5` | 6/72 from 43920 |
| 44320 | `d64-p24-w4-s5` | 9/72 from 44120 |
| 44520 | `d128-p24-w4-s5` | 12/72 from 44320 |
| 44820 | `d32-p24-w4-s0` | 36/72 from 44520 |

At 44820 another 300-frame matrix had 36/72 candidate-positive endpoints, but the boulder remains visible in sampled follow-ups; no route through it has been demonstrated. These counts are endpoint filters; the selected boot trace is stronger evidence for candidate-byte continuity only. Pad differential probes at 43320 changed 219/220 comparable frames for each pad, which shows sensitivity under those probes, not continuous control or individual survival.

Reproduce after `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-boulder/boot-to-44820.txt --expected playtest-checkpoints/quartet/cave-boulder/checkpoints/44820.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-boulder/boot-to-44820.txt --expected playtest-checkpoints/quartet/cave-boulder/checkpoints/44820.state --exe build/ga2_boot --counters --output build/recheck-cave44820
```

Input SHA-256 `e338472b5edd7c14ce9812ccfc719ccd8c6336006d91abd771a8e17ff39654f8`, checkpoint `cccd411c1db4ecac52cfd35100f27d631ca430bcb13fcf5eecbf4fd116cd8594`, interleaved damage trace `8589a341134ad994a36fd9b78151e0c45915f29c11c3ab7dc135118828f60da8`.
