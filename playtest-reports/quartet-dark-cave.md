# Quartet dark-cave continuation

**Update:** The [wave continuation](quartet-dark-cave-wave.md) extends an alternate no-lock route to a boot-reproduced frame 61380, with the same survival and reference limitations.

## Result and limits

The [staggered ledge route](quartet-ice-crossing.md) has been continued from frame 54740 to an independently boot-replayed **57540** native checkpoint. At 57290 the displayed scroll is 487; at 57540 it is 16, with a different camera view in the [screenshots](evidence/quartet-dark-cave/). This is consistent with advancing to the next screen, not proof of a particular stage transition or a clear. The 57540 screenshot has crowded/occluded characters and enemies.

The exact boot input reproduces the 57540 checkpoint with no health or magic locks, no Starts after joining, and all four player-associated slots present after frame 3200. Per-frame candidate damage bytes remain nonzero and candidate counters remain 2 after joining; all four equal 2 at the endpoint. Shadow-Y > 400 appears only during the four previously documented ledge jump intervals, and no shadow is missing after joining. A separate **checkpoint-to-checkpoint** actor trace covers 55341–57090, with two further traced segments through 57540: no player action value 22 is observed in those intervals. This is an exploratory observation, not a validated life-state oracle. Full traces and inputs are archived; **none of these facts proves uninterrupted survival, a no-lock quartet clear, or hardware/reference correctness**. The matched MAME/native Stern Stage 4 comparison remains open.

## Actor-state caveat and branch selection

A competing frame-56490 continuation, retained as `checkpoints/56490.state`, also has nonzero candidate damage and unchanged counters, yet its actors show action 22 for P2 and P4 on frames 56309–56414 and return to action 1 at 56415. P1 and P4 again show action 22 at 56490. The enemy autopilot has an old heuristic calling action 22 inactive, but this observation does **not** establish that action 22 means a dead or inactive player, nor that these players survived. A 300-frame neutral continuation from that competing checkpoint has all candidate counters drop 2→1 (frames 56652, 56664, 56681 and 56702 for pads 1–4) and damage bytes reset to 24; those are different, later observations. Exact inputs, frames, actor values, byte traces and sampled screenshots are retained. This diagnostic makes it unsafe to use either endpoint candidate bytes or action 22 alone as a death/survival verdict.

From frame 56240, ten 250-frame candidates ended with positive candidate bytes and counters 2; nine had no action-22 samples during that segment, while the competing continuation above had action-22 counts `[23,106,0,130]`. Those screens are provisional, and the no-action-22 route was independently boot audited. It reaches 56640, then forks: one frame-56840 state produced zero passing endpoint-byte candidates in a 100-frame grid (128 cases); a different state at the same frame yielded eight in a 250-frame grid. The selected forward branch is:

| Interval | Exact search case | End frame |
|---|---|---:|
| 55340–55540 | `common64-p3128-p40-s0-a2` | 55540 |
| 55540–55640 | `common64-p364-p40-s0-a3` | 55640 |
| 55640–55790 | `common96-p364-p24-s5-a3` | 55790 |
| 55790–55940 | `common80-p380-p40-s5-a3` | 55940 |
| 55940–56090 | `common80-p3128-p24-s5-a3` | 56090 |
| 56090–56240 | `common64-p380-p24-s5-a3` | 56240 |
| 56240–56490 | `common64-p3128-p24-s5-a2` | 56490 alternate |
| 56490–56640 | `common64-p380-p24-s5-a3` | 56640 alternate |
| 56640–56840 | `common64-p364-p40-s0-a3` | 56840 forward |
| 56840–57090 | `common64-p3128-p24-s0-a3` | 57090 forward |
| 57090–57290 | `common64-p364-p24-s0-a3` | 57290 forward |
| 57290–57540 | `common64-p364-p24-s0-a2` | 57540 forward |

The alternative frame-56840 state used `common64-p364-p24-s0-a3` in the 56640–56840 interval and is saved separately under `branches/alternate`; **frame numbers alone do not identify a state**. The next 200-frame split sweep from 57540 had 58/128 endpoint-byte candidates; these are not individually boot audited and have not been verified for survival or forward progress. Earlier 900-frame aim/forward probes from 55340 all ended with candidate counters `[1,1,1,1]`. A 400-frame split sweep and a separate 48-case magic-enabled 400-frame pulse sweep from 55340 yielded zero endpoints with all four counters 2 and positive candidate bytes. Shorter finite sweeps found the saved branches; they do not prove other trajectories impossible.

## Reproduction and evidence

`playtest-checkpoints/quartet/dark-cave/` holds the two routes and their exact segments, intermediate states, candidate-byte and actor traces, 26 input matrices (3248 cases), and neutral/aim/forward probes. The selected forward route begins from `branches/alternate/boot-to-56640.txt`; its distinct 56840 and later states, full boot inputs, and boot audits are in `branches/forward/`. The new `tools/quartet_segment_trace.py` replays a native checkpoint segment and matches the endpoint before emitting per-frame candidate bytes; `tools/quartet_actor_trace.py` does the same for raw actor/shadow telemetry. Neither substitutes for the separate boot audit or validates the meaning of fields.

After `make -j4 prep`:

```
D=playtest-checkpoints/quartet/dark-cave/branches/forward
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-57540.txt" --expected "$D/checkpoints/57540.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-57540.txt" --expected "$D/checkpoints/57540.state" --exe build/ga2_boot --counters --output build/recheck-57540-damage
python3 tools/quartet_shadow_trace.py --inputs "$D/boot-to-57540.txt" --expected "$D/checkpoints/57540.state" --exe build/ga2_boot --output build/recheck-57540-shadow
```

Frame-57540 boot input SHA-256 `4c16e9fb2d8b184c4c21a222c29565e764af9b4712d1bdf42ac8523b0f20eeef`; checkpoint `058e00825dcdf6ccaef34abfe0fdb2d253b5edbcaff994dfa319b35a355649e5`; candidate damage trace `41f7725e0ec3052bf5c3e1cd402b3bf8134451a6d8dd00142ec483c9e006bd7f`; counter trace `549244dfd47984b86bb300b8472b5656f9b64d58b0899e9a7ebcc56b19660327`; shadow trace `b738c16ea5d1594b10c9d67b0d754ab452a1ac13a1e5173c14ee54ba81865059`. Raw byte traces are post-frame, four bytes per frame, pad order; shadow traces are post-frame, four little-endian u16 values, with 65535 for missing. All checkpoint and trace hashes are recorded in the corresponding summaries.
