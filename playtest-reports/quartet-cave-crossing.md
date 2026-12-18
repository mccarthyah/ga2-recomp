# Quartet cave-wave and further gap search

## Findings and scope

An alternate frame-39520 state opened a continuation to **frame 43320**. Independent native boot replay matched the final checkpoint and every selected endpoint from 39620 onward. No magic/health practice-lock frames or late Start presses occurred. After joining, no player-associated slots were missing, the four provisional damage bytes never reached zero, and candidate counter bytes remained 2. These are **unvalidated life/HP indicators**, not proof of uninterrupted survival, a landed jump, full-game clear or hardware equivalence. The last screenshot shows combat against dark enemies during a cave transition, not Fin. The no-lock quartet clear and a genuinely matched MAME/native Stage 4 comparison remain open.

Selected checkpoints and exact input segments, the boot log, traces, 19 matrices with 1368 input logs, and exploratory starting states are under `playtest-checkpoints/quartet/cave-crossing/`; screenshots and audits are in `playtest-reports/evidence/quartet-cave-crossing/` and `quartet-cave-crossing-*-audit.json`. Earlier work and qualifiers: [cave-wave follow-up](quartet-cave-wave-followup.md).

Reproduce (after `make -j4 prep`):

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-crossing/boot-to-43320.txt --expected playtest-checkpoints/quartet/cave-crossing/checkpoints/43320.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-crossing/boot-to-43320.txt --expected playtest-checkpoints/quartet/cave-crossing/checkpoints/43320.state --exe build/ga2_boot --counters --output build/recheck-cave43320
```

Input SHA-256 `1ee6747b4d89f1defbe64af11ac60c231368974936d37bff1942b8743f061a7e`, state `72d641ee6b97a4757b0c076d6ef0d641c3fe1d8b8c88f5c2e099bda230789168`, interleaved damage trace `70b11939f7970300d00fddd646befa9c84fad29207a91afeedddb9f9811a34fb`. Full frame-by-frame traces are preserved at 39620, 42020, and 43320. Checkpoint audits cover frames 3201 through each endpoint.

## Route after the 39420 branch

| End frame | Input case | Description |
|---:|---|---|
| 39520 | `d128-p40-w4-s5` | alternate 39520 state |
| 39620 | `d80-p24-w4-s5` | cave wave |
| 39720 | `d64-p24-w4-s0` | cave wave |
| 39920 | `d16-p24-w4-s0` | cave wave |
| 40120 | `d80-p24-w4-s0` | cave wave |
| 40320 | `d80-p24-w4-s5` | cave wave |
| 40620 | `d128-p24-w8-s0` | cave regroup |
| 40820 | `d96-p24-w4-s0` | cave wave |
| 41120 | `d96-p40-w4-s0` | cave wave |
| 41420 | `d80-p60-w4-s5` | cave traversal |
| 41720 | `d96-p40-w4-s5` | apparent gap approach |
| 42020 | `d64-p40-w4-s5` | apparent room transition |
| 42320 | `d96-p24-w4-s5` | cave combat |
| 42620 | `d16-p40-w8-s5` | cave combat |
| 42820 | `d96-p24-w4-s0` | cave combat |
| 43020 | `d80-p24-w8-s0` | apparent second gap |
| 43320 | `d80-p40-w4-s0` | dark-enemy cave scene |

Each fixed pulse case includes phased magic; the archived per-frame inputs are authoritative. The prior selected frame-39520 state gave 0/72 endpoints at 100 frames, but three different 39520 states yielded 8, 8 and 11 respectively. At 42320 just 2/72 endpoints qualified; at 43320, 4/72 qualified after 300 frames. All counts are endpoint candidate-byte filters, not continuous survival tests; the full boot audit and trace provide the stronger, still provisional, observations for the selected route. Different checkpoints with the same frame number must not be interchanged.
