# Quartet dark-cave wave: continuation to frame 61380

## Result and limitations

The native [dark-cave route](quartet-dark-cave.md) has been extended from frame 57540 to an independently boot-reproduced checkpoint at **61380**. The camera scroll is 192, as it was at 60180; [screenshots](evidence/quartet-dark-cave-wave/) show a crowded combat scene. This is a continuation, **not a demonstrated clear**.

The boot audit finds no health or magic lock frames, no Starts after joining, and no missing player-associated slots after frame 3200. In the separate full boot trace the four candidate damage bytes remain positive and the candidate counters remain 2 after frame 3200; endpoint values are `[2,4,2,2]` and `[2,2,2,2]`, respectively. An independent checkpoint-relative actor trace covers 57541–61380 with no action-22 samples or missing actor/shadow slots. These fields are not validated survival, fall or landing oracles; in particular [action 22 and candidate counters can disagree](quartet-dark-cave.md#actor-state-caveat-and-branch-selection). **This evidence does not establish deathlessness, full survival, a clear, or hardware/reference correctness.** The matched native/MAME Stern Stage 4 comparison remains open.

## Selected route and forks

The route starts from the existing 57540 forward checkpoint. The case name identifies a specific saved input, not a claim about optimal strategy. All chosen post-57540 segments have been replayed with no action-22 samples and no candidate-byte zeros or counter changes in the segment. Boot audits independently reproduce saved checkpoints from 58340 onward, except 59480 and the second 60480 which are validated as parts of later full boot replays.

| Interval | Case | Branch |
|---|---|---|
| 57540–57740 | `common64-p3128-p24-s5-a3` | alternate |
| 57740–58040 | `common128-p380-p24-s0-a3` | alternate |
| 58040–58340 | `common80-p364-p24-s0-a3` | alternate |
| 58340–58640 | `common64-p3128-p24-s5-a3` | alternate |
| 58640–59440 | targeted aim3 probe | evasion |
| 59440–59480 | `common128-p364-p24-s0-a3` | evasion |
| 59480–59630 | `common96-p396-p24-s0-a3` | evasion |
| 59630–59880 | `common128-p380-p24-s0-a3` | evasion |
| 59880–60180 | `common64-p380-p24-s0-a3` | evasion |
| 60180–60480 | `common80-p396-p40-s0-a3` | alternate-60480 |
| 60480–60680 | `common96-p3128-p24-s5-a3` | alternate-60480 |
| 60680–60930 | `common128-p3128-p24-s5-a2` | alternate-60480 |
| 60930–61180 | `common64-p396-p24-s0-a3` | alternate-60480 |
| 61180–61380 | `common80-p3128-p24-s0-a3` | alternate-60480 |

Another path, `common64-p364-p40-s0-a3` then `common64-p3128-p24-s5-a3`, reached a different frame-58040 state; 150- and 300-frame 128-case grids from that state had zero endpoint-byte candidates. From the aim3 59440 state a 300-frame grid also had zero, but a 40-frame grid produced 25. A different 59480 state led to zero candidates in a 150-frame grid. These finite searches do not prove impossibility.

A further evasion fork used `common80-p396-p24-s0-a3` at 60180–60480 and `common64-p3128-p24-s5-a3` at 60480–60780. The independently boot-audited 60780 state had endpoint candidate bytes `[1,1,2,2]`; 40-, 100- and 250-frame grids of 128 cases each found no endpoints with positive candidate bytes and counters 2. The selected 61380 route instead uses a **different 60480 state**. Frame numbers alone are not state identities.

Endpoint-byte qualification means all four candidate damage bytes are positive and all counters equal 2. From the second 60480 state, 5/128 qualified at 60680, 9/128 at 60930, and 10/128 at 61180; all of those qualified cases were replayed and screened every frame. From 61180, 6/128 qualified at 61380 and all six were screened. A 250-frame grid from 61380 produced 128/128 endpoint-byte candidates, but those endpoints have **not** been replayed for transient screens or independently boot-audited; they are not part of the reported 61380 result. Earlier matrix summaries and screened replays are archived as well. Endpoint screens alone cannot rule out intervening events.

A separate neutral diagnostic from the selected 59440 state saw all four candidate damage bytes reach zero on frame 59461. A longer targeted continuation later showed counter declines. Those are observations of other inputs, not of the selected path; neither field's underlying semantics has been independently established.

## Reproduction and retained evidence

`playtest-checkpoints/quartet/dark-cave-wave/` contains exact segments, checkpoints, full boot inputs, boot-audit JSON, per-frame damage/counter and shadow traces, matrices with input ZIPs, and screened candidate actor/byte traces. The `branches/alternate-60480` branch begins at the evasion 60180 checkpoint; its `boot-to-61380.txt` is self-contained. The `screened` summaries name source ZIP hashes and native executable/EEPROM hashes; the corresponding exact source ZIPs are retained in `matrices` (the original 57540 matrix is in the preceding dark-cave archive). `tools/quartet_candidate_replay.py` checks input, executable, EEPROM, source checkpoint, endpoint state and image hashes, then emits post-frame actor/shadow and candidate-byte traces. Screens are observations, not ground truth.

After `make -j4 prep`:

```sh
D=playtest-checkpoints/quartet/dark-cave-wave/branches/alternate-60480
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-61380.txt" --expected "$D/checkpoints/61380.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-61380.txt" --expected "$D/checkpoints/61380.state" --exe build/ga2_boot --counters --output build/recheck-61380-damage
python3 tools/quartet_shadow_trace.py --inputs "$D/boot-to-61380.txt" --expected "$D/checkpoints/61380.state" --exe build/ga2_boot --output build/recheck-61380-shadow
```

SHA-256: boot input `3dc73f4550cb3fa6bcfb7cc7d1f9615558b37dc4585024ace7ba572e4e86507a`; checkpoint `bb8d1ecc26710124bdcbeaef59cd632f863e1c37e23dacdba5d8f962842e7070`; full boot candidate damage trace `67991e9a92a8066e2ee7650f53793f6dab615deecbe6f6dd19be0d98474d11a6`; 57541–61380 actor CSV `70c0006e7d104ce763d15b206989151c97a4d98b1e023ecda0b82a110244c418`. Byte traces are four bytes per post-frame sample in pad order. The actor trace is checkpoint-relative rather than an independent boot trace.
