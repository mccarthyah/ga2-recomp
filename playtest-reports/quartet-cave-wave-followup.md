# Cave-wave alternative to frame 39520

This continues [the frame-39320 cave search](quartet-cave-wave.md) by branching at frame 39220. The alternate 39320 state generated 20/72 candidate-positive endpoints over 100 frames, rather than zero for the previously selected state. It was continued to frame **39520**, and an independent full boot replay matched the archived checkpoint. No health or magic practice-lock frames, late Start frames, missing player-associated slots after joining, zero candidate damage bytes after joining, or post-joining changes in the candidate counters were observed. The four candidate damage/counter bytes both end at `[2,2,2,2]`. These are **unvalidated life/health indicators**, not proof of uninterrupted survival, a game clear, or hardware/reference equivalence.

| Interval | Selected input | Result |
|---|---|---|
| 39220–39320 | `d32-p24-w4-s5` | alternative to the earlier `d96` endpoint |
| 39320–39420 | `d96-p24-w4-s0` | one of 20 qualifying endpoints |
| 39420–39520 | `d64-p24-w4-s0` | one of 44 qualifying endpoints |

At 39520, 0/72 100-frame and 0/72 300-frame pulse trials had positive candidate damage bytes and counters of 2 at the endpoint. A separate 39220 alternate was also explored (4/72 qualifying). These are finite fixed-policy results, not an impossibility claim.

All selected inputs, two alternate branch states, screens, complete trace and 360 exact sweep inputs with summaries are retained under `playtest-checkpoints/quartet/cave-wave-followup/`; audits and screenshots are under `playtest-reports/`. To reproduce:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-wave-followup/boot-to-39520.txt --expected playtest-checkpoints/quartet/cave-wave-followup/checkpoints/39520.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-wave-followup/boot-to-39520.txt --expected playtest-checkpoints/quartet/cave-wave-followup/checkpoints/39520.state --exe build/ga2_boot --counters --output build/recheck-cave39520
```

Input SHA-256 `a34e15056221d161d13db3612786f3cb4e66a4cd03099ef54ea018fc34c2691d`; state `5c8757963189c09e56d2c0dcff94f78f7ec9ac13628e9e9e21378213773defea`; interleaved per-frame damage trace `0bb7a4a3d05b053854a4370f0e7047ec2c1b5c695bab3938f77f28b2353cb2cf`. The uninterrupted no-lock quartet clear and genuinely matched MAME/native Stage 4 comparison remain open.
