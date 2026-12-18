# Sprite buffer timing experiment (not a production fix)

A disposable native prototype schedules a sprite update 805 estimated CPU clocks after the end of vblank (the older MAME core uses a 50 µs timer), with a visible and back buffer, erase/swap controls and auto-render counter. The prototype **regresses the original frame pairing**, even though its one-frame-later output matches in this sample. It is not integrated into the production runner.

| Aligned input | Frame pairs | Live-list mismatched pixels | Prototype, same phase | Prototype, one frame later |
| --- | ---: | ---: | ---: | ---: |
| Advance and fight | 60 | 32,930 | 123,907 | 0 |
| Advance and jump | 60 | 61,057 | 180,009 | 0 |

The same-phase prototype differs in 43 fight samples and 48 jump samples that the live-list renderer matched exactly. Those regressions matter: changing the observation phase can conceal them. The figures count RGB555 pixel differences, not visual quality or an independent hardware accuracy score.

Samples cover offsets 30–2980 every 50 frames. Live-list and same-phase prototype native frame `1548 + offset`, and one-frame-later prototype frame **`1549 + offset`**, are each compared to clean MAME frame `4020 + offset`. The one-frame observation change is essential to the zero result: the old live-list matches an earlier MAME video phase while the buffered prototype produces old sprites over the next tile-scroll state. This is a locally calibrated comparison, not a reason to delay inputs or shift the global scheduler. The same guest-frame native work RAM was compared across 3,000 samples per input, with no differences across the 65,536 bytes per sample. That does not establish equivalence of other machine state.

Both runs start from the same naturally booted v2 checkpoint and use identical input timelines. The prototype **reconstructs** both initial sprite buffers from the current live list; those images were not present in that checkpoint. The older MAME reference is booted separately; no shared state is injected. Some late samples are no longer active combat, and 86 baseline work-RAM bytes differ between native and MAME. Matching these 120 RGB555 images does not establish full-state, audio, hardware, or gameplay equivalence.

The prototype is intentionally not a candidate implementation yet: it redraws onto a fresh back buffer rather than preserving pixels for no-erase or shadow commands, uses the live rather than latched scanout flip, reconstructs missing checkpoint buffer history, and does not serialize buffers or its update counter. Its timing is derived from the native instruction-count clock estimate, not real V60 cycles. The sprite renderer now also exposes a tested drawing primitive that accepts an existing surface and an explicit control snapshot; this is groundwork only, and the production compositor still draws the live list. A proper buffered implementation needs controlled tests against reference for erase, swap, automatic/manual rendering, latching and checkpoint resume, and a compatibility plan for v1/v2 checkpoint and archived hash-based replay tools.

A separate bus fix implements the two constant sprite-controller word readbacks in the pinned reference: `0x500002` returns `0xfffd` (normal-status approximation), and `0x50000e` returns `0xfffc`. Previously these reads threw an unmodeled-bus exception. Byte lanes and independence from writes are covered by native unit tests. This follows reference source, not a hardware measurement; other readbacks depend on buffer selection or latched registers and remain unmodeled. The sampled replay does not establish that the game naturally uses either constant read.

The [archive](../playtest-checkpoints/reference/mame2003-plus/sprite-buffer-experiment/) contains per-sample results, hashes and the original PPMs for both differing offsets and a control. These are experimental evidence, not new production behavior.

## Reproduce

Prepare the validated ROM and clean pinned reference core as in the [opening setup](mame-opening-alignment.md#reproduce-the-opening-alignment). The experimental patch targets the source at revision `96040a5`; extract that source into a disposable directory while retaining the current reproduction tools. Use new output directories:

```sh
make -j4 prep build/ga2_boot
mkdir -p build/sprite-experiment/src
for name in machine.h checkpoint.h text_layer.h tile_preview.h sprite_preview.h main.cpp; do
  git show "96040a5:src/$name" > "build/sprite-experiment/src/$name"
done
c++ -O0 -std=c++20 -Ibuild/sprite-experiment/src -Ibuild -c build/reset.cpp -o build/sprite-experiment/clean-reset.o
c++ -O2 -std=c++20 -Ibuild/sprite-experiment/src -Ibuild \
  build/sprite-experiment/src/main.cpp build/sprite-experiment/clean-reset.o -o build/sprite-experiment/clean-native
python3 tools/mame_combat_video_probe.py --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip --exe build/sprite-experiment/clean-native --output build/combat-clean
patch -p1 -d build/sprite-experiment < tools/reference-patches/native-sprite-buffer-experiment.patch
c++ -O0 -std=c++20 -Ibuild/sprite-experiment/src -Ibuild -c build/reset.cpp -o build/sprite-experiment/reset.o
c++ -O2 -std=c++20 -Ibuild/sprite-experiment/src -Ibuild \
  build/sprite-experiment/src/main.cpp build/sprite-experiment/reset.o -o build/sprite-experiment/native
python3 tools/sprite_buffer_experiment.py --clean-video build/combat-clean \
  --exe build/sprite-experiment/native --output build/sprite-experiment/results
make -j4 test
```

The generated `build/reset.cpp` is produced by the current recompiler, unchanged since `96040a5`. The output's hashes capture the binaries actually used.

The archived same-frame RAM comparison was made by capturing the normal `GA2_RAM_DUMP` stream in the prototype and comparing it to the earlier `mame_opening_differential.py` native dump; that dump starts one frame earlier. The commands above reproduce the video experiment, not that separate RAM capture.
