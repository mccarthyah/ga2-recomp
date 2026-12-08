# Fixing the opening comparison's HUD phase

## Result

The [previous investigation](mame-hud-phase-investigation.md) matched the HUD only by editing two bytes of a diagnostic checkpoint. This follow-up eliminates that edit: **wait 29 additional native frames before confirming character selection**. The native game starts from its normal boot, and the reference keeps its earlier empirically aligned Coin/Start inputs. At native frame 1548 / MAME frame 4019, the HUD animation bytes, game timer and P1 object now match naturally.

This fixes the **comparison setup**, not a demonstrated native-runtime defect. It does not make the two machines fully equivalent: 86 of 65,536 work-RAM bytes still differ at the baseline (the old pairing had 58), and CPU/device state was not exhaustively compared. Both implementations use different boot and frontend timelines, and MAME 2003-Plus is an imperfect reference, not hardware. No frame timing or game RAM has been patched in the runtime.

| Comparison | Previous pairing | Natural input alignment |
| --- | ---: | ---: |
| Native / reference baseline | 1519 / 4019 | 1548 / 4019 |
| Native character-selection Start | 100–109 | 129–138 |
| Reference Coin / Start | 1225–1234 / 1325–1334 | unchanged |
| HUD `0x204a98`, `0x204a9c` | native `01,13`, reference `02,09` | both `02,09` |
| Matching slot-shaped blocks over 401 samples | 254 / 255; block 118 differed | **255 / 255** |
| RGB555 mismatches across 40 sampled jump frames | 7,347 | **0** |

The 255 fixed-size blocks span work RAM from `0x2000a0`; some contain non-object data, so their equality is not proof of 255 live objects. The block comparisons were independently repeated for neutral, Right, Up, Jump and Attack, with 401 samples per case. The native and reference P1 and selected enemy slots also match in every sample. These are finite Scene 1 opening comparisons, not proof of full gameplay correctness or survival.

The video comparison uses clean MAME frames 4030–4420 and naturally booted native frames 1558–1948, at ten-frame intervals. Each reference capture is locally one frontend frame later than the associated RAM-sample pairing; that observed phase is not a general timing rule. RGB channels are shifted right by three to compare their common five-bit values, so this is RGB555 equality, not byte-identical PPMs. Reference input receives one extra neutral frame for the final capture. The 40 comparisons cover 2,867,200 sampled pixels, not all intervening frames or other game scenes.

[Native frame 1558](evidence/mame-natural-hud/native-natural-1558.png) and [clean MAME frame 4030](evidence/mame-hud-phase/mame-clean-4030.png) illustrate the naturally aligned pair. The unadjusted [native frame 1529](evidence/mame-hud-phase/native-original-1529.png) retains the visible HUD color-phase difference.

## Why 29 frames?

Separate disposable write-traced boots found that the HUD object is initialized by the same guest PC `0x101f5f`: at native work counter 319 and reference counter 1320. At the original baseline, the tracing logs record 957 and 2,126 executions respectively of the HUD countdown decrement at `0x133ead` after initialization. They also show pauses in updates, so these counts should not be treated as uninterrupted frontend frames.

After delaying native selection by 29 frames, the native trace records 986 such updates through the naturally delayed baseline: 29 more than the original native run. The reference count remains 2,126. This is consistent with the observed animation-phase alignment. The numbers are empirical for these boot/input timelines, not a proposed constant hardware timing adjustment. An independent full-boot traced native run produced the exact uninstrumented delayed checkpoint. The experimental reference write tracer plus read-only telemetry matched the archived baseline work RAM and 255 slot-shaped blocks over all 401 samples. These checks cover only the recorded windows.

## Reproduce

Prepare the native build, ROMs and separate pinned clean/telemetry MAME builds using the [opening alignment setup](mame-opening-alignment.md#reproduce-the-opening-alignment). Then run:

```sh
make -j4 prep build/ga2_boot
python3 tools/mame_opening_differential.py --source build/mame2003-plus \
  --experimental-source build/mame2003-telemetry --rom build/mame-rom/ga2j.zip \
  --exe build/ga2_boot --output build/natural-alignment --frames 401 \
  --reference-start-shift -576 --native-select-delay 29 \
  --cases neutral right up jump attack
python3 tools/mame_hud_phase_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot \
  --output build/natural-video --natural
make -j4 test
```

The first command starts both implementations from boot and uses the experimental read-only MAME RAM telemetry, not the checkpoint-edit experiment. The video command starts clean MAME from boot and builds an unmodified native checkpoint through actual input playback. Output directories must be new. Defaults preserve the earlier comparison behavior; `--native-select-delay` and `--natural` are opt-in local alignment controls.

The [natural-alignment evidence](../playtest-checkpoints/reference/mame2003-plus/opening-differential/natural-alignment/) includes the 1548 checkpoint, native input timelines and baseline RAM, all five comparison summaries, 40 native RGB frames, video summary, full-boot trace logs and a hash manifest. The MAME inputs and archived slot-shaped blocks are shared with the earlier [aligned controls](../playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/); the natural native block sample hashes match those reference archives exactly. The corresponding clean reference frames remain in the prior [HUD phase archive](../playtest-checkpoints/reference/mame2003-plus/hud-phase/frames.zip). Tests verify the archived pixels, object hashes, timeline offsets, trace hashes and update counts.
