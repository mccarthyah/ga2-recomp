# Earlier no-lock quartet route and boss search

The native route reaches a forest boss encounter by frame 13220 with all four HUDs present, no practice locks, and no late Start. Independently replaying the complete inputs from boot reproduced the exact checkpoint. From frame 3201 through 13220 all four candidate damage bytes stayed above zero, and all four candidate counters remained at 2. These addresses and counters are not independently validated as complete life-state indicators, so this is **not proof of individual deathlessness or a game clear**. A matched Stern Stage 4 MAME comparison is still outstanding.

| Frame | Observation | Candidate damage bytes P1–P4 | Candidate counters | Native state SHA-256 |
|---:|---|---|---|---|
| 6400 | rock approach | 24,14,16,22 | 2,2,2,2 | `892fe63295d44cd0a67869043793d5331b09d114214070adf3b5c84750374d62` |
| 6720 | simultaneous diagonal crossing | 24,14,16,22 | 2,2,2,2 | `422a259ef2fb10a119dd78085e9be9d9fd8d4d2656ae6cb52175529a2ecab69b` |
| 10220 | waterfall | 18,14,10,16 | 2,2,2,2 | `9d6572692423588f1029db5150302ac9a5148e5b0ef6726663a9ba49a89178c7` |
| 11720 | beyond waterfall | 10,12,6,14 | 2,2,2,2 | `de705beac3ae8a84c756759a5565c31676705371c015d0d5c29149f4ff449805` |
| 13220 | boss encounter | 6,10,4,12 | 2,2,2,2 | `a6f1b99725ce868e58d22c489bb295003583bb77ec234449b94f01e5990abf9b` |

Complete 13220-frame input SHA-256: `d8423770d14fb83cedf985ba2172708eabe1a8f1655a3ef5697b5e13ba7bec1f`. The [boot audit](quartet-early-audit-13220-pulse.json) reports zero magic-lock frames, zero health-lock frames, zero late Starts, and no missing player-associated slots from frame 3201 onward. The full interleaved damage trace SHA-256 is `ca3a89d83b0dd06461f9e8edce6dd3e40464d10876fd4c701706263a48b707fa`. [Control probe](quartet-early-boss-13220-controls.txt) changed 219, 171, 165 and 182 of 220 comparable frames, respectively; this demonstrates sensitivity to individual pad changes in that window, not continuous survival. [Screenshots](evidence/quartet-early-boss/) and [input segments, states and traces](../playtest-checkpoints/quartet/early-boss/) are preserved.

## Search and negative results

A 320-frame diagonal simultaneous jump at the rock, instead of continuing to the later rock checkpoint, was followed by 3500 frames of direction 80/action 3 to the waterfall. A 24-case 1500-frame waterfall pulse matrix used right or down-right (64 or 80), periods 24, 40 or 60, widths 4 or 8, and pad phase offsets 0 or 5 frames. Each pad input was `direction | (3 if (local_frame + stagger * pad_index) % period < width else 0)`; P1 also used render bit 1024 except on the last frame. Synchronous right, period 60, width 4, selected frame 11720. A second matrix with the same parameters from that checkpoint selected down-right, period 60, width 4, stagger 5, at frame 13220. Inputs and endpoint summaries for all 48 trials are kept; individual endpoints are not boot audits. `scroll` is scene-relative, so do not compare it as a global distance across transitions.

From the boss checkpoint, three 3500-frame continuation attempts—aim-live ground attacks, pickup, and rightward jump attacks—did not preserve all four candidate counters. A further 24-case pulse matrix through frame 14720 also had no endpoint with all four candidate counters 2 and all four candidate damage bytes positive. The best endpoint by counter count had two zero candidate bytes, so does not establish a viable no-loss continuation. Matrix and follow-up logs are alternatives, not a cleared route. A separately tested aim-live path from 10220 reached the boss area by frame 16220 with all four counters at 1; independent full damage tracing found zero-to-24 resets coincident with all four counter decrements. The earlier damage-store investigation associated those decrements with native PC `0x101642`, but counter semantics remain unverified.

## Reproduce the audited checkpoint

After the standard native build (`make -j4 prep`), from the repository root:

```sh
D=playtest-checkpoints/quartet/early-boss
cat playtest-checkpoints/quartet/no-lock-progress/01-boot-to-3200.txt "$D"/segments/*.txt | cmp - "$D/boot-to-boss-13220.txt"
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-boss-13220.txt" --expected "$D/checkpoints/13220-boss.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-boss-13220.txt" --expected "$D/checkpoints/13220-boss.state" --exe build/ga2_boot --counters --output build/replay-early-boss-trace
python3 tools/check_coop_controls.py ga2-settings.bin.txt "$D/checkpoints/13220-boss.state" --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
```

To rerun an individual fixed-input pulse trial from a checkpoint, concatenate the preceding boot-route prefix and that trial's recorded input, generate its endpoint state, and invoke the same audit/trace tools with that state as `--expected`. The trial summaries contain exact input and state hashes. Inputs were generated with no health or magic lock bits; the native emulator and experimental MAME reference have not been shown to agree at this encounter.
