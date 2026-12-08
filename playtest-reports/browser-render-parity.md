# Browser renderer parity

The browser adapter previously called the low-level mixer directly, bypassing the native compositor's sprite scanout flip and display-enable check. Consequently, fixes to those controls did not reach the browser. Native PPM and browser RGBA output now share one row-composition function, including display blanking and live sprite scanout; RGB output and opaque alpha are encoded separately from the same RGB555 rows. This does not add sprite buffering or otherwise change guest timing or checkpoint data.

The actual browser adapter was compiled as native C++ and tested with synthetic backdrop/sprite scenes at widths 320 and 416: no flip, X, Y and X+Y flips, plus display disabled. For every pixel, RGB equals the native PPM and alpha is 255. The tests check specific flipped sprite coordinates and all-black blank output. The old adapter failed these comparisons; this test exercises browser adapter code but is **not** itself a WebAssembly or browser test.

A separate controlled check loaded the archived native frame 1558, forced the same controls as the prior MAME experiments in an in-memory copy, and compared the adapter's RGB against the archived native PPMs. Counts are full-frame pixel mismatches, before → after:

| Artificial setup | Old adapter vs native | Fixed adapter vs native |
| --- | ---: | ---: |
| No change | 0 | 0 |
| Sprite X flip | 8,000 | 0 |
| Sprite Y flip | 7,645 | 0 |
| Sprite X+Y flip | 7,878 | 0 |
| Display blank | 71,425 | 0 |

The referenced native frames match the separately intervened older MAME core in RGB555, as documented in [render controls](mame-render-controls-and-scroll.md) and [display blanking](mame-display-blank.md). These are synthetic interventions, not evidence that those controls are naturally used in this scene or that the browser, MAME and hardware are generally equivalent. `tools/check_web.cjs` checks the actual compiled WebAssembly output for the same five checkpoint interventions against hashes derived from the archived PPMs; the Python suite verifies those hash fixtures against their source archives. The local environment did not have Emscripten, but the [browser-build CI run](https://github.com/mccarthyah/ga2-recomp/actions/runs/47724306219) built the WebAssembly and passed that test.

After sharing the compositor, a fresh natural combat run produced byte-identical native PPMs for all 120 previously sampled fight/jump frames. The clean MAME comparison remains at 32,930 / 61,057 RGB555 differing pixels, respectively; this change does not resolve the [sprite-buffer timing issue](mame-sprite-buffer-experiment.md).

## Run

```sh
make -j4 test
# With Emscripten and Node 22 installed, after preparing ROM images:
python3 tools/build_web.py
node tools/check_web.cjs
```

CMake/CTest also includes `web_runtime`, which exercises the adapter compiled as native C++ without requiring Emscripten. For the 120-frame reference run, see [the combat reproduction](mame-combat-color-offset.md#reproduce).
