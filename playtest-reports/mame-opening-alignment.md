# MAME/native opening jump alignment experiment

**Update:** A [longer differential experiment](mame-opening-differential.md) identifies a timer-dependent enemy branch and an improved opening alignment; it still does not establish full-state equivalence or a Stage 4 match.

## What this resolves—and what it does not

The previously observed mismatch between equal **boot frame numbers** does not
by itself show a jump bug. A new Scene 1 experiment finds an opening alignment
and exposes a **one-frame input-phase difference** between these particular
frontends. When the MAME jump is supplied one frame earlier, the full 160-byte
P1 object agrees with native on every one of 82 sampled consecutive frames,
including takeoff, the airborne arc, and the eventual return to idle. The
neutral-control P1 object also matches on all 82 frames. The unshifted jump
does not match on 79 of those frames.

This is useful evidence for this *opening* jump only, not proof of complete
machine-state equality or hardware correctness, and **not** the requested
matched Stern Stage 4 comparison. It does not establish the root cause of the
input-phase difference or justify globally changing native timing. Native
uses estimated timing; the reference is an old MAME 2003-Plus core with
imperfect video, and its `ga2j` label differs from the supported current-MAME
set name. The telemetry patch itself is experimental.

## Method and results

Each run starts from its own fresh boot and the same EEPROM seed. Native uses
its built-in bulk boot and automatic coin behavior; MAME runs from power-on
and uses explicit Coin and Start inputs. Their input timelines are therefore
not identical before the comparison. At **native frame 1519 / MAME frame 4019**
the selected P1 object bytes at work RAM offsets `0x00a0..0x013f` are
identical. The full 64 KiB work RAMs still differ in **128 bytes** at that
point; this is not a matched complete game or emulator state.

| Case | Native jump | MAME jump | P1-object result, offsets 19–100 |
| --- | --- | --- | --- |
| Neutral control | none | none | 82/82 frames match |
| Same relative frontend frame | 1521–1527 | 4021–4027 | 79 frames differ, first at offset 22 |
| One-frame-earlier MAME input | 1521–1527 | 4020–4026 | 82/82 frames match |

Offsets are relative to native frame 1500 and MAME frame 4000. In the same
experiment, work-RAM byte `0x20ac14`, bit `0x20`, follows the jump pulse at
offsets 21–27 in native but 22–28 in the unshifted MAME run. In the shifted
MAME run it is set at offsets 21–27. This locates the observed difference
before the P1-object behavior, but does not by itself identify whether the
cause is frontend sampling, emulated timing, or another state difference.

The [native jump](evidence/mame-opening-alignment/native-jump-1535.png) and
[shifted MAME jump](evidence/mame-opening-alignment/mame-shifted-4035.png)
show Stern airborne at corresponding offsets; the [native neutral control](evidence/mame-opening-alignment/native-control-1535.png)
stays grounded. Renderer output is not identical: for example, their shadows
differ. We do not treat RGB differences between these implementations as a
jump-physics failure.

To access MAME work RAM, we built a **separate** pinned checkout with the
[GA2 telemetry patch](../tools/reference-patches/mame2003-ga2-ram-telemetry-experiment.patch).
It exposes the System 32 work RAM through a libretro pointer. That API pointer
is technically writable; the comparison host **only reads** it, never writes
it. No MAME save is loaded. For the shifted jump, all **21/21** RGB captures
from an unmodified-core boot match the telemetry-patched-core boot; this finite
check does not prove the patch is behavior-neutral in every situation.

The [summary](mame-opening-jump-comparison.json) records core, ROM, EEPROM,
input and sample hashes. The [checkpoint directory](../playtest-checkpoints/reference/mame2003-plus/opening-alignment/)
retains the exact five input files, native frame-1519 checkpoint, both baseline
64 KiB RAM samples, 82 consecutive 160-byte P1 samples for each run, and three
82-byte `0x20ac14` traces. Those samples are **not** complete MAME save states.
The MAME and native inputs differ by design and cannot be interchanged without
accounting for boot and observed input timing.

## MAME route exploration beyond the rock

A separate assisted input policy reached the waterfall-side area in the
reference: the clean-core replay shows the
[rock at frame 16000](evidence/mame-waterfall-attempt/016000.png), and
[the waterfall at 18000](evidence/mame-waterfall-attempt/018000.png) and
[20000](evidence/mame-waterfall-attempt/020000.png). This is still Scene 1,
not Stage 4. It is **not** a continuous no-Continue run: its input includes
repeated Coin and Start pulses, and the [title screen at 12000](evidence/mame-waterfall-attempt/012000.png)
shows that the earlier attempt had ended before the later approach. Later
exploratory continuations also returned to title or restarted; no Stage 4
was demonstrated.

The [20,000 exact inputs and clean-core metadata](../playtest-checkpoints/reference/mame2003-plus/waterfall-attempt/)
have SHA-256 `abd9102d9860bf3b361831346e0734982deee6e5f4d0a45d33e481efde841777`.
An independent fresh boot of the **unmodified** pinned core reproduced all
five captures at 12000, 14000, 16000, 18000 and 20000 byte-for-byte against
the exploratory telemetry build. This verifies those sampled reference
screens, not the complete reference state or a clear.

A further [38,000-frame exploration](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/inputs.txt)
uses repeated Coin and Start and may change character. A fresh **clean-core**
boot reproduced five captures from frames 30000–38000, compared with the
experimental resumed exploration. It shows [Trix among the captives at 34000](evidence/mame-deeper-attempt/034000.png)
and [Goah at 38000](evidence/mame-deeper-attempt/038000.png). This is not a
continuous Stern run or a Stage 4 match; the screenshot matches do not prove
all internal state is equal. The exact full input SHA-256 is
`c6dcad1c648a32b16acf6f9962faa5d38e38b1e85ea58cbc56df6107470f28fb`.
The [experimental frame-30000 state](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/video-and-sound-30000.state)
requires the video-and-sound-patched core. It was independently generated
from boot and matched the serialized state obtained by resuming frame 18000
(SHA-256 `bf5c0a7850218280a9d970c568ef275d8bcdb6944f1ef7ddaf9d4fe3f3178b51`).
The first 30000 lines of the linked input reach it. The [frame-38000 state](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/video-and-sound-38000.state)
was likewise generated independently from boot and matched the state obtained
by resuming frame 30000; its SHA-256 is
`ccdff1b66dab632f5966ce58a814e00f4dca7fc52d3b7a441754b5763a5998db`.
As above, serialized matching does not establish complete emulator-state
coverage, and neither state is compatible with the video-only core.

An additional [10,000-frame continuation](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-48000/inputs.txt)
reaches [Goah at frame 48000](evidence/mame-deeper-attempt/048000.png). Four
clean-core boot captures from 42000 through 48000 matched the resumed
exploration. The [frame-48000 combined-patch state](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-48000/video-and-sound-48000.state)
matched byte-for-byte between a boot replay and a frame-38000 resume. This
remains exploratory progress with rejoins, not a Stage 4 match.

A further [12,000-frame continuation](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-60000/inputs.txt)
shows [Goah in a mushroom-filled area at frame 60000](evidence/mame-deeper-attempt/060000.png).
Three clean-core boot captures at 52000, 56000 and 60000 matched the resumed
exploration. The [combined-patch frame-60000 state](../playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-60000/video-and-sound-60000.state)
matched between boot and frame-48000 resume. The two continuation segments
must be concatenated after the 38,000-frame inputs; their full 60,000-frame
SHA-256 is `15405bd158c57185ec091ad810628f3c73e915b46952f01dfeacc9d33e011ef4`.
These samples do not establish a matched Stern Stage 4 state or continuous
survival.

To replay the shorter waterfall approach:

```sh
python3 tools/mame_reference.py run --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip \
  --inputs playtest-checkpoints/reference/mame2003-plus/waterfall-attempt/inputs.txt \
  --output build/mame-waterfall-replay --capture-from 12000 --capture-every 2000
```

## Reproduce the opening alignment

Prepare and build a clean reference and its validated local `ga2j.zip` as in
[reference bring-up](reference-and-quartet.md#reproduce-the-reference-runs).
Make a separate experimental source copy, apply only this experiment's patch,
and rebuild it. This patch is independent of the previous video-state patch;
do not combine them for this test.

```sh
cp -a build/mame2003-plus build/mame2003-telemetry
git -C build/mame2003-telemetry apply --unidiff-zero "$PWD/tools/reference-patches/mame2003-ga2-ram-telemetry-experiment.patch"
make -C build/mame2003-telemetry -j4
python3 tools/mame_opening_jump_compare.py \
  --source build/mame2003-plus --experimental-source build/mame2003-telemetry \
  --rom build/mame-rom/ga2j.zip --exe build/ga2_boot \
  --output build/mame-opening-jump-comparison
```

The tool requires a clean pinned checkout and a separate checkout with exactly
the telemetry patch; it checks the 19 ROM chip hashes and uses fresh NVRAM in
a new output directory. It writes complete transient RAM traces into the
ignored output directory, plus compact samples and provenance. The trace path
requires a little-endian host. Binary hashes can vary by build environment.
