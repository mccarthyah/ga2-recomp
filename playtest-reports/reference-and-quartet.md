# Reference bring-up and continuous quartet progress

## Status

A MAME-derived reference now runs the supplied ROM chips and accepts a jump
input. **The Stern Stage 4 jump has not yet been compared at matched game
state.** No new discrepancy or gameplay bug is established. We also extended
and independently replayed a four-player native run from boot to a settlement
checkpoint. It has **not** reached Fin, and uses health and magic practice
locks throughout.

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
An additional frame-by-frame pass observed all four shadow slots (1, 3, 5, 7)
present for all 144,160 frames from 3201 through 147360. Shadow-slot presence
alone is **not** proof that every hero was alive, landed safely, or remained
actively playable at every moment; the HUD screenshots and lack of later Start
inputs provide context, not a full-game verdict. The audit suppresses rendering
and verifies that the resulting final state matches the recorded checkpoint.

Reproduce the exact replay or audit from the repository root after `make prep`
and `make -j2 test`:

```sh
GA2_SAVE_STATE="$PWD/build/quartet-replay.state" GA2_SAVE_AFTER=147360 \
  build/ga2_boot --play-stream --eeprom ga2-settings.bin.txt \
  < playtest-checkpoints/quartet/boot-to-settlement-inputs.txt > /dev/null
cmp build/quartet-replay.state playtest-checkpoints/quartet/continuous-settlement.state
python3 tools/audit_quartet_replay.py --exe build/ga2_boot
```

Further attempts moved into the rock obstruction but did not establish a safe
four-hero crossing; the earlier settlement save is the recovery point. The
continuous quartet run from boot to Fin is still unverified, as is a no-lock
full-game run.
