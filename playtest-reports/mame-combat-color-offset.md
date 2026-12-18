# System 32 mixer color offsets in a combat replay

## Result

A naturally aligned Scene 1 replay exposed missing mixer RGB offsets during the continue-screen fade. The native renderer previously displayed the scene too brightly. It now applies the two signed six-bit offset banks per layer before blend, shadow and clamp, following the pinned MAME 2003-Plus implementation. The reference's grayscale modes remain unfinished there and are approximated the same way here; this is not a claim that grayscale hardware behavior is implemented.

At native frame 3528 / clean MAME frame 6000 (fight offset 1980), the mixer has `0x3e=c000`, `0x40=0038`, `0x42=0038`, and `0x44=0038`: bank 0 supplies -8 to each RGB channel. The native frame's RGB555 mismatch fell from **65,396 pixels to zero** out of 71,680. The saved native machine state at this point was byte-identical before and after the renderer change; no RAM or input state was edited. The same sampled work-RAM P1 block and all 255 fixed 160-byte slot-shaped blocks matched reference telemetry at that offset.

[Before](evidence/mame-combat-color-offset/native-before.png) · [After](evidence/mame-combat-color-offset/native-after.png) · [Clean MAME](evidence/mame-combat-color-offset/mame-clean.png)

| Route | Sampled pairs | RGB555 differing pixels before | After | Pairs still differing |
| --- | ---: | ---: | ---: | --- |
| Advance and fight | 60 | 897,298 | 32,930 | offsets 130, 180 |
| Advance and jump | 60 | 1,183,786 | 61,057 | offsets 130, 180 |

Frames are sampled every 50 offsets from 30 through 2980. All 14 fight fade samples at offsets 1980–2630 and all 18 jump fade samples at offsets 1630–2480 went from substantial differences to RGB555 equality; the remaining samples were unchanged. An independently rerun clean reference/video probe reproduced the post-fix results. Comparisons shift each RGB channel right three bits; equality is not necessarily byte-identical PPM output.

There is an **earlier, separate scrolling discrepancy** at offsets 130 and 180. A denser window showed ground pixels at native frames 1650–1680 matching MAME one video frame earlier, but other regions did not establish a simple whole-frame shift. This observation does not justify changing global timing. The present fix does not resolve or explain that discrepancy.

## Scope and evidence

The existing natural alignment uses the 29-frame later native character-selection input and an empirically shifted reference Coin/Start; neither edits game state. Native baseline 1548 is paired with MAME RAM baseline 4019, and reference video is locally captured one frame later. The 3001-sample telemetry run found no P1 or 255 slot-shaped block differences for these two inputs, but 86 of 65,536 baseline work-RAM bytes differed. Some slot-shaped blocks are not live objects, and the P1 handler becomes zero later in the replay (fight offset 2645, jump offset 2495). Consequently, late equality does not demonstrate survival, progression, full-state, audio, or hardware equivalence. The older MAME core is a reference, not hardware.

The [archive](../playtest-checkpoints/reference/mame2003-plus/combat-color-offset/) retains the matched native fade checkpoint, three original PPM frames, before/after sample comparisons, independently reproduced post-fix summary, telemetry summary and hashes. The prior [natural HUD alignment report](mame-natural-hud-alignment.md) documents the baseline and its limitations. Unit tests exercise signed offsets, selection modes and layers, saturation, and offset ordering with blending and shadow. The natural fade verifies an actual offset case against clean MAME; the synthetic ordering tests reflect reference source behavior, not independent hardware measurements.

## Reproduce

Prepare the validated ROM, native build, and clean pinned MAME core using the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). Output directories must not already exist:

```sh
make -j4 prep build/ga2_boot
python3 tools/mame_combat_video_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot \
  --output build/combat-video-repro
make -j4 test
```

The probe loads the archived naturally booted native baseline without modifying it, generates both input timelines, boots clean MAME separately, and compares the 120 sampled RGB555 frames. It records hashes and individual results in `summary.json`. To reproduce the independently sampled RAM comparison as well, prepare the separate telemetry build as documented in the opening setup, then run:

```sh
python3 tools/mame_opening_differential.py --source build/mame2003-plus \
  --experimental-source build/mame2003-telemetry --rom build/mame-rom/ga2j.zip \
  --exe build/ga2_boot --output build/combat-ram-repro --frames 3001 \
  --reference-start-shift -576 --native-select-delay 29 \
  --cases advance-fight advance-jump
```

The before measurements were captured with native revision `2dc7070`; the post-fix probe alone does not regenerate those measurements. Builds and ROMs remain local.
