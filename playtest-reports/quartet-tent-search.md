# No-lock quartet continuation into the tent area

Starting at the earlier [frame 18220 post-boss checkpoint](quartet-early-boss-investigation.md), the original 4000-frame Up-with-combat continuation was independently boot-replayed and traced. Candidate damage bytes first hit zero at frame 21498 for P3 and 21660 for P4; the corresponding candidate counters reset from 2 to 1 at frames 21640 and 21751 respectively. This timing is consistent with reserve loss, but neither counter nor damage-byte semantics are independently verified. The trace is preserved as `playtest-checkpoints/quartet/tent-search/traces/original-up-22220/`.

A 500-frame Up continuation to 18720 was used as a branching point. A 40-case 3000-frame fixed-policy matrix varied directions 16/32/64/80/96/128 with pulsed actions 1/2/3, the same directions with the probe's staggered magic policy, and targeted `aim-live --native-lane` with reach 12/24/48/72, actions 1/3 and magic on/off. Many endpoint counter-preserving cases simply stayed in the preceding GO scene; endpoint counters alone are not progress. Two Up cases reached the next area with all candidate counters at 2. A separate 24-case phase/magic matrix generated a third checkpoint at the tent.

| Frame 21720 branch | Candidate damage P1–P4 | Candidate counters | Native checkpoint SHA-256 |
|---|---|---|---|
| Up + jump | 2,8,4,12 | 2,2,2,2 | `8bd85fcd83b5cba4e1e3763f77ef1cf7ff0defdc67892578252c5c5dddab198b` |
| Up + jump/attack | 4,6,2,4 | 2,2,2,2 | `fd64ac944f12ec18aea341d0fa14230a1bd21d824bb57ddfe8d802ea81d0311e` |
| Up phased + magic | 4,6,2,4 | 2,2,2,2 | `5e2d46b145cb6b9a9b2b23bdf56eb37788f6909b408abb2bc1e28cf8d7379e81` |

These three paths were independently replayed from boot and their native checkpoint bytes matched. For each, full per-frame traces show all four candidate damage bytes nonzero and all counters 2 from frame 3201 through 21720. The audits report no magic/health locks or late Starts and no missing player-associated slots after joining. This is stronger evidence than endpoint HUDs, but **does not prove uninterrupted life, landing correctness, or a game clear**. At jump/attack 21720, paired control probes changed 213/198/219/179 of 220 comparable frames, showing individual control sensitivity over that window only. See [screenshots](evidence/quartet-tent-search/) and [audits](quartet-tent-21720-jumpattack-audit.json).

## Follow-ups

From jump/attack 21720, 4000-frame upward jump attacks lost one candidate counter; targeted combat lost counters; item-seeking returned zero candidate counters. Rightward jump attacks retained `[2,2,2,2]` and `[4,6,2,4]` at 25720, but the sampled image still shows the tent and an active enemy, so this is a stalled or unproven progression, not a clear. Four 3000-frame follow-ups from jump-only 21720 and four 2500-frame follow-ups from synced 21720 all had at least one zero/decreased counter at their endpoints. Endpoint checks do not rule out temporary losses followed by resets and are not full boot audits.

A further 48-case 2000-frame phase/magic matrix from jump/attack 21720 had no endpoint retaining all four counters 2 with positive candidate damage bytes. Some advanced visually but spent counters. Inputs and summaries for all cases and independent follow-ups are stored in [tent-search](../playtest-checkpoints/quartet/tent-search/); no individual matrix endpoint should be read as a full-survival audit. `scroll` is scene-relative and cannot establish cross-scene progress on its own. No MAME/hardware comparison was performed at these states; the matched Stern Stage 4 issue and a verified no-lock quartet clear remain open.

## Reproduction

After `make -j4 prep`, from the repository root:

```sh
D=playtest-checkpoints/quartet/tent-search
cat playtest-checkpoints/quartet/early-boss/boot-to-after-boss-18220.txt "$D/segments/09-after-boss-to-18720.txt" "$D/segments/10-18720-to-21720-jumpattack.txt" | cmp - "$D/boot-to-21720-jumpattack.txt"
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-21720-jumpattack.txt" --expected "$D/checkpoints/21720-jumpattack.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-21720-jumpattack.txt" --expected "$D/checkpoints/21720-jumpattack.state" --exe build/ga2_boot --counters --output build/replay-tent-trace
python3 tools/check_coop_controls.py ga2-settings.bin.txt "$D/checkpoints/21720-jumpattack.state" --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
python3 tools/quartet_pulse_sweep.py --checkpoint "$D/checkpoints/18720.state" --output build/replay-tent-entrance-sweep --exe build/ga2_boot --frames 3000 --directions 32 96 --magic
python3 tools/quartet_pulse_sweep.py --checkpoint "$D/checkpoints/21720-jumpattack.state" --output build/replay-tent-combat-sweep --exe build/ga2_boot --frames 2000 --directions 16 32 64 80 --magic
```

The phase generator applies a movement direction plus action 3 when `(local_frame + stagger * pad_index) % period < width`; magic overrides that action with bit 4 when `(local_frame + 61 * pad_index) % 330 < 6`. Periods are 24/40/60, widths 4/8, staggers 0/5. P1 render bit 1024 is set except at the final frame. A fresh run of the new reusable generator reproduced all 12 direction-32 entrance-case input and state hashes; the full matrix has not been independently regenerated with the new tool. All input generation in these runs used locks 0.

## Split-pad regroup probes

Twelve more 3000-frame trials started at the jump/attack checkpoint. For the first 300, 600 or 900 frames, P3 moved left while P1/P2/P4 moved right; all four either stayed in the same vertical lane or also held Up, with either no action or staggered action-3 pulses (`(local_frame + 5 * pad_index) % 24 < 7`). Thereafter they used `aim-live --native-lane --reach 48 --aim-attack 1` with periodic magic. Every endpoint had at least one candidate counter below 2. The 12 exact input logs, hashes and endpoint summaries are in `tent-search/regroup/`; an endpoint screenshot is included. They are failed alternatives, not evidence of a no-loss clear.
