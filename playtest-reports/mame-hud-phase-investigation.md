# Opening HUD mismatch: animation state, not an established renderer defect

**Follow-up:** [Natural input alignment](mame-natural-hud-alignment.md) removes the HUD mismatch without editing checkpoint state; it is a comparison fix, not a proven runtime timing fix.

## Result

The remaining Insert Coins mismatch from the [opening shadow investigation](mame-opening-shadow-command.md) is explained locally by two guest work-RAM bytes that **already differed at the aligned baseline**. No production timing or renderer change is justified by this experiment. The two machines were separately booted, their Coin/Start timelines differ, and their other CPU, RAM and device states are not fully equal. This work does not locate the first boot-time cause of the HUD phase difference, prove the native CPU timing is correct, or validate against hardware.

At native frame 1519 / MAME frame 4019, the HUD object at `0x204a60` has these hexadecimal byte values:

| Address | Native baseline | Reference baseline | Observed use |
| --- | ---: | ---: | --- |
| `0x204a98` | `01` | `02` | Byte at object offset `0x38`; guest decrements and reloads it. |
| `0x204a9c` | `13` | `09` | Byte at object offset `0x3c`; guest updates an animation step. |
| `0x204a66`–`0x204a69` | `7c 4d 16 00` | `dc 4c 16 00` | Current guest sprite-definition pointer, also already different. |

The earliest established difference for this comparison is therefore at its starting sample, **not** a newly identified instruction divergence. In the native write trace, guest PC `0x133ead` decrements the first byte, `0x133ec8` reloads it, `0x133f29` writes the second byte, and `0x133f1f` writes the definition pointer. For example, at native work counter 1840 the first goes `01→00` and the second `13→00`. A reference trace also records these PCs updating the corresponding bytes; at reference work counter 4024, the first goes `01→00` and the second `0d→0e`. Guest PC `0x132c9d` writes the selected sprite address to `0x40804c`. This traces the local visual difference back to state being consumed by ordinary guest code, but does not explain why that state differed earlier.

## Intervention and controls

Starting from the archived native frame-1519 checkpoint, a **diagnostic copy only** substitutes the two reference baseline bytes into `0x204a98` and `0x204a9c`. It does not copy the rest of the object, change production code, or write the original checkpoint. The fresh-boot reference continues with the archived shifted Coin/Start and jump input. A one-frame video phase shift was selected empirically in the previous investigation: native frames 1529–1919, every ten frames, are compared to clean MAME frames 4030–4420. The reference input has one neutral frame appended for the last video capture. This pairing is local to the tested run; it is not a global timing rule.

| Native checkpoint | Mismatching RGB555 pixels, summed across 40 frames | Frames with zero pixel mismatches |
| --- | ---: | ---: |
| Original | 7,347 | 0 |
| Substitute `0x204a98` only | 7,319 | 0 |
| Substitute `0x204a9c` only | 1,500 | 27 |
| Substitute both | **0** | **40** |

All 40 original mismatches lie inside x=210–271, y=12–19. Pixel channels are shifted right by three before comparison because the native preview expands RGB555 by bit replication, while this reference produces five-bit channels shifted left. A zero here means matching **sampled RGB555 output**, not identical 8-bit PPM bytes, full machine state, all frames, or future gameplay. The 40 samples cover 2,867,200 pixels but are ten frames apart.

In all three intervention variants and the original replay, the 160-byte P1 and slot 8/9 samples matched the archived reference for all 400 post-baseline frames. These object comparisons do not cover every state region. The reference work-RAM write tracer was separately combined with the existing telemetry patch: its 4019 baseline work RAM and all 255 slot-shaped blocks at each of 401 reference samples matched the earlier telemetry run. Some blocks contain non-object data. Its separately captured frame 4036 also matched the clean reference PPM; this finite check does not establish that the tracing build is always behavior-neutral. Native traced versus untraced frame-1535 checkpoints matched byte-for-byte.

Example images:

- [Original native frame 1529](evidence/mame-hud-phase/native-original-1529.png)
- [Two-byte diagnostic intervention, native frame 1529](evidence/mame-hud-phase/native-intervention-1529.png)
- [Clean reference frame 4030](evidence/mame-hud-phase/mame-clean-4030.png)

## Reproduction and preserved evidence

Build native and the clean pinned MAME core, and prepare `build/mame-rom/ga2j.zip`, as described in the [opening alignment setup](mame-opening-alignment.md#reproduce-the-opening-alignment). The runner validates the archived checkpoint and reference baseline hashes, refuses to overwrite an output directory, verifies the reference ROM mapping, and writes the altered checkpoint only into that output. It uses the repository's initialized `ga2-settings.bin.txt` by default; the recorded seed SHA-256 is `c36c4ca45c5d339f533dff9cadb08176763fe93a42cd1a679ecc545f6a97aa05`.

```sh
make -j4 prep build/ga2_boot
python3 tools/mame_hud_phase_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot --output build/hud-both
python3 tools/mame_hud_phase_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot --output build/hud-countdown --bytes countdown
python3 tools/mame_hud_phase_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot --output build/hud-index --bytes index
make -j4 test
```

Each output contains 40 native original, native intervened and MAME frames, 400-frame native RAM dumps and P1/slot samples, and a per-frame `summary.json`. For offline verification, [hud-phase](../playtest-checkpoints/reference/mame2003-plus/hud-phase/) stores the summaries, diagnostic traces, intervened slot samples, and `frames.zip` with all 200 PPMs (clean reference, original native and the three interventions). Unit tests recompute every image comparison and verify trace/artifact hashes. Archived frame and trace SHA-256 values are in `manifest.json`.

The diagnostic-only patches are `tools/reference-patches/native-hud-write-trace-experiment.patch`, `mame2003-ga2-hud-workram-trace-experiment.patch`, and `mame2003-ga2-hud-spriteram-trace-experiment.patch`; they are not runtime fixes. Apply them only to disposable copies with `git apply --unidiff-zero`, rebuilding the relevant native binary or reference core. The work-RAM tracer substitutes a logging write handler for the ordinary MAME RAM write and is not an upstream patch. The telemetry control additionally applies `mame2003-ga2-ram-telemetry-experiment.patch` to a separate disposable reference checkout. The saved logs and tested finite controls document exactly what those instrumented runs observed.
