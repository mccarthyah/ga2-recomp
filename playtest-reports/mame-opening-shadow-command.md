# Opening video phase and sprite shadow commands

## Result

A neighboring-frame search corrected the [previous shadow comparison](mame-opening-shadow.md): native frame 1535's player region matches **clean MAME frame 4036**, not frame 4035, after conversion to RGB555. For native frames 1532–1538, each corresponding MAME frame 2501 later matches every pixel in the 80×105 player rectangle x=25–104, y=45–149. The original RAM-sample alignment used a 2500-frame offset; these observations do not establish a global video, input, or emulation timing offset. Boot, Coin/Start timelines and other machine state remain different.

At the better local video phase, 71,502 of 71,680 pixels match, with the 178 mismatches confined to the animated Insert Coins graphic at x=210–271, y=12–19. A temporary reference pixel trace at (211,14) finds the cause of this local pixel mismatch is not the previously fixed shadow mixer: native draws sprite value `0x8037` from command `0x804` with source word address `0x0340`; the reference displays `0x8039`, and its current draw command uses address `0x0840`. Their palette RGB555s are respectively `0x16f3` and `0x2ab1`. A [follow-up intervention](mame-hud-phase-investigation.md) traced this difference to already-different HUD animation state at the comparison baseline; it did not establish a native defect or why the earlier states differed. MAME also buffers sprites, so the current reference draw command is not necessarily the one displayed in the same video update. Do not treat this finite observation as hardware validation or full-state equality. The diagnostic trace patch is `tools/reference-patches/mame2003-ga2-hud-pixel-trace-experiment.patch`; its traced frame 4036 PPM matched the clean reference byte-for-byte.

Separately, source comparison found another concrete native preview omission: a sprite with command bit 11 set, when sprite control bit 0 enables shadow drawing, clears bit 15 of the existing sprite-buffer pixel instead of replacing it with its own color. The old preview ignored the command bit. The code now implements that operation and applies the reference's control-dependent indirect palette transparency mask, zero-pen word-edge handling and indirect shadow-bit propagation. This does **not** implement MAME's two sprite buffers or control latching; it applies the operation to the preview's live sprite list. C++ regression tests exercise direct and indirect shadow commands, transparency, 4bpp and 8bpp, disabled shadow mode, and ordinary indirect drawing.

## Controlled, matched video intervention

The normal opening checkpoint does not contain an active shadow command. To test this specific behavior, the experiment temporarily forces bit 11 on player sprite list entry `0x803` (`0x0044` → `0x0844`) in both renderers. Native loads the archived frame-1535 checkpoint, modifies only the in-memory copy and renders without running the guest. A separate MAME core applies the same bit only while calling `draw_one_sprite` for entry `0x803`, then restores the word; its fresh-boot frame 4036 is captured. This is an artificial test, **not** an observed natural game event or a production change to MAME. Its effect on other device state has not been exhaustively checked.

- [Clean reference frame 4036](evidence/mame-opening-shadow-command/mame-clean-4036.png)
- [Reference with forced shadow command](evidence/mame-opening-shadow-command/mame-forced-4036.png)
- [Old native with forced command](evidence/mame-opening-shadow-command/native-forced-before-1535.png)
- [Fixed native with forced command](evidence/mame-opening-shadow-command/native-forced-after-1535.png)

All comparisons use 8-bit RGB channels shifted right by three, to account for native bit replication versus MAME's five-bit left shift. The forced command changed **1,836** pixels in both native and MAME, at exactly the same coordinates (bounds x=34–98, y=52–148). Among those selected pixels:

| Native renderer vs forced MAME | Exact RGB555 matches | Sum of absolute channel errors |
| --- | ---: | ---: |
| Old | 0 / 1,836 | 43,878 |
| Fixed | 1,836 / 1,836 | 0 |

The unchanged HUD mismatch remains: over the entire frame, old native matches 69,666 pixels and fixed native matches 71,502 of 71,680. The fixed renderer without the forced bit produces the same frame-1535 PPM as before this change; this single opening sample therefore does not demonstrate a natural gameplay improvement. The 1,836 pixels were selected by the implementation's changed output, not as an unbiased accuracy benchmark.

## Reproduce

First prepare the native graphics and the clean pinned MAME core and ROM as in the [opening alignment setup](mame-opening-alignment.md#reproduce-the-opening-alignment). Generate `build/shadow-replay/native-1535.state` by following the [previous report's native replay instructions](mame-opening-shadow.md#reproduction); its SHA-256 must be `2a48fa184413c30f562fc5b2045b9348acf9e95c710c1eeb6f8023de8f26288b`. The probe refuses any other frame or unexpected player command.

```sh
mkdir -p build/shadow-command/old
cp src/{machine.h,checkpoint.h,text_layer.h,tile_preview.h} build/shadow-command/old/
git show 1042ff2:src/sprite_preview.h > build/shadow-command/old/sprite_preview.h
c++ -O2 -std=c++20 -Ibuild/shadow-command/old tools/shadow_command_probe.cpp -o build/shadow-command/old-probe
c++ -O2 -std=c++20 -Isrc tools/shadow_command_probe.cpp -o build/shadow-command/new-probe
for v in old new; do
  build/shadow-command/$v-probe build/shadow-replay/native-1535.state \
    build/program.bin build/roms/ga2_tiles.bin build/roms/ga2_sprites.bin \
    build/shadow-command/$v-forced.ppm 1
done
```

Build a separate temporary reference core, never patch the clean reference in place. The patch is diagnostic only. Use a fresh `build/shadow-command/mame-patched` and fresh capture directories on each reproduction:

```sh
cp -a build/mame2003-plus build/shadow-command/mame-patched
git -C build/shadow-command/mame-patched apply --unidiff-zero \
  ../../../tools/reference-patches/mame2003-ga2-shadow-command-intervention.patch
make -C build/shadow-command/mame-patched -j4
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/shadow-command'
inputs = root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt'
for name, source in [('clean', root / 'build/mame2003-plus'), ('forced', out / 'mame-patched')]:
    host = out / (name + '-host')
    compile_host(source, host)
    host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
             out, name, inputs, 4036, 4036, 1)
PY
```

The stored raw PPM SHA-256 values are `2a02b261307cefd7e794e92126bde3a0be7cb60dbeeb81dad0e52fdb3d02cae6` (old native forced), `83eacd6c1437fe487af5a38be036a4c9f085184d46ea22fe1bb9ec1ad651a2a3` (fixed native forced), `964736ff66dd82ae4715ea3a5ea5430c2a6ba35dd525bbb9950151ebec6579f4` (clean MAME), and `e6c851436922ccbab24399f63fe1d7e6ada3752a7752276345e14362d83c4803` (forced MAME). The clean and patched MAME capture should be compared only after checking dimensions and converting to RGB555. Finally run `make -j4 test`.
