# Jump and callback troubleshooting

A [later investigation](continued-jump-and-reference-troubleshooting.md)
advanced the no-lock quartet and tested a separate experimental MAME video-state
patch; the limitations of the unmodified core described below still apply.

## Results and limits

* The previous post-Fin native stop is resolved on the saved quartet path: a
  neutral continuation reaches the title and attract sequence. This does not
  prove all paths, arbitrary-length attract loops, or hardware equivalence.
* A no-lock quartet replay reaches the far side of the first forest rock at
  frame 21280, with four named HUDs, a clustered party and all four pads
  producing differential responses. Survival between sampled images is not
  proven, and this is not a clear.
* A MAME-derived Stern Stage 4 state has **not** been reached or matched. A
  basic MAME combat policy failed in the opening. An experimental MAME
  save/reload test also produced visibly different RGB output and must not be
  used as matched-reference evidence.

## Post-Fin dispatch

Starting from the prior native Fin checkpoint, `GA2_TRACE_STOP=1` captured
`R10 = 0x0622c3` at the frame-369747 stop `0x061f3e`. Disassembly of the
validated ROM and the pinned external arcade-decomp V60 decoder (commit
`444da67fca6bb6d4b9f76b4162031ed2a013126d`) identifies the instruction as
`JSR [R10]`, not a character jump. The routine reads a counted callback list
through R19. The schedule is installed at `0x061ea2`, starts at `0x0624b6`,
and the call uses the list at `0x06266e` in the first observed transition.

The recompiler validates the relevant instruction bytes, time-ordered
schedule, list bounds and callback ranges before emitting guarded edges for
40 distinct ROM-derived targets. After this was added, the same frame reached
`0x132945 → 0x062413`; `GA2_TRACE_HANDLER_WRITES=1` identified installer
`0x0622cd`. The bounded spawn-handler code range contributes seven static
object-handler stores. Unknown targets still stop rather than being skipped.
The [dispatch trace](postfin-script-dispatch.txt) shows all 40 schedule targets
observed in the neutral replay; this is coverage of these targets on that
path, not all possible execution paths.

From the existing practice-locked Fin checkpoint at 369500, the preserved
[12000 neutral inputs](../playtest-checkpoints/quartet/post-fin/fin-to-attract-inputs.txt)
reached the [title at 372501](evidence/quartet-post-fin/372501.png) and
[attract gameplay at 375501](evidence/quartet-post-fin/375501.png). The
[381500 checkpoint](../playtest-checkpoints/quartet/post-fin/attract-381500.state)
is independently byte-identical on replay, SHA-256
`e1612aa8544443354de88a671d2e213f4c61ea60fc96f4d06a114e8bf23d9351`.
The original locked run's survival remains unproven. Reproduce:

```sh
GA2_LOAD_STATE="$PWD/playtest-checkpoints/quartet/continuous-fin.state" \
GA2_SAVE_STATE="$PWD/build/post-fin-replay.state" GA2_SAVE_AFTER=381500 \
GA2_TRACE_DISPATCH=1 GA2_TRACE_STOP=1 \
  build/ga2_boot --play-stream --eeprom ga2-settings.bin.txt \
  < playtest-checkpoints/quartet/post-fin/fin-to-attract-inputs.txt \
  > /dev/null 2> build/post-fin-replay.log
cmp build/post-fin-replay.state playtest-checkpoints/quartet/post-fin/attract-381500.state
```

`GA2_TRACE_STOP` now reports attempted frame and all general registers on a
stop. Accepted dispatch pairs remain separately opt-in with
`GA2_TRACE_DISPATCH`; neither replaces reference comparison.

## No-lock rock: isolated inputs and regroup

Starting at [frame 20000](../playtest-checkpoints/quartet/no-lock-progress/forest-ledge-20000.state),
`tools/quartet_ledge_sweep.py` tests one physical pad at a time, leaving the
other pads neutral. Each 320-frame trial uses an Up lead, a run-up, seven
frames with or without Jump, movement and settling. One paired trial with
Dora (Up 32, Right 2, neutral 2, Right 20, Right+Jump 7, Right 110, then
neutral) shows [Dora on the far side](evidence/quartet-ledge/dora-jump-20320.png);
the corresponding [no-jump control](evidence/quartet-ledge/dora-no-jump-20320.png)
has the same timing and movement but remains at the near side. Enemies and
other heroes are present; this comparison does not establish a game bug.

A sequential chain then individually moved Dora, Stern, Trix and Goah. The
[four input segments and checkpoints](../playtest-checkpoints/quartet/rock-regroup/)
lead from frame 20000 to [frame 21280](evidence/quartet-rock-regroup/21280.png).
Four named HUDs and the clustered far-side party are visible; some sprites
overlap. Differential pad results from that checkpoint are **190/219/219/219
of 220**, comparing each pad separately to an idle replay. Neither these
counts nor object slots alone prove continuous life. In a later aimed-combat
continuation, actors were knocked back toward the rock, so the regroup is not
a stable onward clear.

The full boot input is the first three files in `no-lock-progress` followed
by the four `rock-regroup` segments. Independent replay matched input SHA-256
`87fa715ae89679e85a9293f4a2dba7eaddf0d69e6a6e8580519ae8adbe31c1d4`
and state SHA-256 `9c5208caaad2cb1113f77220a5fb5d86907a93aeff945d7a74391dd0f08a6a21`;
[slot audit](quartet-rock-regroup-audit.json) reported no late Start and all
associated slots present from frame 3201. Tests separately assert that both
lock bits are off for every input frame; the slot audit is not a survival test.

```sh
cat playtest-checkpoints/quartet/no-lock-progress/0[1-3]-*.txt \
    playtest-checkpoints/quartet/rock-regroup/0[1-4]-*.txt > build/rock-regroup.txt
python3 tools/audit_quartet_replay.py --inputs build/rock-regroup.txt \
  --expected playtest-checkpoints/quartet/rock-regroup/quartet-far-21280.state \
  --eeprom ga2-settings.bin.txt --exe build/ga2_boot
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
  playtest-checkpoints/quartet/rock-regroup/quartet-far-21280.state \
  --exe build/ga2_boot --pads 1,2,3,4 --locks 0
python3 tools/quartet_ledge_sweep.py --output build/my-dora-sweep --pad 2
```

Seven 96-case no-lock sweeps completed without native stops. Five compact
[matrices](quartet-rock-matrices/) preserve specs, final samples, hashes and
errors; the reproducible tool emits intermediate samples and screenshots as
well. Positions, state numbers and screenshots are telemetry, not an automatic
landing, fall, or survival classifier.

## MAME Stage 4 and state-reload experiment

A fresh boot from the pinned MAME 2003-Plus core used the existing Scene 1
control timeline followed by forward movement, pulsed attacks and occasional
magic. Exact [22060-frame inputs and metadata](../playtest-checkpoints/reference/mame2003-plus/stage4-attempt/)
are preserved. Stern is visible in [combat at 6000](evidence/mame-forward-006000.png),
but the [title is visible at 10000](evidence/mame-forward-010000.png); this
attempt did not reach Stage 4. It does not establish the precise death frame.

To make future MAME exploration faster we tested its own `retro_serialize`
from an uninterrupted Scene 1 jump run at frame 4000 and loaded it in a
fresh core after one warm-up frame (required by this core). The resume uses
the same subsequent input frames. However the frame 4015 RGB SHA-256 was
`81e0e629e20ce1da454ae31bd2f58b97443e9bcbcb83e8115af31e9e1bbccf94`
uninterrupted versus
`f73863f1e0d8865d57cc6ac2ef32a857c4467119d4019c9cf7fcabea2d6c0115`
resumed. [Uninterrupted](evidence/mame-state-experiment/uninterrupted-4015.png)
and [resumed](evidence/mame-state-experiment/resumed-4015.png) frames visibly
differ; the mismatch persists through all 5-frame samples to 4060. It is not
known whether the missing state is limited to video or affects simulation.
The [MAME state and run metadata](../playtest-checkpoints/reference/mame2003-plus/state-experiment/)
are retained only for debugging. The harness labels state options experimental
and warns on reload. **Do not use this state for equivalence claims.** The
following uses the same 4060-frame input timeline for both executions; output
directories must be new:

```sh
python3 tools/mame_reference.py run --source build/mame2003-plus \
  --rom build/mame-harness-rom/ga2j.zip \
  --inputs playtest-checkpoints/reference/mame2003-plus/scene1-jump-inputs.txt \
  --output build/mame-save-trial --capture-from 4000 --capture-every 5 --save-frame 4000
python3 tools/mame_reference.py run --source build/mame2003-plus \
  --rom build/mame-harness-rom/ga2j.zip \
  --inputs playtest-checkpoints/reference/mame2003-plus/scene1-jump-inputs.txt \
  --output build/mame-reload-trial --capture-from 4005 --capture-every 5 \
  --load-state build/mame-save-trial/mame.state --load-frame 4000
sha256sum build/mame-{save,reload}-trial/frame-004015.ppm
```

A useful lead, not yet a proven cause: in the pinned core,
`src/vidhrdw/segas32.c:common_start` allocates and initializes
`system32_videoram`; we found no explicit `state_save_register` or post-load
handler in that video file or `src/drivers/segas32.c`. Other core machinery
may still register some memory, so this inspection alone does not establish
which data is missing. The core also exposes no libretro system RAM
(`retro_get_memory_data` returns null), making automated state matching harder.
Future work should diagnose save/video restoration or use a separately
validated reference and reach an equivalent live Stage 4 state from boot;
matching input-frame numbers or importing a native state is not sufficient.
