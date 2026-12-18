# Tile clipping and flipped text

## Changes

The partial compositor now honors the four tile planes' clip enable and inside/outside bits, the union of selected windows, and the per-scanline X bounds for windows 2 and 3. Window edges are inclusive; a `0xffff` line bound suppresses that line's window. The clipping calculation accounts for global flip and screen width. Text and the unimplemented bitmap layer do not use these tile-plane clipping controls.

A separate omission surfaced while testing flipped clipping: globally flipped text used the 512×256 text-map dimensions as the flip origin. The pinned reference flips it around the **visible** 320×224 or 416×224 screen instead. The compositor now passes its actual output width, and the standalone 416-wide text preview uses its own output width.

## Controlled reference comparisons

The opening frame normally has tile clipping disabled. To exercise it, disposable interventions configure identical registers and line tables in native frame 1558 and MAME frame 4030. They are **artificial tests**, not evidence that these settings naturally occur there. The reference restores the edited registers and table after the tested update. Its no-intervention frame is byte-identical to the archived clean MAME frame. RGB555 comparisons shift each 8-bit channel right by three.

| Test | Old native differing pixels | Fixed differing pixels |
| --- | ---: | ---: |
| NBG0, one rectangle, clip inside | 24,122 | 0 |
| NBG0, one rectangle, clip outside | 7,243 | 0 |
| NBG0, union of overlapping rectangles | 20,338 | 0 |
| NBG0, per-line window 2 | 20,971 | 0 |
| NBG0, per-line window 3 | 20,355 | 0 |
| NBG0, both per-line windows, clip outside | 20,013 | 0 |
| NBG0, global flip and clip (text disabled to isolate clipping) | 22,743 | 0 |
| NBG0, global flip and clip (text enabled) | 24,038 | 0 |
| Global flip, text enabled, clipping disabled | 1,879 | 0 |
| NBG1, clip inside / outside | 23,203 / 11,956 | 0 / 0 |
| NBG0, global flip and per-line window 2 | 20,977 | 0 |

Per-line tests use varying bounds and sentinel lines; their setup also changes the row-table configuration, so the number of reference pixels that change from the ordinary frame is not exclusively a measure of clipping. Unit tests additionally exercise all four tile-layer control mappings, empty and overlapping window selections, boundary pixels, both widths, inverted line ranges and sentinel values. The MAME frame interventions above cover NBG0/1 at 320 pixels, not every layer, width, game state or hardware behavior.

[Before NBG0 clip](evidence/mame-tile-clipping/native-before.png) · [After](evidence/mame-tile-clipping/native-after.png) · [Intervened reference](evidence/mame-tile-clipping/mame-intervened.png)

A fresh natural 120-pair combat comparison retained the prior results (32,930 and 61,057 differing RGB555 pixels on the fight and jump routes respectively, confined to the two sampled scrolling offsets). These changes do **not** fix the separate sprite-buffer phase issue described in [the previous report](mame-render-controls-and-scroll.md). Bitmap rendering, sprite buffering/latching, audio and full-machine equivalence remain outside the demonstrated coverage.

The [evidence archive](../playtest-checkpoints/reference/mame2003-plus/tile-clipping/) contains the 42 PPM frames, comparison results, provenance and hashes. The checkpoint is the already archived, unmodified [native frame 1558](../playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state). No ROM data is archived.

## Reproduce

Prepare the native program/graphics and the pinned clean MAME core and historical reference ROM using the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). The output directory must be new. The old renderer is revision `7b2fa5a`.

```sh
make -j4 prep build/ga2_boot
mkdir -p build/tile-clip-test/old
cp src/{machine.h,checkpoint.h,sprite_preview.h} build/tile-clip-test/old/
git show 7b2fa5a:src/text_layer.h > build/tile-clip-test/old/text_layer.h
git show 7b2fa5a:src/tile_preview.h > build/tile-clip-test/old/tile_preview.h
c++ -O2 -std=c++20 -Ibuild/tile-clip-test/old tools/tile_clip_probe.cpp -o build/tile-clip-test/old-probe
c++ -O2 -std=c++20 -Isrc tools/tile_clip_probe.cpp -o build/tile-clip-test/new-probe
state=playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state
for mode in $(seq 0 13); do
  for v in old new; do
    build/tile-clip-test/$v-probe "$state" build/program.bin build/roms/ga2_tiles.bin \
      build/roms/ga2_sprites.bin "$mode" build/tile-clip-test/$v-$mode.ppm
  done
done
cp -a build/mame2003-plus build/tile-clip-test/mame-patched
git -C build/tile-clip-test/mame-patched apply --unidiff-zero \
  ../../../tools/reference-patches/mame2003-ga2-tile-clip-intervention.patch
make -C build/tile-clip-test/mame-patched -j4
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
import os
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/tile-clip-test'
host = out / 'host'
compile_host(out / 'mame-patched', host)
inputs = root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt'
for mode in range(14):
    os.environ['GA2_CLIP_EXPERIMENT'] = str(mode)
    host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
             out, f'mame-{mode}', inputs, 4030, 4030, 1)
PY
make -j4 test
```

Modes 0–6 are normal, inside, outside, two-window union, per-line window 2, per-line window 3, and both per-line windows outside. Mode 7 is flipped clipping with text disabled; 8 is its unclipped control. Modes 9 and 10 repeat these with text enabled. Modes 11/12 clip NBG1 inside/outside; 13 combines global flip and per-line window 2. Compare corresponding PPMs with `compare_frames` from `tools/mame_hud_phase_probe.py`, not raw bytes. The patch is a disposable intervention; do not apply it to the clean reference build.
