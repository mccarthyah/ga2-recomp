# Bitmap layer in the partial compositor

## Result

The compositor now renders the System 32 bitmap layer in 4-bit and 8-bit modes, including its scroll/wrap, zero-pen transparency, palette selection and mixer priority. Bitmap window 4 uses the shared clipping logic; bitmap pixels also participate in the existing RGB-offset, blending and sprite-shadow mixer paths. The reference does not globally flip bitmap scanout, although it flips the bitmap clip rectangle.

The bitmap is disabled in the naturally aligned opening sample, so this is verified with **artificial interventions**, not a claim of an observed natural gameplay improvement. At native frame 1558 / MAME frame 4030, both sides receive the same bitmap pattern, palette and control values in memory for a single render. The reference patch marks modified tilemap entries dirty and restores the edited words afterward; its no-intervention frame is byte-identical to the archived clean reference. The checkpoint on disk is never changed.

| Intervention | Old native RGB555 differing pixels | Fixed |
| --- | ---: | ---: |
| 4bpp | 12,842 | 0 |
| 8bpp | 8,965 | 0 |
| 4bpp, clip inside / outside | 4,483 / 8,359 | 0 / 0 |
| 4bpp, blending enabled | 12,824 | 0 |
| 4bpp, global flip | 13,001 | 0 |
| Bitmap behind higher-priority layers | 0 | 0 |
| 8bpp, scrolling and wrapping | 8,761 | 0 |
| Flipped clip inside / outside | 5,774 / 15,516 | 0 / 0 |

The synthetic pattern uses bitmap RAM that overlaps tile RAM; reference tile-cache invalidation is required to make the intervention comparable. The flipped clip tests wrap through bitmap row 511, which overlaps the video-control region. There the naturally booted native and MAME NBG3 page selector differed (`0x0f00` vs `0x0800`), causing one unrelated pixel mismatch when interpreted as bitmap data. Those two artificial tests explicitly set the word to `0x0800` on both sides. This is experimental normalization, **not** a production state change or proof of full-state equality. RGB555 comparison shifts the eight-bit channels right by three.

[Old native](evidence/mame-bitmap-layer/native-before.png) · [Fixed native](evidence/mame-bitmap-layer/native-after.png) · [Intervened reference](evidence/mame-bitmap-layer/mame-intervened.png)

Unit tests also cover nibble and byte order, source wrapping, pen-zero transparency, window 4, priority and a bitmap blend. These finite synthetic comparisons use the older pinned MAME core, not hardware; other game states and bitmap interactions remain unverified. A fresh natural 120-pair combat run retained the previous totals (32,930 fight, 61,057 jump differing RGB555 pixels), all in the two sampled scrolling offsets. This does not fix the separate [sprite-buffer phase issue](mame-render-controls-and-scroll.md). Sprite buffering/latching, display blanking and audio remain unimplemented or incomplete.

The [archive](../playtest-checkpoints/reference/mame2003-plus/bitmap-layer/) contains 33 PPMs, individual comparison records and hashes. The unmodified starting checkpoint is [native frame 1558](../playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state). No ROM data is archived.

## Reproduce

Prepare the native program/graphics and the pinned clean MAME core and historical ROM using the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). Output directories must be new; the old renderer is revision `2df9590`.

```sh
make -j4 prep build/ga2_boot
mkdir -p build/bitmap-test/old
cp src/{machine.h,checkpoint.h,text_layer.h,sprite_preview.h} build/bitmap-test/old/
git show 2df9590:src/tile_preview.h > build/bitmap-test/old/tile_preview.h
c++ -O2 -std=c++20 -Ibuild/bitmap-test/old tools/bitmap_probe.cpp -o build/bitmap-test/old-probe
c++ -O2 -std=c++20 -Isrc tools/bitmap_probe.cpp -o build/bitmap-test/new-probe
state=playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state
for mode in $(seq 0 10); do
  for v in old new; do
    build/bitmap-test/$v-probe "$state" build/program.bin build/roms/ga2_tiles.bin \
      build/roms/ga2_sprites.bin "$mode" build/bitmap-test/$v-$mode.ppm
  done
done
cp -a build/mame2003-plus build/bitmap-test/mame-patched
git -C build/bitmap-test/mame-patched apply --unidiff-zero \
  ../../../tools/reference-patches/mame2003-ga2-bitmap-intervention.patch
make -C build/bitmap-test/mame-patched -j4
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
import os
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/bitmap-test'
host = out / 'host'
compile_host(out / 'mame-patched', host)
inputs = root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt'
for mode in range(11):
    os.environ['GA2_BITMAP_EXPERIMENT'] = str(mode)
    host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
             out, f'mame-{mode}', inputs, 4030, 4030, 1)
PY
make -j4 test
```

Modes 0–10 are normal, 4bpp, 8bpp, clip inside, clip outside, blending, global flip, low priority, 8bpp scroll/wrap, flipped clip inside and flipped clip outside. Compare corresponding PPMs with `compare_frames` from `tools/mame_hud_phase_probe.py`. The reference patch is disposable and must not be applied to the clean core.
