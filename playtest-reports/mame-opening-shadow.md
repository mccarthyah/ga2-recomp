# Opening jump: sprite shadow mixer

## Finding and fix

A native/MAME opening jump comparison identified a concrete video compositor defect. At native frame 1535 the live sprite renderer produces pixels such as `0x97fe`, with mixer mode `0x0e` and an 11-bit sprite pen. The old native mixer treated pen `0x7fe` as an ordinary palette index, rendering a black silhouette. In pinned MAME 2003-Plus, a sprite pen matching `(pen & 0x7ffe) == (0x7ffe & sprpixmask)` is instead a shadow marker: the mixer continues scanning layers and halves the selected color's RGB components, after any blending. For example, at native (68, 152) the underlying RGB555 is `0x1948`, so the corrected result is `0x0ca4` rather than the black sprite color.

The native preview handles those marker pens and the mixer mode's bit-15 shadow flag, including shadows encountered while looking for a blend layer. The C++ tests cover markers, layer priority, ordinary pens, bit-15 shadows, transparent sprite values, and blend scanning. A [subsequent investigation](mame-opening-shadow-command.md) also added sprite shadow drawing commands. This is a targeted approximation of the pinned reference, not a claim of hardware accuracy or complete System 32 rendering. Sprite buffering, tile clipping, bitmap layers, color offsets and display blanking remain unimplemented.

## Evidence

The screenshots below use the [opening differential](mame-opening-differential.md)'s shifted Coin/Start alignment and jump input. P1 object RAM matches over the 401 sampled frames, but the starting machines still differ in other RAM and device state. Neither timeline nor state is fully identical, and the old reference core is not hardware. The images are a useful local comparison, not proof of full-frame correctness or the globally earliest divergence.

- [Native before, frame 1535](evidence/mame-opening-shadow/native-before-1535.png)
- [Native after, frame 1535](evidence/mame-opening-shadow/native-after-1535.png)
- [Clean pinned MAME, frame 4036](evidence/mame-opening-shadow-command/mame-clean-4036.png)
- [Earlier clean MAME frame 4035](evidence/mame-opening-shadow/mame-clean-4035.png) (not the best visual phase match)

The modified native replay started from the same frame-1519 checkpoint and used the same 16 input frames as the old native replay. Their frame-1535 checkpoints were byte-identical (SHA-256 `2a48fa184413c30f562fc5b2045b9348acf9e95c710c1eeb6f8023de8f26288b`), indicating the rendering change did not alter that recorded machine state. The clean and telemetry-patched MAME frame-4035 PPMs were byte-identical in that capture.

**Correction to the initial comparison:** frame 4035 was used because the RAM samples were paired with a 2500-frame offset. A subsequent neighboring-frame search found that the player region of native frame 1535 instead matches MAME frame 4036 exactly after RGB555 normalization. This is a local video phase observation, not a global timing correction. On the 445 pixels changed by the native patch (x=34–98, y=146–169), comparison with clean MAME frame 4036 gives:

| Native rendering | Exact RGB555 matches | Sum of absolute channel errors |
| --- | ---: | ---: |
| Before | 0 / 445 | 8098 |
| After | 445 / 445 | 0 |

The original comparison against frame 4035 yielded 323 / 445 matches after the fix; its remaining errors included a frame-phase mismatch, not necessarily rendering defects. RGB555 normalization shifts each 8-bit channel right by three: the native preview expands by bit replication while MAME shifts five-bit values left by three. The selected pixels are defined by the patch itself, so this is not an unbiased full-frame accuracy measure; the [follow-up](mame-opening-shadow-command.md) analyzes the remaining HUD mismatch and an independent command-rendering defect.

## Reproduction

Build the native project and pinned clean MAME core, and prepare `build/mame-rom/ga2j.zip`, following the [opening alignment setup](mame-opening-alignment.md#reproduce-the-opening-alignment). The checked-in shifted jump inputs and native checkpoint provide the replay inputs. The old native image was generated before this fix; the snippet below reproduces the corrected native frame and state:

```sh
make -j4 prep build/ga2_boot
PYTHONPATH=tools python3 - <<'PY'
import os
from pathlib import Path
from play_ga2 import Guest
root = Path.cwd()
base = root / 'playtest-checkpoints/reference/mame2003-plus'
rows = (base / 'opening-differential/aligned-controls/jump/native-input.txt').read_text().splitlines()[1519:1535]
out = root / 'build/shadow-replay'
out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
env.update(GA2_LOAD_STATE=str(base / 'opening-alignment/native-baseline-1519.state'),
           GA2_SAVE_STATE=str(out / 'native-1535.state'), GA2_SAVE_AFTER='1535')
guest = Guest(root / 'ga2-settings.bin.txt', root / 'build/ga2_boot', environment=env)
try:
    for i, row in enumerate(rows):
        pads = list(map(int, row.split(',')))
        pads[0] = pads[0] | 1024 if i < 15 else pads[0] & ~1024
        frame = guest.step(pads)
finally:
    guest.close()
width, pixels = frame
(out / 'native-1535.ppm').write_bytes(f'P6\n{width} 224\n255\n'.encode() + pixels)
PY
```

Capture the clean reference frame using the repository's host helper (the output directory must not already contain a previous MAME state):

```sh
PYTHONPATH=tools python3 - <<'PY'
from pathlib import Path
from mame_video_state_probe import compile_host, host_run
root = Path.cwd()
out = root / 'build/shadow-reference-replay'
out.mkdir(parents=True, exist_ok=True)
host = out / 'host'
compile_host(root / 'build/mame2003-plus', host)
host_run(host, root / 'build/mame-rom/ga2j.zip', root / 'ga2-settings.bin.txt',
         out, 'clean', root / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/aligned-controls/jump/mame-input.txt',
         4035, 4035, 4035)
PY
make -j4 test
```

The archived PNG SHA-256 values are `e3bd23b042ea5b95aaf96d6d9e39e158dadfb3a4876497acc1b37171cb565018` (native before), `df365e5b1ad9e1dbaeeff7f71505024aa088e66003b8564321a3d032374e34cb` (native after), and `cd24dac014320e200e08912a12039daf842a64433600fd682c4abc814ab90149` (clean MAME). MAME's raw PPM SHA-256 is `6ea6b4850b872fa531c1efaea0bfe8c0e946cb50f38123c2c03f840c7a13776f`.
