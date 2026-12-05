# Quartet icy ledge search

From the [frame-51020 icy cave combat checkpoint](quartet-ice-wave.md), the selected no-lock route reached an apparent pair of wooden platforms over a gap at **frame 52020**. Independent native boot replay matched the checkpoint. No magic/health locks or late Starts were present; after joining, player-associated slots were present throughout, candidate damage bytes remained nonzero and candidate counter bytes remained 2. Their meanings are still unvalidated: this does **not** prove survival, a jump or landing, a full clear, or hardware equivalence.

| End frame | Selected action | Observation |
|---:|---|---|
| 51220 | `d128-p24-w8-s5` | icy GO prompt |
| 51720 | `d96-p40-w4-s0` | icy cave transition |
| 52020 | `d64-p24-w8-s5` | apparent wooden ledge/gap |

From 52020, fixed-phase pulse sweeps of 72 cases each over 100 and 300 frames yielded **zero** candidate-positive endpoints. A distinct alternate 52020 approach also yielded zero out of 72 over 200 frames. These finite trials do not rule out other jumps, timings or per-pad control; no landing is established. The selected state and alternate state, inputs, trace, screenshots, and all five matrices with 360 exact inputs are retained in `playtest-checkpoints/quartet/ice-ledge/` and `playtest-reports/evidence/quartet-ice-ledge/`. The starting 51020 matrix is archived in `ice-wave/`.

Reproduce after `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/ice-ledge/boot-to-52020.txt --expected playtest-checkpoints/quartet/ice-ledge/checkpoints/52020.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/ice-ledge/boot-to-52020.txt --expected playtest-checkpoints/quartet/ice-ledge/checkpoints/52020.state --exe build/ga2_boot --counters --output build/recheck-ice52020
```

Input SHA-256 `14c3cb4e775eb1f65f6b094b71d1706224f6079444eec5ee838b5defdace8d14`, state `fa1dce3252b167af763e3d6ac8617bfc4c6506dd03421cffba1e385cfe5dfc05`, interleaved damage trace `e771dacd1119050ffe8c467f03618271348d3d5524ee96aba577b21b7ccf3768`. The uninterrupted no-lock quartet full clear and genuinely matched MAME/native Stern Stage 4 comparison remain open.
