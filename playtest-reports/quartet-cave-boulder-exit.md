# Quartet cave boulder exit

A 1600-frame upward attack+jump-pulse probe from the [frame-44820 boulder checkpoint](quartet-cave-boulder.md) reached a visibly different icy cave scene with a GO prompt at **frame 46420**. An independent replay from boot matched the checkpoint. The input has no magic/health practice locks or late Start presses; after joining, all player-associated slots remain present, candidate damage bytes are nonzero and candidate counters remain 2. Those bytes are not validated life or HP oracles: the observed transition is not proof of uninterrupted survival, a verified landing, a complete game clear, or hardware equivalence.

Neutral and leftward 1600-frame comparison probes ended with candidate counters `[0,1,1,1]` and `[1,1,1,1]` respectively. They are failed exploratory endpoints, not selected route evidence. A 500-frame pulse search from 46420 produced 54/72 endpoints with positive candidate damage bytes and counters of 2; these endpoint filters alone do not establish frame-by-frame survival. The inputs and checkpoint for each failed probe, the 72 exact matrix inputs, screenshots, selected checkpoint and complete trace are preserved in `playtest-checkpoints/quartet/cave-boulder-exit/` and `playtest-reports/evidence/quartet-cave-boulder-exit/`.

Reproduce after `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-boulder-exit/boot-to-46420.txt --expected playtest-checkpoints/quartet/cave-boulder-exit/checkpoints/46420.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-boulder-exit/boot-to-46420.txt --expected playtest-checkpoints/quartet/cave-boulder-exit/checkpoints/46420.state --exe build/ga2_boot --counters --output build/recheck-cave46420
```

Input SHA-256 `ed5bbe06e10d7c309d2d1cd2585390ff2564d3b3af9a102a6061f495c289ded9`, state `13b6669fe7329af5186e3c016c40082f1bcc002efc5fa209e48b1fca6daf0f84`, interleaved damage trace `c3ea3d0db0e4e4c06c1a82c6885c33c9ae4a10c8c2741bcdfb7b3fb505542a51`. The uninterrupted no-lock quartet clear and genuinely matched MAME/native Stern Stage 4 comparison remain open.
