# MAME waterfall save-state crash investigation

## Finding

The earlier experimental **video-state-only** patch is insufficient. On the
[20,000-frame MAME waterfall input](../playtest-checkpoints/reference/mame2003-plus/waterfall-attempt/inputs.txt),
its frame-18000 state loads successfully in a fresh process, then the core
segfaults on the first resumed frame, 18001. This is a confirmed failure of
that experimental save format; do not use the video-only waterfall state for
further play. Earlier tests at frames 4000 and 6000 did not cover this path.

An instrumented local Linux run located the crash in the old driver's
`sound_bank_r`: the backing `sound_bankptr` was null (`RAX=0`, read offset
`0x10e9`). The call stack went through Z80 execution. The driver updates this
pointer when the sound-bank register is written, but the previous patch
registered neither the bank number nor reconstruction of that pointer. This
explains this observed crash; it does not prove all other missing state is
sound-related.

## Separate experimental patch

A second, GA2-specific [sound-bank patch](../tools/reference-patches/mame2003-ga2-sound-bank-state-experiment.patch),
used **together with** the previous video patch in a separate checkout,
registers the bank number and reconstructs its pointer in a post-load hook.
It does not serialize host pointers. It is not an upstream MAME change, is not
validated for other games, and does not modify the native runtime.

With that combination and a newly generated compatible state:

* The same frame-18000 reload completes instead of crashing; **10/10** RGB
  captures at frames 18200–20000 match the uninterrupted combined-patch run.
* The combined-patch and clean-core boot runs also match at those **10/10**
  sampled RGB frames.
* The two combined-patch serialized states at frame 20000 are byte-identical
  (SHA-256 `d136084f2f5e8ff20aaff536d4fa9ebc9d5671f1040a0034a5c290abe1d51560`).

Example: [uninterrupted](evidence/mame-waterfall-state-experiment/combined-original-18200.png)
and [resumed](evidence/mame-waterfall-state-experiment/combined-resumed-18200.png).
See [full provenance](mame-waterfall-state-experiment.json). The saved state
bytes, 10 sampled RGB images and successful continuation cover only this
finite route. Audio was not checked in that experiment. A later [audio investigation](mame-audio-state-investigation.md)
found that this two-patch state diverges for 65 audio frames after reload;
a third patch fixes that mismatch in three finite tests. Serialized equality
does not establish that the core registers all relevant
state, nor does it establish hardware accuracy or Stage 4 equivalence.

The [two experimental frame-18000 states](../playtest-checkpoints/reference/mame2003-plus/waterfall-state-experiment/)
are deliberately separate: `video-only-18000.state` reproduces the crash;
`video-and-sound-18000.state` requires **both** patches. Neither is compatible
with the native runtime, the unmodified reference, or each other's core.
The route includes repeated Coin/Start and an earlier restart; it is not a
no-Continue run.

## Reproduce

Start from the clean pinned build and validated local reference ROM, as in
[reference bring-up](reference-and-quartet.md#reproduce-the-reference-runs).
Create **two separate** experimental checkouts. The probe intentionally
reproduces a SIGSEGV in a subprocess and disables core dumps; run it on Linux.

```sh
cp -a build/mame2003-plus build/mame2003-video-experiment
git -C build/mame2003-video-experiment apply --unidiff-zero "$PWD/tools/reference-patches/mame2003-system32-video-state-experiment.patch"
make -C build/mame2003-video-experiment -j4
cp -a build/mame2003-video-experiment build/mame2003-video-sound-experiment
git -C build/mame2003-video-sound-experiment apply --unidiff-zero "$PWD/tools/reference-patches/mame2003-ga2-sound-bank-state-experiment.patch"
make -C build/mame2003-video-sound-experiment -j4
python3 tools/mame_waterfall_state_probe.py --source build/mame2003-plus \
  --video-source build/mame2003-video-experiment \
  --combined-source build/mame2003-video-sound-experiment \
  --rom build/mame-rom/ga2j.zip --output build/mame-waterfall-state-probe
```

The probe validates the clean source, exact tracked diffs and all ROM chip
hashes, builds a separate host for each core, and uses fresh NVRAM. It returns
success only if the video-only process dies with SIGSEGV and the combined
patch passes the finite RGB and serialized-state checks. It does not treat the
intentional crash as a successful reference gameplay run.
