# Display blanking

The composed PPM output now goes fully black when bit 1 of the System 32 I/O CNT latch (`0xc0001c`) is clear. The check covers the entire composition, including backdrop and sprites; it does not alter guest execution. The isolated text-plane diagnostic remains an isolated plane, not a screen output. A later browser-adapter fix makes WebAssembly use the same compositor; previously browser output ignored blanking. The browser parity tests use an artificial checkpoint intervention, not an observed natural blanking event.

This was verified with an **artificial** intervention at naturally aligned native frame 1558 / MAME frame 4030. Both reference and native normally have display enabled (`CNT=0x86`). The native probe clears the bit in an in-memory checkpoint copy; a disposable reference patch blanks the display only for that video update and restores it. The no-intervention reference frame is byte-identical to the clean archived frame.

With the display forced off, the old native renderer disagreed with the reference at 71,425 of 71,680 RGB555 pixels; the fixed renderer matches all pixels, and its PPM body is entirely zero. With the display enabled, old and fixed both match this reference frame in RGB555. These tests use an older MAME core and a synthetic input, not hardware validation or evidence of a natural blanking event. The [archive](../playtest-checkpoints/reference/mame2003-plus/display-blank/) includes the original PPMs, measurements and hashes.

## Reproduce

Prepare the validated ROM, native graphics and clean pinned reference core as in the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). Output directories must be new; the old native renderer is revision `4b86653`.

```sh
make -j4 prep build/ga2_boot
mkdir -p build/blank-test/old
cp src/{machine.h,checkpoint.h,text_layer.h,sprite_preview.h} build/blank-test/old/
git show 4b86653:src/tile_preview.h > build/blank-test/old/tile_preview.h
c++ -O2 -std=c++20 -Ibuild/blank-test/old tools/display_blank_probe.cpp -o build/blank-test/old-probe
c++ -O2 -std=c++20 -Isrc tools/display_blank_probe.cpp -o build/blank-test/new-probe
state=playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state
for mode in 0 1; do
  for v in old new; do
    build/blank-test/$v-probe "$state" build/program.bin build/roms/ga2_tiles.bin \
      build/roms/ga2_sprites.bin "$mode" build/blank-test/$v-$mode.ppm
  done
done
cp -a build/mame2003-plus build/blank-test/mame-patched
git -C build/blank-test/mame-patched apply --unidiff-zero \
  ../../../tools/reference-patches/mame2003-ga2-display-blank-intervention.patch
make -C build/blank-test/mame-patched -j4
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
import os
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/blank-test'
host = out / 'host'
compile_host(out / 'mame-patched', host)
inputs = root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt'
for mode in (0, 1):
    os.environ['GA2_BLANK_EXPERIMENT'] = str(mode)
    host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
             out, f'mame-{mode}', inputs, 4030, 4030, 1)
PY
make -j4 test
```

Compare PPMs in RGB555 with `compare_frames` from `tools/mame_hud_phase_probe.py`. The reference patch is disposable; do not apply it to the clean build. The earlier [scrolling/sprite-buffer discrepancy](mame-render-controls-and-scroll.md) remains unresolved.
