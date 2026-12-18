# Continued quartet and MAME state troubleshooting

A [subsequent Scene 1 experiment](mame-opening-alignment.md) aligns native and
MAME P1-object data and isolates an observed one-frame input-phase difference;
it does not establish a matched Stage 4 state. A [deeper waterfall reload](mame-waterfall-state-investigation.md)
crashed the video-only experimental core; a separate sound-bank restoration
patch passed finite checks on that path, with the limitations stated there.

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

## Further no-lock forest probes

Four 5000-frame continuations from the same frame-21280 regroup used the
previous guarded aim policy, with staggered magic periods of 120, 180, 300,
and 420 frames. They are exploratory policies, not an exhaustive search. In
the period-300 run, all four named HUDs are visible at
[24281](evidence/quartet-forest-staggered/024281.png) and
[25281](evidence/quartet-forest-staggered/025281.png), the latter during a
large spell animation. At [26280](evidence/quartet-forest-staggered/026280.png),
Dora's HUD shows Continue. The other sampled strategies also lost HUDs or
showed Continue, so none demonstrates a quartet clear.

We retained the 4200-frame [exact continuation](../playtest-checkpoints/quartet/forest-next/staggered-300/inputs.txt)
and [frame-25480 state](../playtest-checkpoints/quartet/forest-next/staggered-300/checkpoint.state).
This is a later point on a **different branch of inputs** from the earlier
24680 checkpoint, not an extension of it. A neutral next-frame capture
[25481](evidence/quartet-forest-staggered/025481-neutral.png) shows four
HUDs. In the 220-frame independent pad probes from 25480, the four shadow
position differential counts were **165/180/180/157**. At 24880 they were
**219/213/189/219**, but at 25080 and 25280 all four were zero; zero counts
alone do not prove the heroes died or the controls failed, especially around
spell animations. A screenshot and differential response do not prove
uninterrupted survival, grounded position, or completion.

Three further 4000-frame probes from 25480 (guarded aim with magic periods
180 and 600, and forward attacks with period 300) did not find a stable route:
by frame 29480 the guarded period-600 run shows only the Goah HUD and
[Continue indicators](evidence/quartet-forest-staggered/029480-guard600.png);
the forward run has reached a [non-gameplay ranking screen](evidence/quartet-forest-staggered/028481-forward.png)
by frame 28481. These are sampled outcomes, not precise loss times.

A second replay from boot reproduced frame 25480 exactly. The
[replay audit](quartet-forest-staggered-audit.json) reports all four
player-associated slots from frame 3201 and no late Start. Its full input
SHA-256 is `030518fdb6ca06302ad251b2d4facf806016e0eaa58129c788a92d7058b1e3f1`
and state SHA-256 is `f479a9d45c7dd7bf43f088350269353987c9a91a802edd9de81047f5147cabb9`.
The audit now reports each lock's enabled-frame count independently; the
older `lock_off_frames` count merely means *at least one* lock was off.
Both new counts are zero for this replay.

```sh
cat playtest-checkpoints/quartet/no-lock-progress/0[1-3]-*.txt \
    playtest-checkpoints/quartet/rock-regroup/0[1-4]-*.txt \
    playtest-checkpoints/quartet/forest-next/staggered-300/inputs.txt \
    > build/quartet-25480.txt
python3 tools/audit_quartet_replay.py --inputs build/quartet-25480.txt \
  --expected playtest-checkpoints/quartet/forest-next/staggered-300/checkpoint.state \
  --eeprom ga2-settings.bin.txt --exe build/ga2_boot
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
  playtest-checkpoints/quartet/forest-next/staggered-300/checkpoint.state \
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

## Further no-lock quartet forest trials

From the prior frame-25480 state, four 4000-frame policies (upper lane 180, lower lane 240, item pickup, and targeted ground attacks with no automatic magic) were tried with both locks off. Upper lane finished with only Goah's named HUD, and lower lane and pickup reached non-gameplay screens. The `aim-live --native-lane --no-magic --aim-attack 1` run reached [frame 29480](evidence/quartet-forest-continued/029480.png) with four named HUDs. A further 2500-frame `up` combat policy reached [frame 31980](evidence/quartet-forest-continued/031980.png) with four named HUDs and the forest encounter visible. The second leg pulses Attack+Jump and periodic magic; "no magic" applies only to the first leg. Both endpoint screenshots are samples, not continuous survival proof.

Boot replays independently reproduced both saved native states byte for byte. The [29480 audit](quartet-29480-audit.json) has full input SHA-256 `de7c7527290120b1b1db0af3081752abf8d351ecc012759d84f0676530938d29`; the [31980 audit](quartet-31980-audit.json) has `d9bd57be0cbaa58d5a237273dd7242332e698484d01ad3444478afd83ed5157f`. Both report zero magic-lock frames, zero health-lock frames, zero late Start and no missing player-associated slots since frame 3201. Independent pad perturbations at 31980 yielded shadow-position changes on 169/176/191/219 of 220 comparable frames. Slot presence, HUDs and differential responses still do **not** prove each hero survived every frame, identify grounded actors or verify a clear.

Three 5000-frame continuations from 31980 failed: targeted ground attacks reached the [title](evidence/quartet-forest-continued/boss-aim-36980.png); forward attacks reached [attract footage](evidence/quartet-forest-continued/boss-forward-36980.png); targeted attacks with jumping reached [Game Over](evidence/quartet-forest-continued/boss-jump-36980.png). In the last trial Trix already showed [Push Button at frame 32981](evidence/quartet-forest-continued/boss-jump-32981.png). No late Start was sent, and attract actors at 36980 are not players surviving the run. These findings do not resolve the no-lock quartet clear or matched reference Stage 4.

[Saved segments and checkpoints](../playtest-checkpoints/quartet/forest-next/README.md). Reproduce and audit from boot:

```sh
python3 tools/probe_coop_progress.py ga2-settings.bin.txt 4 --exe build/ga2_boot \
  --load playtest-checkpoints/quartet/forest-next/staggered-300/checkpoint.state \
  --locks 0 --policy aim-live --native-lane --no-magic --aim-attack 1 \
  --frames 4000 --stride 500 --trace-actors --output build/forest-aim-nomagic
python3 tools/probe_coop_progress.py ga2-settings.bin.txt 4 --exe build/ga2_boot \
  --load build/forest-aim-nomagic/end.state --locks 0 --policy up \
  --frames 2500 --stride 500 --trace-actors --output build/forest-late-up-combat
cat playtest-checkpoints/quartet/no-lock-progress/0[1-3]-*.txt \
  playtest-checkpoints/quartet/rock-regroup/0[1-4]-*.txt \
  playtest-checkpoints/quartet/forest-next/staggered-300/inputs.txt \
  playtest-checkpoints/quartet/forest-next/aim-no-magic-29480/inputs.txt \
  playtest-checkpoints/quartet/forest-next/up-combat-31980/inputs.txt > build/quartet-31980.txt
python3 tools/audit_quartet_replay.py --inputs build/quartet-31980.txt \
  --expected playtest-checkpoints/quartet/forest-next/up-combat-31980/checkpoint.state \
  --eeprom ga2-settings.bin.txt --exe build/ga2_boot
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
  playtest-checkpoints/quartet/forest-next/up-combat-31980/checkpoint.state \
  --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
```

An additional branch from 29480 used `--policy up --action 3` for 6000 frames (no magic, pulsed simultaneous Attack+Jump). It reached [35480](evidence/quartet-forest-continued/035480-up-jump.png) with four named HUDs at the same forest encounter; this is a different input branch and more elapsed frames, not necessarily further game progress than 31980. Boot replay reproduced the saved [checkpoint](../playtest-checkpoints/quartet/forest-next/up-jump-35480/) and [audit](quartet-35480-audit.json): full input SHA-256 `c47aa65c506669cf26765070b668918be272bc98cd4e9ebdbe4f9e1659f25b6d`, state `57c9fd243a6633745f676982a6d19f212dcecca22b0848fc68726bc3a4e06dea`, no lock frames or late Start, no missing player-associated slots after joining. Pad perturbations changed 171/210/161/191 of 220 comparable shadow samples; the same survival and landing qualifications apply.

Three 5000-frame follow-ups from 35480 also failed to retain the quartet: forward jump-attack has only three named HUDs at [40480](evidence/quartet-forest-continued/alternate-forward-jump-40480.png), targeted jump-attack is at the [title](evidence/quartet-forest-continued/alternate-aim-jump-40480.png), and forward combat shows [attract footage](evidence/quartet-forest-continued/alternate-forward-40480.png). Inputs are in `alternate-probes/`. Ground-attack-only and jump-only `up` alternatives from 29480 also ended on non-gameplay screens at 35480. None demonstrates a no-lock clear.

To reconstruct the alternate point, concatenate the boot input through 29480 as above (omit `up-combat-31980/inputs.txt`), then append `up-jump-35480/inputs.txt`; audit against its checkpoint using `tools/audit_quartet_replay.py`.

A later [26-case policy sweep and candidate damage-byte trace](quartet-forest-search-and-damage-trace.md) added another independently replayed frame-35180 point and controlled action comparisons. All subsequent tested continuations still failed; the damage bytes and sampled HUDs do not establish uninterrupted survival.
