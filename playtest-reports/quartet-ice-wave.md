# Quartet icy cave combat search

## Result and qualifications

The [frame-46420 post-boulder route](quartet-cave-boulder-exit.md) was extended into icy cave combat through **frame 51020**, independently boot-replayed to the identical native checkpoint. No magic or health locks or late Starts were present; after joining, all four player-associated slots remained present, candidate damage bytes remained nonzero and candidate counter bytes remained 2. The byte meanings remain unvalidated: these observations do **not** prove uninterrupted player survival, a full-game clear, or hardware/MAME equivalence. The screenshot at 51020 is active combat, not Fin. The no-lock quartet clear and genuinely matched Stern Stage 4 comparison remain open.

Exact selected inputs and checkpoints, the full boot input, four full traces, alternate branch starting states and 20 matrices containing 1440 exact exploratory inputs are archived in `playtest-checkpoints/quartet/ice-wave/`. Selected screenshots and independent audits are in `playtest-reports/evidence/quartet-ice-wave/` and `quartet-ice-wave-*-audit.json`. Audits were independently run through each selected endpoint, except the alternate 50820 state which is included in the successful full 51020 replay. Another distinct frame-50820 state was independently audited but is not the selected path.

Reproduce after `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/ice-wave/boot-to-51020.txt --expected playtest-checkpoints/quartet/ice-wave/checkpoints/51020.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/ice-wave/boot-to-51020.txt --expected playtest-checkpoints/quartet/ice-wave/checkpoints/51020.state --exe build/ga2_boot --counters --output build/recheck-ice51020
```

Input SHA-256 `c44d6b38dcea95fd8df99bb956d9238093d817235460510db0d5b0fc2169fde1`, state `15de90c0095a166c9c876d513c94ca2048c28ef337de7d55d4337cece00fc834`, interleaved four-byte-per-frame damage trace `d1009280d7a457f893b302a69b4e6fd1ddfa7c2bf65321172ed3b758c738cf2c`.

## Selected chain

| End frame | Case | Endpoint context |
|---:|---|---|
| 46920 | `d96-p24-w4-s0` | icy approach |
| 47520 | `d80-p40-w4-s5` | enemies |
| 47820 | `d32-p40-w4-s5` | combat |
| 48120 | `d96-p40-w8-s5` | combat |
| 48220 | `d128-p24-w4-s0` | short evasion |
| 48420 | `d80-p24-w4-s0` | combat |
| 48620 | `d80-p24-w4-s0` | combat |
| 48920 | `d128-p24-w4-s5` | combat |
| 49120 | `d80-p24-w4-s5` | combat |
| 49320 | `d128-p24-w4-s5` | regroup |
| 49620 | `d80-p60-w4-s5` | next wave |
| 49920 | `d96-p40-w8-s5` | combat |
| 50220 | `d128-p24-w8-s5` | one qualifying endpoint of 72 |
| 50520 | `d64-p24-w4-s0` | combat |
| 50820 | `d128-p24-w4-s5` | alternate state |
| 51020 | `d64-p24-w8-s0` | combat |

At 48120, 0/72 300-frame trials qualified by endpoint candidate bytes, but 12/72 100-frame trials did. At 50820 the first selected state similarly gave 0/72 over 300 frames, while a distinct alternative gave 15/72 over 200 frames. The 51020 sweep yielded 36/72 qualifying endpoints; these are finite exploratory endpoint filters, not survival or game-progress proofs. Pulse identifiers describe fixed direction/action phases with magic; exact per-frame inputs are authoritative.
