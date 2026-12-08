# Reference bring-up and continuous quartet progress

## Status

A MAME-derived reference now runs the supplied ROM chips and accepts a jump
input. **The Stern Stage 4 jump has not yet been compared at matched game
state.** No new discrepancy or gameplay bug is established. We also extended
and completed a continuous four-player native input stream from boot to Fin.
It uses health and magic practice locks throughout. Survival on every frame
was not established, so this is not a no-lock or verified deathless clear;
its limitations and checkpoints are detailed below.

## MAME 2003-Plus reference

The local reference is libretro MAME 2003-Plus, source commit
`a4df20aee7e101304ee094c75a6fdf0c19782f65` (derived from MAME 0.78 with
subsequent changes). Its old Sega System 32 driver calls the set **`ga2j`
(Japan)**. The repository's supported archive is identified by current MAME
as **`ga2` (World, Rev B)**. These labels are not assumed equivalent: the
harness validates that all 19 individual chip SHA-1s match the old `ga2j`
driver, then repackages the existing local chips under the old filenames.
The core reports **imperfect video**. This old reference is useful, but is not
proof of original hardware behavior or a substitute for a current MAME run.

We seeded the reference NVRAM with the repository's 128-byte EEPROM capture
(SHA-256 `c36c4ca45c5d339f533dff9cadb08176763fe93a42cd1a679ecc545f6a97aa05`).
Each run used a fresh save directory, the same default core options, and the
same ROM bytes. Core `.so` SHA-256 was
`0783fade8376051872e8e7615157afe70dd04e9a4d51f0d9584ea0d6c9df6bc6`
for this particular local build. Binary hashes can differ with the toolchain.

Two independent no-lock runs use [jump](../playtest-checkpoints/reference/mame2003-plus/scene1-jump-inputs.txt)
and [control](../playtest-checkpoints/reference/mame2003-plus/scene1-control-inputs.txt)
inputs. Both insert coin at frames 1801–1810 and Start at 1901–1910. At frame
4000 their captured RGB files match byte-for-byte. The jump run presses
button 2 at frames 4001–4007; the control remains neutral. At frame 4015,
Stern is [visibly airborne in the jump run](evidence/mame-scene1-jump.png)
and [standing in the control](evidence/mame-scene1-control.png). This verifies
that the harness can exercise a jump in this **Scene 1** setup. Matching a
single screenshot is not proof of complete emulator-state equality. The jump
run was repeated through the checked-in harness and reproduced the original
frame 4015 PPM byte-for-byte.

Using the same raw input timeline in the native runtime did **not** align the
starting scene: at native input frame 4000, [Stern is already in combat](evidence/mame-native-boot-not-aligned.png),
whereas the MAME run is at the quiet opening. The native runtime performs a
bulk boot before its first requested frame, and MAME runs full emulated frames
from power-on; matching input-frame numbers is therefore insufficient. We did
not compare those differently timed gameplay states or claim their differences
as bugs. A valid Stern Stage 4 reference requires reaching and recording a
semantically equivalent MAME-native approach, checking cabinet settings,
enemy/actor state, RNG/timing and input mapping, and then applying the same
no-jump and jump sequence. The saved native state cannot be loaded into MAME.

### Reproduce the reference runs

The core, generated archives, NVRAM, and frame captures remain under ignored
`build/`; no ROM chips or emulator binary are checked in. A C compiler, make,
git, and the local supported `ga2.zip` are required. The source is an external
checkout separate from this repository:

```sh
git clone https://github.com/libretro/mame2003-plus-libretro.git build/mame2003-plus
git -C build/mame2003-plus checkout --detach a4df20aee7e101304ee094c75a6fdf0c19782f65
make -C build/mame2003-plus -j2
python3 tools/mame_reference.py prepare --source build/mame2003-plus \
  --rom ga2.zip --output build/mame-rom/ga2j.zip
python3 tools/mame_reference.py run --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip \
  --inputs playtest-checkpoints/reference/mame2003-plus/scene1-jump-inputs.txt \
  --output build/mame-jump --capture-from 4000 --capture-every 5
python3 tools/mame_reference.py run --source build/mame2003-plus \
  --rom build/mame-rom/ga2j.zip \
  --inputs playtest-checkpoints/reference/mame2003-plus/scene1-control-inputs.txt \
  --output build/mame-control --capture-from 4000 --capture-every 5
cmp build/mame-jump/frame-004000.ppm build/mame-control/frame-004000.ppm
```

The output directory must be new, preventing stale NVRAM and screenshots from
silently contaminating a run. Metadata records the source commit, actual core,
ROM, seed and input hashes, and capture schedule. The adapter supports four
arcade pad words: bits 0–2 buttons, 4–7 directions, 8 Start, and 9 Coin; it
rejects native practice locks, render flags and service/test switches. It does
not import native saves or emulate practice locks. The old core names Coin
ports differently from the current native runtime; verify effective cabinet
settings and button mapping before using this harness for comparisons.

## Native quartet: boot to settlement

A single [147,360-frame input stream](../playtest-checkpoints/quartet/boot-to-settlement-inputs.txt)
starts at native boot and ends at the [settlement checkpoint](../playtest-checkpoints/quartet/continuous-settlement.state).
It includes the initial four-player cabinet setup and arcade joins; no Start
inputs occur after frame 2030, and both practice locks are set on every frame.
The run passed the [forest transition](evidence/quartet-continuous-forest-transition.png)
at frame 98500, and reached the [settlement](evidence/quartet-continuous-settlement.png)
at frame 147360 with all four named HUDs visible. The earlier
[forest transition state](../playtest-checkpoints/quartet/continuous-forest-transition.state)
is retained for recovery. These are progress checkpoints, **not** a Stage 4
clear or Fin.

The entire tracked input log was independently replayed from native boot and
reproduced the final `.state` byte-for-byte; a replay of its first 98,500
frames also reproduced the recovery checkpoint. The final state SHA-256 is
`afbb8dc18fe30c7bbf924d569eebc809d1e231a2c75b8a605b39861598676e36`.
An additional frame-by-frame pass observed all four player-associated slots
(1, 3, 5, 7) populated for all 144,160 frames from 3201 through 147360.
The audit does not verify their handlers. Slot presence alone is **not** proof
that every hero was alive, landed safely, or remained actively playable at every
moment; the HUD screenshots and lack of later Start inputs provide context,
not a full-game verdict. The audit suppresses rendering and verifies that the
resulting final state matches the recorded checkpoint.

Reproduce the exact replay or audit from the repository root after `make prep`
and `make -j2 test`:

```sh
GA2_SAVE_STATE="$PWD/build/quartet-replay.state" GA2_SAVE_AFTER=147360 \
  build/ga2_boot --play-stream --eeprom ga2-settings.bin.txt \
  < playtest-checkpoints/quartet/boot-to-settlement-inputs.txt > /dev/null
cmp build/quartet-replay.state playtest-checkpoints/quartet/continuous-settlement.state
python3 tools/audit_quartet_replay.py --exe build/ga2_boot
```

## Continuous quartet: settlement to ship

The same run crossed the settlement rocks and forest gap, then reached the
courtyard, tavern, and Stage 4 ship. Inputs, recovery saves, and visible
milestones are retained in the repository:

| Frame | Checkpoint | Evidence / verification |
| ---: | --- | --- |
| 163355 | [Forest far bank](../playtest-checkpoints/quartet/continuous-forest-far-bank.state) | [Four heroes on the bank](evidence/quartet-continuous-forest-far-bank.png), captured on the next frame; each pad changed 219/220 comparison frames |
| 181355 | [Courtyard](../playtest-checkpoints/quartet/continuous-courtyard.state) | [All four HUDs](evidence/quartet-continuous-courtyard.png); pad comparison 219, 206, 219, 216 / 220 |
| 238355 | [Stage 4 ship](../playtest-checkpoints/quartet/continuous-ship.state) | [Ship deck](evidence/quartet-continuous-ship.png); pad comparison 219, 213, 218, 218 / 220 |
| 259355 | [Ship interior](../playtest-checkpoints/quartet/continuous-ship-interior.state) | [Interior](evidence/quartet-continuous-ship-interior.png); pad comparison 219, 213, 219, 219 / 220 |
| 281075 | [Post-boss approach](../playtest-checkpoints/quartet/continuous-postboss-approach.state) | [Next-frame capture](evidence/quartet-continuous-postboss-approach.png); pad comparison 216, 219, 219, 219 / 220 |

Pad comparisons replay the save separately with and without a tested pad's
input and count frames with different actor telemetry; they demonstrate
input-dependent behavior at that checkpoint, not uninterrupted survival.
The [boss encounter](evidence/quartet-continuous-ship-boss.png) was followed
by repeated pulsed Magic with the practice lock; the boss bar disappeared and
the party advanced into the next hallway. A later aim-live continuation
produced multiple falling-depth readings, then [Game Over](evidence/quartet-postboss-game-over.png)
at frame 282876. Three further shared-jump hallway trials also showed falling;
none has established a safe passage. Keep the earlier post-boss save. The
[failed 1,800-frame continuation](../playtest-checkpoints/quartet/postboss-failed-continuation-inputs.txt)
is separately preserved from that save, ending at frame 282875 (one frame before
the Game Over capture); it is not part of the successful route. This is not a
Stage 4 clear.

The rock crossing from frame 147360 used common masks/durations
`80:32 8:0 2:64 3:0 10:64 7:66 95:64 80:0`, followed by
`2:64 2:0 10:64 7:66 95:64 80:0`. At the forest gap, the successful
320-frame segment begins at frame 163035. Relative frames 1–8, 11–12, and
186–320 are neutral; otherwise hold Right. Jump all four on relative frames
23–29, then jump P1/P2/P3/P4 respectively starting at 105/100/110/100 for
seven frames each. These are experiment-specific timings, not a general
success classifier; the tracked input stream is authoritative.

The [settlement-to-far-bank inputs](../playtest-checkpoints/quartet/settlement-to-forest-far-bank-inputs.txt)
are a prefix of [settlement-to-ship](../playtest-checkpoints/quartet/settlement-to-ship-inputs.txt).
The [ship-to-post-boss inputs](../playtest-checkpoints/quartet/ship-to-postboss-inputs.txt)
continue from the ship. Join those latter two to the previously tracked
boot-to-settlement log, in that order, for the exact 281075-frame route:

```sh
cat playtest-checkpoints/quartet/boot-to-settlement-inputs.txt \
    playtest-checkpoints/quartet/settlement-to-ship-inputs.txt \
    playtest-checkpoints/quartet/ship-to-postboss-inputs.txt > build/quartet-boot-to-postboss.txt
python3 tools/audit_quartet_replay.py --exe build/ga2_boot \
    --inputs build/quartet-boot-to-postboss.txt \
    --expected playtest-checkpoints/quartet/continuous-postboss-approach.state
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
    playtest-checkpoints/quartet/continuous-postboss-approach.state \
    --exe build/ga2_boot --pads 1,2,3,4 --frames 220
```

The complete 281075-frame stream was independently replayed from boot and
matched the post-boss state byte-for-byte (input SHA-256
`4c1d70076534fa78fd6297a7aceeceb4245bb2c012303c407c81dc418b69ab43`,
state SHA-256 `1d680bb5d36b238ff60e26dfaebe3d5415d6b40cf5575fba5b9ccab6065c564f`).
It had no Start inputs from frame 3201 onward and both locks on throughout;
all four player-associated slots were populated for all 277875 audited frames
from 3201 through 281075. The boot-to-far-bank, boot-to-courtyard and
boot-to-ship streams, and the ship-to-interior leg, were also independently
replayed to their matching states. The audit reports **missing** slots, so the
key `()` means none of slots 1, 3, 5, 7 were missing, not that the slot list
was empty. The default native stream
includes populated slots 1–47, so the all-objects option (needed for 48–254)
is not required to observe these slots. The audit checks slot population, not
their handlers, and slot presence cannot establish continued life. It has
been renamed in the JSON output to avoid this ambiguity.

The preceding section describes the earlier, incomplete post-boss route. A
later continuation below reached Fin. A no-lock full-game run and the matched
MAME Stage 4 comparison remain unverified.

## Continuous quartet: post-boss to Fin

From the saved post-boss approach, an upper-lane guarded advance and timed
jump brought the party beyond the hallway hazards. A 60-case initial sweep of
movement, delay and action combinations was followed by guarded bursts and
individual jump trials. Those sweeps are exploratory: high shadow depth can
occur during a jump or spell as well as during a fall, so it is not a reliable
standalone survival classifier. From the [regroup save](../playtest-checkpoints/quartet/continuous-hallway-regroup.state)
at frame 286000, the successful 400-frame jump leg holds Right for 120
frames, adding Jump for the first seven, then waits 280 neutral frames. It
reached the [skeleton room](../playtest-checkpoints/quartet/continuous-skeleton-room.state)
at 286400; the [next-frame capture](evidence/quartet-continuous-skeleton-room.png)
shows all four HUDs, and all four differential pad checks reported 219/220
changed samples. Different earlier hallway attempts did reach Game Over; they
are not part of this route.

The same input stream continued through the remaining Stage 4 encounters, the
[castle transition](evidence/quartet-continuous-scene5-transition.png), and
[Stage 5 opening](../playtest-checkpoints/quartet/continuous-stage5-opening.state)
at frame 302000. This save is in a scripted transition: a 220-frame pad
comparison there produced **zero** changes for all four, so it does not prove
interactive controls. At the [Stage 5 storage checkpoint](../playtest-checkpoints/quartet/continuous-stage5-storage.state)
at frame 315000, all four named HUDs are visible and the differential pad
checks reported 201, 201, 186 and 201 changed samples out of 220. The route
then crossed the storage obstruction and entered the final arena.

From the [arena checkpoint](../playtest-checkpoints/quartet/continuous-stage5-arena.state)
at frame 357000, the successful continuation uses the first 12500 frames of
the previously recorded quartet Stage 5 finishing stream; the exact prefix is
saved separately as [continuous-arena-to-fin inputs](../playtest-checkpoints/quartet/continuous-arena-to-fin-inputs.txt).
The [live final ship checkpoint](../playtest-checkpoints/quartet/continuous-stage5-final-ship.state)
at frame 363000 has all four named HUDs in the [next-frame image](evidence/quartet-continuous-stage5-final-ship.png).
Independent pad comparisons at that checkpoint produced 213, 219, 189 and 206
changed samples out of 220. The [Fin checkpoint](../playtest-checkpoints/quartet/continuous-fin.state)
at frame 369500 renders [Fin on the next frame](evidence/quartet-continuous-fin.png).
A longer replay originally stopped at `0x132945 → 0x06ae3b` at frame 369613.
Following the callback chain through a timed indirect call at `0x061f3e`, a
neutral replay now reaches the title and attract sequence without a native stop
in 12000 frames after Fin. This is not proof of an indefinitely running loop
or of hardware equivalence. See [the follow-up](jump-callback-troubleshooting.md#post-fin-dispatch).

This is one native input stream from boot to Fin, **without checkpoint joins
or later Start inputs**, but it uses health and magic practice locks and the
party's survival on every frame has not been established. Pad-response tests and live HUD images establish
that the named quartet was active at selected milestones, not that every hero
remained alive or under independent control on every individual frame. The Fin
cinematic alone is not roster evidence. No unassisted/no-lock or deathless
four-player run is claimed.

Reconstruct the complete stream, using the repository's original EEPROM and
native build, then replay and verify the final checkpoint:

```sh
cat playtest-checkpoints/quartet/boot-to-settlement-inputs.txt \
    playtest-checkpoints/quartet/settlement-to-ship-inputs.txt \
    playtest-checkpoints/quartet/ship-to-postboss-inputs.txt \
    playtest-checkpoints/quartet/postboss-to-stage5-inputs.txt \
    playtest-checkpoints/quartet/continuous-stage5-opening-to-arena-inputs.txt \
    playtest-checkpoints/quartet/continuous-arena-to-fin-inputs.txt > build/quartet-boot-to-fin.txt
python3 tools/audit_quartet_replay.py --exe build/ga2_boot \
    --inputs build/quartet-boot-to-fin.txt \
    --expected playtest-checkpoints/quartet/continuous-fin.state
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
    playtest-checkpoints/quartet/continuous-stage5-final-ship.state \
    --exe build/ga2_boot --pads 1,2,3,4 --frames 220
```

The 369500-frame concatenated input SHA-256 is
`1c310a43ddc5011237e1f5e34622cec097ef4cd86d7d744e57e6c413f34f54dd`;
the Fin state SHA-256 is
`00576eb6b5a451cda43db53c97de2f318d2fefd38ff8d08417c8578f6092569d`.
The complete boot replay independently reproduced that Fin state byte-for-byte.
The [audit output](quartet-boot-to-fin-audit.json) reports locks on for every
frame, no Start from frame 3201 onward, and all four player-associated slots
populated on all 366300 audited frames. As above, slot population is not a
life or control test. The post-boss-to-Stage-5, Stage-5-opening-to-arena, and
arena-to-Fin legs were also replayed individually from their recorded starting
states. The first two matched their recorded destination states; replaying the
arena leg created the Fin state above, which was reloaded to render Fin.

## No-lock smoke test of the same opening inputs

As a first no-lock check, replayed the first 16000 frames of the successful
boot route with health and magic lock bits removed. Aside from render flags,
the arcade inputs are identical; the [exact no-lock inputs](../playtest-checkpoints/quartet/no-lock-smoke/boot-to-demo-inputs.txt)
and [endpoint state](../playtest-checkpoints/quartet/no-lock-smoke/demo.state)
are saved separately. Four named HUDs appear at [frame 8000](evidence/quartet-no-lock-smoke-8000.png),
but by [frame 16000](evidence/quartet-no-lock-smoke-demo.png) the game shows
`Push Button` over attract-mode gameplay, not the quartet's active game. The
independent [audit](quartet-no-lock-smoke-audit.json) reproduced the endpoint,
confirmed both locks off for all 16000 frames and no Start after frame 3200,
and first observed all four player-associated slots absent at frame 10859.
Slot disappearance by itself does not identify the cause or the precise death
time. This fixed-input smoke test failed to produce a no-lock quartet clear;
it does not establish that a different no-lock strategy cannot succeed.
