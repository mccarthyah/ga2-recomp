# Sprite scanout, tile controls, and scrolling phase

## Fixes

Two renderer omissions found while investigating the scrolling difference are now implemented:

- Sprite-controller X/Y flip bits reverse **sprite scanout**, independently of the sprite drawing commands. The renderer uses the live control register; it still does not emulate control latching.
- Video control bits `0x1000` and `0x2000` independently suppress NBG2 and NBG3, respectively, as in the pinned reference. This does not implement the bitmap layer.

C++ tests cover both screen widths, each flip combination, an actual composited flipped sprite, and both tile-disable bits. A later fix routes the browser adapter through the same compositor as native PPM output; previously it ignored sprite scanout flips. `tools/check_web.cjs` checks the actual WebAssembly renderer against the archived native frames for these artificial flips. A fresh 120-pair natural combat replay retains the previous results: 32,930 differing RGB555 pixels in advance-fight and 61,057 in advance-jump, exclusively at the two scrolling samples. To compare the new behavior with MAME, the experiments below force control bits in an otherwise naturally aligned opening frame. These are **artificial interventions**, not claims that the game normally uses these settings in this frame.

| Intervention at native 1558 / MAME 4030 | Reference changed pixels | Old native vs reference | Fixed native vs reference |
| --- | ---: | ---: | ---: |
| Suppress NBG3 (with an artificially visible NBG3) | 1,156 | 1,156 | 0 |
| Sprite X flip | 8,000 | 8,000 | 0 |
| Sprite Y flip | 7,645 | 7,645 | 0 |
| Sprite X+Y flip | 7,878 | 7,878 | 0 |

For NBG3, both sides first copy NBG0's tile-page selectors into NBG3 and raise NBG3's priority, so that disabling it produces a visible change. The baseline for that row uses this setup without the disable bit; it also matches in RGB555. For the flip rows the baseline is the normal frame. The reference patch temporarily changes only the listed inputs during that video update and restores them afterward; its no-intervention frame is byte-identical to the archived clean reference. Matching the output does not prove complete device-state equivalence or real-hardware behavior. RGB555 comparisons shift each color channel right three bits.

[Native before X flip](evidence/mame-render-controls/native-flip-before.png) · [Native after X flip](evidence/mame-render-controls/native-flip-after.png) · [Intervened MAME](evidence/mame-render-controls/mame-flip.png)

## Scrolling investigation: not fixed yet

The prior [combat comparison](mame-combat-color-offset.md) found large differences at offsets 130 and 180 during scrolling. At the former, native frame 1678 has NBG0 horizontal scroll `48`; the reference's read-only video trace reports `48` at MAME frame 4149 and `49` at frame 4150. Native frame 1679 also has scroll `49`. The traced MAME frame 4150 is byte-identical to its clean capture.

A diagnostic hybrid uses frame 1678's native sprite state and frame 1679's video RAM, without executing the guest or altering either checkpoint. It matches MAME frame 4150 in RGB555 at every pixel, versus 16,794 differing pixels for the unmodified frame 1678. Across 36 consecutive pairs, native frames 1648–1683 / reference frames 4120–4155, the same construction gives **zero** differing RGB555 pixels for both advance-fight and advance-jump, down from totals of 972,305 and 969,146 respectively. The hybrid is not a naturally rendered frame and is not a production fix.

MAME swaps two sprite buffers and renders the list into the back buffer; the native preview renders the live list instead. The observed relative phase is consistent with missing sprite buffering, but the hybrid alone does not establish the exact event timing, control latching, erase/manual/30 Hz behavior, checkpoint semantics, or behavior outside these windows. Applying a global frame offset or merely delaying all sprites would be unsafe. A proper fix needs the reference's buffer lifecycle and validation across boot, replay, save/load and other scenes.

The [archive](../playtest-checkpoints/reference/mame2003-plus/render-controls/) includes the experimental frames and metrics, native checkpoints, one raw hybrid comparison, the read-only register trace and hashes. The 36-frame totals are recorded from the diagnostic replay; only the representative hybrid frame is archived, not all of its intermediate checkpoints and frames. Full state, audio, later gameplay and hardware equivalence are not established. The reference is the same older imperfect-video MAME core used in prior reports.

## Reproduce the interventions

Prepare the native program/graphics, historical reference ROM and pinned clean MAME core using the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). The archived `native-1558.state` is an unedited naturally aligned jump replay checkpoint; its SHA-256 is `a53322142d18e076d8b295729f6ae79717ee06d1f01b17539411e17fbfe141ce`. The old renderer used revision `7f817d1`. All output directories below must be new:

```sh
make -j4 prep build/ga2_boot
mkdir -p build/render-controls/old
cp src/{machine.h,checkpoint.h,text_layer.h,sprite_preview.h} build/render-controls/old/
git show 7f817d1:src/tile_preview.h > build/render-controls/old/tile_preview.h
c++ -O2 -std=c++20 -Ibuild/render-controls/old tools/render_control_probe.cpp -o build/render-controls/old-probe
c++ -O2 -std=c++20 -Isrc tools/render_control_probe.cpp -o build/render-controls/new-probe
state=playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state
for mode in 0 1 2 3 4 5; do
  for v in old new; do
    build/render-controls/$v-probe "$state" build/program.bin build/roms/ga2_tiles.bin \
      build/roms/ga2_sprites.bin "$mode" build/render-controls/$v-$mode.ppm
  done
done
cp -a build/mame2003-plus build/render-controls/mame-patched
git -C build/render-controls/mame-patched apply --unidiff-zero \
  ../../../tools/reference-patches/mame2003-ga2-render-control-intervention.patch
make -C build/render-controls/mame-patched -j4
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
import os
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/render-controls'
host = out / 'host'
compile_host(out / 'mame-patched', host)
inputs = root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt'
for mode in (0, 1, 2, 3, 4, 5):
    os.environ['GA2_RENDER_EXPERIMENT'] = str(mode)
    host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
             out, f'mame-{mode}', inputs, 4030, 4030, 1)
PY
make -j4 test
```

Modes 0, 1, 2, 3, 4, 5 mean normal, NBG3 disabled, X flip, NBG3 setup only, Y flip, and X+Y flip. Compare each PPM pair with `tools/mame_hud_phase_probe.py`'s `compare_frames`, not raw bytes. The reference patch is disposable and must not be applied to the clean build.

Reproduce the representative scroll hybrid from archived, unmodified native states:

```sh
c++ -O2 -std=c++20 -Isrc tools/sprite_phase_probe.cpp -o build/render-controls/phase-probe
s=playtest-checkpoints/reference/mame2003-plus/render-controls
build/render-controls/phase-probe "$s/native-1678.state" "$s/native-1679.state" \
  build/program.bin build/roms/ga2_tiles.bin build/roms/ga2_sprites.bin \
  build/render-controls/hybrid.ppm
```

Compare this with `mame.ppm` in the archive's `scroll-sample-frames.zip`. The probe copies the second checkpoint's entire video RAM into an in-memory copy of the first and writes a PPM; it never writes a checkpoint. The separate `mame2003-ga2-scroll-register-trace-experiment.patch` is read-only instrumentation, not a runtime change.
