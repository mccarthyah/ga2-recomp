# Continued quartet and MAME state troubleshooting

## Summary

* A new no-lock quartet input stream reaches a forest encounter at **frame
  24680**. Four named HUDs are visible on the next frame and all four pads
  affect their associated state in a separate 220-frame control probe.
  This is a sampled checkpoint, **not** evidence of uninterrupted survival,
  a stable onward route or a full-game clear.
* The pinned, **unmodified** MAME 2003-Plus core's state reload remains known
  to produce a substantial RGB mismatch. A **separate experimental local
  patch** that serializes System 32 video-related fields eliminated that
  mismatch in the finite tests below. It is not an upstream fix, proof of
  complete save-state coverage, or proof of hardware accuracy.
* A matched MAME/native Stern Stage 4 comparison has still not been reached.

## No-lock quartet after the rock

From the independently verified [frame-21280 rock regroup](../playtest-checkpoints/quartet/rock-regroup/quartet-far-21280.state),
a guarded aimed-combat policy sent actors on the near side toward the rock,
limited leftward pursuit near its edge and scheduled staggered magic. The
exact [3400-frame continuation](../playtest-checkpoints/quartet/forest-next/rock-to-forest-24680-inputs.txt)
ends at [forest-24680.state](../playtest-checkpoints/quartet/forest-next/forest-24680.state).
There were no additional Start inputs and both practice locks were off.

A second boot replay reproduced its state SHA-256
`911c3789a5c87eb7ba146d4b804c02c77040419ce5b001bdc5103b20c291b3ae`;
its complete 24680-frame input SHA-256 is
`35a21783258494511392b6e9383cd8de5ebe4f5f9b262b785053090a290676b5`.
The [audit](quartet-forest-next-audit.json) saw all four associated slots at
every audited frame from 3201. Slot presence is not proof of life. Tests check
that **both** lock bits are off and that Start is absent after the joins.

At checkpoints 24280, 24480 and 24680 the corresponding next-frame captures
show four named HUDs: [24281](evidence/quartet-forest-next/24281.png),
[24481](evidence/quartet-forest-next/24481.png),
[24681](evidence/quartet-forest-next/24681.png). The pad differential counts
at those checkpoints were respectively **189/213/219/219**,
**173/219/219/214**, and **219/219/211/198** out of 220. A differential
response, even when paired with a HUD, is still only evidence at that sample.

On the original longer continuation, four HUDs are still shown at
[24881](evidence/quartet-forest-next/24881.png), but pad 3 had zero
comparable changes in its 220-frame probe. At
[25081](evidence/quartet-forest-next/25081.png), Goah and Trix show Continue.
Three alternate continuations from 24680 had returned to non-player/attract
activity by later samples; they do not establish a successful continuation.
Zero differential counts alone do not diagnose death or broken controls.

```sh
cat playtest-checkpoints/quartet/no-lock-progress/0[1-3]-*.txt \
    playtest-checkpoints/quartet/rock-regroup/0[1-4]-*.txt \
    playtest-checkpoints/quartet/forest-next/rock-to-forest-24680-inputs.txt \
    > build/quartet-forest-24680.txt
python3 tools/audit_quartet_replay.py --inputs build/quartet-forest-24680.txt \
  --expected playtest-checkpoints/quartet/forest-next/forest-24680.state \
  --eeprom ga2-settings.bin.txt --exe build/ga2_boot
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
  playtest-checkpoints/quartet/forest-next/forest-24680.state \
  --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
```

## MAME video-state experiment

The [previous investigation](jump-callback-troubleshooting.md#mame-stage-4-and-state-reload-experiment)
found a frame-4015 RGB mismatch after loading a frame-4000 MAME state into
an otherwise fresh run. On the pinned source commit
`a4df20aee7e101304ee094c75a6fdf0c19782f65`, inspection identified
System 32 `videoram` and other video-side structures without explicit
registration in the driver/video file. We tested them **together**, not as
individual causal ablations.

The small [experimental patch](../tools/reference-patches/mame2003-system32-video-state-experiment.patch)
registers video RAM, palette and sprite RAM, a 32-bit sprite copy, mixer,
display/tilebank, and sprite-control fields. It is applied only to a second,
local source checkout. The clean reference checkout and its ROM validation
remain unchanged. The patch's SHA-256 is
`df947e72a56860ffcc7d7aae44f7531acc8855ab588de60ebeb60f77f1f5302f`.
**Its scope is this experiment on GA2; it is not validated for other games.**

[Reproducible results and exact build/input hashes](mame-video-state-experiment.json):

| Comparison | Result |
| --- | --- |
| Patched frame-4000 state resumed with jump inputs, frames 4005–4060 every 5 | 12/12 RGB captures match uninterrupted patched run. |
| Patched frame-6000 combat state resumed through frame 10000, every 50 frames | 80/80 RGB captures match uninterrupted patched run. |
| Patched vs clean core, both from boot, frames 6000/8000/10000 | 3/3 RGB captures match. |
| Patched serialized state at frame 10000, uninterrupted vs resumed from 6000 | Byte-identical SHA-256 `b6a915338bdd65286421a2d6514c2f28e6d87e8c24af9cb378ffc594a851e941`. |

Example matching screenshots: [combat uninterrupted](evidence/mame-video-state-experiment/combat-original-6050.png)
and [resumed](evidence/mame-video-state-experiment/combat-resumed-6050.png).
The [experimental frame-4000 and frame-6000 states](../playtest-checkpoints/reference/mame2003-plus/video-state-experiment/)
are retained for debugging with the patched core. They are **not compatible
with the unmodified core or native checkpoints**. The core serialization can
omit state: equality of its serialized bytes and sampled RGB does not prove
all internal machine state was restored. Longer, different-scene and input
trials are needed before relying on it even for exploration. The existing
`tools/mame_reference.py` warns when reloading an unmodified-core state.

To rerun the test, prepare/build the clean pinned checkout and `ga2j.zip` as
in [the original reference instructions](reference-and-quartet.md#reproduce-the-reference-runs).
Then make a *separate* disposable experimental copy and apply the patch:

```sh
cp -a build/mame2003-plus build/mame2003-video-experiment
git -C build/mame2003-video-experiment apply --unidiff-zero "$PWD/tools/reference-patches/mame2003-system32-video-state-experiment.patch"
make -C build/mame2003-video-experiment -j4
python3 tools/mame_video_state_probe.py --source build/mame2003-plus \
  --experimental-source build/mame2003-video-experiment \
  --rom build/mame-rom/ga2j.zip --output build/mame-video-state-validation
```

The probe refuses a clean checkout that is not pinned or an experimental
checkout with a different tracked diff; it validates all 19 chip hashes,
records both actual core binary hashes, and uses fresh NVRAM/output for each
run. Build the patched core **after** applying the patch. Output paths must be
new. Captures and full state remain local in ignored `build/`, except for the
explicitly indexed experimental checkpoints and examples above.
