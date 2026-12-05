# Quartet no-lock boss transition and cave search

## Scope and findings

This extends the independently boot-replayed frame-30120 route in [the boss-wave report](quartet-boss-wave-search.md). At frame 32120 the boss-bar row has no yellow pixels; at frame 32321 the scene shows a celebration, and at 33320 a cave entrance. The native scene has advanced beyond that encounter. This is **not** a full-game clear, proof of uninterrupted survival, or a MAME/hardware comparison. The color heuristic measures visible screen pixels, not validated boss HP. The candidate player damage and counter bytes below are useful filters, not validated life or health oracles; slots and pad sensitivity likewise do not prove continuous survival or control.

The selected route is independently replayed from boot through **36520**, matching the archived native checkpoint byte-for-byte. After joining, candidate damage bytes are nonzero on every frame, candidate counter bytes remain 2, and all four player-associated slots are present. There are no late Start presses and no magic or health practice-lock frames. A separate cave crossing followed by a 600-frame held-right action also appears to reach a further cave room, but P3's candidate damage byte reaches zero at frame 36515; that follow-up is retained as a diagnostic **failure**, not a continuation meeting the filter.

## Reproduction and evidence

- Exact continuous input logs, per-segment logs, native states, traces, and 17 archived pulse matrices with 1176 input logs: `playtest-checkpoints/quartet/cave-route/`. The previous 30120 sweep is already archived under `boss-wave/matrices/tent30120-200/`.
- `playtest-reports/evidence/quartet-cave-route/`: selected checkpoints, screen-color observations, and crossing follow-up screenshots. The source screenshot for 32120 shows the enemy still on screen despite zero yellow. Images 32321 and 32721 in the following bullet show the subsequent scene transition.
- Run `python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-route/boot-to-35520.txt --expected playtest-checkpoints/quartet/cave-route/checkpoints/35520.state --exe build/ga2_boot`, then `python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-route/boot-to-35520.txt --expected playtest-checkpoints/quartet/cave-route/checkpoints/35520.state --exe build/ga2_boot --counters --output build/recheck-cave35520`.
- Frame 35520 input SHA-256 `6cd23431b7f83b78075cfe723983fbe718e3c38840b18fad5be51fee49422822`; native state `3137e71070aaed295d795bcaa1fb41d01211d3dbd6acd70059728326a7120e77`; interleaved damage trace `dc07cda5a1a771de18dad41aa4be92b887de66ed0aafb76bd16392b24cf9c4de`. The trace starts at frame 1, with four pad-ordered bytes per frame; the post-join audit begins at frame 3201.
- Boot audits for every selected endpoint are `quartet-cave-route-<frame>-audit.json`; full traces are retained at 32120, 33320, 34120 and 35520. The color observer `tools/boss_bar_observation.py` checks a 320×224 native RGB PNG and rejects absent or obscured bars. It samples x=64–254, y=200. It is deliberately not a victory or HP detector.

## Selected continuation

| End frame | Selected action after prior checkpoint | Visible yellow pixels |
|---:|---|---:|
| 30120 | Previous boss-wave route | 180 |
| 30320 | `d32-p24-w4-s5` | 131 |
| 30520 | `d80-p24-w4-s0` | 122 |
| 30720 | `d32-p24-w4-s5` | 122 |
| 30920 | `d128-p40-w8-s5` | 113 |
| 31120 | `d32-p40-w4-s5` | 65 |
| 31320 | `d16-p24-w4-s0` | 39 |
| 31520 | `d32-p24-w4-s0` | 30 |
| 31720 | `d64-p24-w8-s5` | 21 |
| 31920 | `d32-p24-w4-s5` | 8 |
| 32120 | `d64-p24-w4-s5` | 0 |
| 33320 | 1200 frames held right with attack+jump | cave entrance |
| 34120 | `d32-p24-w8-s5`, 800 frames | cave GO prompt |
| 34720 | `d96-p24-w4-s5`, 600 frames | cave combat |
| 35120 | `d96-p24-w4-s0`, 400 frames | cave combat |
| 35520 | `d128-p24-w8-s5`, 400 frames | cave GO prompt |
| 35920 | `d80-p60-w8-s5`, 400 frames | over dark gap |
| 36520 | `d80-p24-w4-s0`, 600 frames | next cave room |

Each compact `d…` identifier refers to its sweep's exact archived input. Endpoint filtering only checks four positive candidate damage bytes and counters equal to 2; the boot traces are what establish those conditions across the full selected interval. Some traces are omitted between checkpoints to avoid duplication, but their per-frame boot replays were run and their audit JSONs are retained.

Pad differential probes changed 145/144/148/142 of 220 comparable frames at 32120, 219/219/219/219 at 33320, and 216/215/199/219 at 34120. This measures state sensitivity under a probe, not continuous pad agency.

## Failed/uncertain follow-ups

From 33320, 2500 frames of upward movement or upward attack+jump ended with P4's candidate counter at 1; aimed combat ended with all four at 1. The cave pulse search yielded 12/36 candidate endpoints after 800 frames and 29/60 after the next 600; subsequent 400-frame sweeps yielded 8/72 and 8/72 candidate endpoints before the selected 35520 GO prompt.

One 35520→35920 direction-80 400-frame trial shows the quartet over a dark gap; a 600-frame held-right follow-up shows a new cave room but P3 candidate damage is zero for the final six frames, from 36515. The exact crossing and follow-up, state, boot replay, full trace, and screenshots are preserved; candidate counters remain 2 through 36520, which illustrates why endpoint counters alone are insufficient. Up-right and neutral follow-ups from that same trial instead ended with counter bytes `[1,1,2,1]` and `[1,1,1,1]`. All are probes, not validated landings.

An alternative 35920→36520 `d80-p24-w4-s0` pulse reaches the same apparent room and was independently boot-audited: candidate damage remains positive and counters stay at 2 throughout after joining. Input SHA-256 `b2e12b035b7d04bc56afaaa20b5228e44ad9bd7e9ca8bb2253e621cb5a111d46`, state `0cebda8bfad9aa636de9a2fef560e9add8e899819d917e8ab3b6171deaca2b63`, damage trace `fa2afb275f15b75921c4f11580b66fdb1e0464e78a00376ebfb21ebec23489dd`. These indicators still do not establish a verified landing or uninterrupted survival. A 600-frame sweep from 35920 yielded 4/72 matching endpoints; from this selected 36520 state, both 200-frame and 400-frame 72-case sweeps yielded **zero** matching endpoints. All three new matrices and the alternative state, input, audit, trace and image are archived.

The uninterrupted no-lock quartet full clear and a genuinely matched MAME/native Stern Stage 4 comparison remain open. The earlier complete Fin route used documented practice locks.
