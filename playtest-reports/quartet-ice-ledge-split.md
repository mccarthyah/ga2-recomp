# Split-pad icy ledge investigation

**Follow-up:** [Staggered crossing](quartet-ice-crossing.md) shows that the >400 shadow-Y screen can flag transient values during a native jump that visually reaches the far platform. Do not treat that screen by itself as a fall or landing oracle.

## Important correction to the earlier endpoint filter

The previous [frame-52020 ledge report](quartet-ice-ledge.md) correctly qualified the candidate bytes as unvalidated, but the new position probe makes the limitation concrete. In a neutral probe from that state, player-associated shadow Y readings at frame 52021 were **1354, 1359, 84, 1374**, even though candidate damage/counter bytes at 52020 were all 2. At 51721, immediately before the differing approach, the corresponding readings were **91, 92, 90, 93**. These are native object-stream values, not validated life/fall/landing oracles; the high readings are concerning position outliers, not a proven death. Slot presence and the bytes alone cannot establish that the quartet remained safely on the platforms. Exact neutral probes are retained in `quartet-ice-ledge-split-*-observation.txt`.

## Split-pad alternative

A new action search branches from the prior 51720 checkpoint. It independently steers pad 3 and the other three pads, with period 24 or 40, stagger 0 or 5, four-frame jump or attack+jump pulses, directions 64/80/96/128, and **no automatic magic**. Each trial records every frame's native shadow Y; the search flags values greater than 400 or missing shadows. This threshold is an exploratory screen, not a validated fall detector. All four pads may still be airborne or in another non-surviving state without an outlier. The detailed inputs, states and finite search grids are under `playtest-checkpoints/quartet/ice-ledge-split/`.

| End frame | Selected input case | Selected interval max shadow Y, pads 1–4 |
|---:|---|---|
| 52020 | `common128-p364-p40-s5-a3` | `[91, 90, 91, 92]` (from 51720) |
| 52220 | `common64-p380-p40-s0-a3` | `[91, 90, 146, 99]` |
| 52370 | `common128-p396-p24-s0-a3` | `[83, 83, 136, 91]` |
| 52520 | `common80-p3128-p24-s5-a3` | `[146, 145, 82, 147]` |

An independent boot replay through **52520** matched the checkpoint; there were no late Starts, practice locks or missing player-associated slots after joining, the candidate damage bytes remained nonzero and candidate counters stayed 2. A separate full boot replay recorded raw shadow Y for all four pads on every frame: from frame 3201–52520 the maxima were **243, 243, 245, 244**, with no missing values and no value over 400. This materially strengthens the telemetry record but **does not prove deathless survival or a successful jump/landing**, and it is not a hardware or MAME comparison. The last image still shows the quartet around the left platform and an active GO prompt, not a clear crossing.

At this 52520 checkpoint, 0/128 150-frame split-pad cases met both positive-byte/counter and no-outlier criteria; all 128 50-frame cases retained endpoint candidate bytes, but none avoided a shadow outlier or missing shadow. From a different 52520 state, 28/128 150-frame cases met both screens, mostly moving left; these are exploratory endpoints, not confirmed landings. The earlier 52020 forward split state showed the same issue: 128/128 50-frame endpoint byte filters passed while 0/128 passed the shadow screen. This illustrates why endpoint-only screening is insufficient.

Seventeen matrices contain 1784 exact case inputs and endpoint hashes; selected screenshots, native checkpoints, boot logs, candidate-byte and shadow traces, audits and 75 solo-P1 jump/control input logs are archived. The solo experiment used `jump_sweep.py stern-interior` **with its checkpoint overridden to the quartet frame 51720**; 75 cases completed without a native stop. Its inherited scenario-description text refers to Stern's Stage 4 interior and is not the actual location of the overridden checkpoint. It is neither a matched Stern/MAME test nor evidence of four simultaneous successful jumps.

## Reproduction

After `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/ice-ledge-split/boot-to-52520.txt --expected playtest-checkpoints/quartet/ice-ledge-split/checkpoints/52520.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/ice-ledge-split/boot-to-52520.txt --expected playtest-checkpoints/quartet/ice-ledge-split/checkpoints/52520.state --exe build/ga2_boot --counters --output build/recheck-ledge52520-damage
python3 tools/quartet_shadow_trace.py --inputs playtest-checkpoints/quartet/ice-ledge-split/boot-to-52520.txt --expected playtest-checkpoints/quartet/ice-ledge-split/checkpoints/52520.state --exe build/ga2_boot --output build/recheck-ledge52520-shadow
```

Input SHA-256 `f81a0660be2d6ed8fa624d691e5dcac3e2977a7c9e3cfae9d03f6e487d75242f`; native checkpoint `83718ee4fb0b7b043ff0c500e412f3dca134a16b7b18dbb8e0080135afa9146e`; candidate damage trace `44e04e2d597819b9487f316442209682350d3996893b33c90fd8b0f8cfe71c61`; shadow trace `7be7bd010d126e5587fb06ff5db865640bc5221091115dad775604b3d9931fee`. Shadow trace format: one-based post-frame, four unsigned 16-bit little-endian values per frame, pad order; 65535 means missing slot. The uninterrupted no-lock quartet clear, validated survival oracle, ledge landing and matched MAME/native Stern Stage 4 comparison remain open.
