# Couch co-op Scene 4 verification

Historical progress notes below retain the stops known at the time. The later
[post-Fin troubleshooting](jump-callback-troubleshooting.md#post-fin-dispatch)
reaches title and attract on one native quartet replay.

**Final entry coverage: 15 of 15 unordered nonempty rosters.** All four
solos, six pairs, four trios, and the quartet reached live native Scene 4.
This is entry coverage under practice locks, not a Scene 4 clear.

These were three independent runs from native boot, with health and magic
practice locks. We used the 4P cabinet setting for all three and left the
unused pads neutral. This does not verify the separate 2P or 3P cabinet
settings. RGB snapshots confirm the intended party sizes, with these joins:
Stern/Dora, Stern/Dora/Goah, and Stern/Dora/Goah/Trix.

## Initial bridge attempts

| Party | Best verified result in the initial pass | Evidence |
| --- | --- | --- |
| 2P | Cleared Scene 1, entered the Up cavern, crossed the broken bridge, and reached the ice steps with both players. | `build/coop-2-gap-48/075533.png`, `build/coop-2-ice/079933.png` |
| 3P | Cleared Scene 1 and reached the broken bridge in the Up cavern. Dora and Goah made the far side on one attempt, but Stern did not. | `build/coop-3-bridge-prepare/071020.png`, `build/coop-3-gap-25/071085.png` |
| 4P | Cleared Scene 1 and passed the boulder with all four in active combat in the lit cavern. Later bridge attempts lost players. | `build/coop-4-up/088300.png`, `build/coop-4-gap-entry/099500.png` |

At the end of the initial pass, none of the parties had finished the Up
route. Actor slots alone are
not a join/retention oracle: a slot can still exist in the stream after a
fall or while the HUD is back to `Push Button`. Check HUDs and actual
control/landings before counting progression.

## Running the probe

```sh
python3 tools/probe_coop_progress.py "$EEPROM" 4 \
  --exe build/native/ga2_boot --frames 12500 --output build/coop-4-opening
python3 tools/probe_coop_progress.py "$EEPROM" 4 \
  --exe build/native/ga2_boot --load build/coop-4-opening/end.state \
  --policy forward --frames 4800 --output build/coop-4-next
```

Substitute `2` or `3` for smaller parties. Each segment records all four
input columns, captures sampled RGB and GO matches, and saves an absolute
frame checkpoint on completion. `aim` steers joined actors independently;
`aim-wide` extends the search and `aim-live` ignores status 49 as well as 22.
`center-up` centers the pads before walking into the background. `--segment`
accepts repeated `FRAMES:MASK` inputs for short synchronized movement tests.
For the verified 2P gap launch, start at `build/coop-2-bridge-setup/end.state`
(frame 75350) and apply `48:64 6:0 2:64 2:0 8:64 7:66 110:64`.

## Native stops

- 3P frame 36179: post-boss callback `0x06531f` at `0x132945`.
  Replaying the same 3200 inputs after lifting it reached the cave fork.
- 4P frame 62806: cave combat callback `0x10f09f` at `0x132945`.
  Replaying 5000 inputs from frame 59000 after lifting it completed the
  segment with the full party and reached the dark chamber.
- 2P frame 76792 on a failed bridge attempt: callback `0x063464` at
  `0x132945`, after both players were lost. This continue-path stop was
  not fixed or used for milestone verification.

## Follow-up: all party sizes reached playable Scene 4

We completed the Up cavern route at each size. Its treasure exit carried the
party into the shared banner battlefield, so this replay did not select the
Right fork separately. Each party then cleared the courtyard, armored pair,
and tavern and made it through West Gate to active Scene 4 combat.

| Party | Absolute frame | Native checkpoint | Active combat screenshot |
| --- | ---: | --- | --- |
| 2P | 140033 | `build/2-exit-probe/end.state` | `build/2-exit-probe/140033.png` |
| 3P | 132105 | `build/3-scene4/end.state` | `build/3-scene4/132105.png` |
| 4P | 165880 | `build/4-scene4/end.state` | `build/4-scene4/165880.png` |

All screenshots have the expected HUDs. For each joined pad, a 220-frame
single-pad test (Left for 110 frames, then Down; Attack pulsed 6 of 24)
from the same checkpoint changed that pad's avatar position relative to the
neutral-input replay. The control captures are in `build/{2,3,4}-controls/`;
`build/coop-scene4-control-comparison.txt` records the first differences from
neutral. This confirms independently playable pads, not a Scene 4 clear.

### Bridge and cavern regression notes

- For 3P, from `build/coop-3-cross/end.state`, steer `--policy lane --lane 163`
  for 925 frames to prepare the bridge. Start each pad's dash sequence at a
  different offset: Stern 12, Dora 18, Goah 35. Each holds Right until its
  offset, then uses `6:0 2:64 2:0 8:64 7:66`, then holds Right for the rest
  of the 180-frame segment. Replaying with separate `--segment` masks
  produced a byte-identical ending PNG at frame 71105.
- For 4P, start from `build/4-early-gap/end.state` (96900). Align all pads in
  the bridge approach before attempting the dash. The 1,400-frame setup used
  Right for the first 220 frames or while scroll was below 40; otherwise
  steer Right below world x405 or Left above x422. Correct lanes outside
  157–165 and pulse Attack (Attack+Jump below world x365) for 7 of 24
  frames. For the position estimate use P1's state or each secondary
  player's primary actor and add the camera scroll. From `build/4-align.state`
  apply the shared `10:64 6:0 2:64 2:0 8:64 7:66 145:64` sequence. All four
  were on the far side at frame 98480.
- All sizes hit `0x134c18 → 0x08168f` on the late cavern lane-80 replay.
  The handler was already lifted for another entry; this patch admits it
  at the observed bounded dispatch site. All three 3,000-frame lane replays
  completed after the change.
- The 4P treasure exit additionally hit `0x1053d3`. The two documented
  branch rows immediately before the indexed base are now lifted. The
  2,800-frame continuation from 122780 completed after that change.

## Alternate character combinations

In the 4P cabinet the physical slots are Stern (1), Dora (2), Goah (3),
and Trix (4). `probe_coop_progress.py --pads` activates a subset; pass the
same list when resuming. Manual `--segment` masks are in that list's order,
but recorded inputs still have four physical columns. P1's coin and cabinet
controls remain on the first column even when Stern is not playing.

The eight previously untested combinations all have the expected named HUDs
in native combat at frame 3201, with `Push Button` in the unused slots:

| Pads | Party | Opening capture under `build/combinations/` |
| --- | --- | --- |
| `1,3` | Stern / Goah | `long-1,3/003201.png` |
| `1,4` | Stern / Trix | `long-1,4/003201.png` |
| `2,3` | Dora / Goah | `sim-2,3/003201.png` |
| `2,4` | Dora / Trix | `sim-2,4/003201.png` |
| `3,4` | Goah / Trix | `sim-3,4/003201.png` |
| `1,2,4` | Stern / Dora / Trix | `long-1,2,4/003201.png` |
| `1,3,4` | Stern / Goah / Trix | `long-1,3,4/003201.png` |
| `2,3,4` | Dora / Goah / Trix | `sim-2,3,4/003201.png` |

Reproduce any opening with `--frames 3201 --pads LIST`, positional player
count equal to the list length, and the same EEPROM and executable as above.
Without Stern, staggered starts left only one player active; the probe now
pulses Start together for these parties. These openings are not Scene 4
verification. The previously verified Scene 4 party list above is unchanged.

Separate Test-menu probes exposed missing assignment callbacks at `0x139444`.
The recompiler now lifts all nine entries from its ROM table at `0x139544`.
Both alternate menu traces complete without the previous native stop; this
is not gameplay verification in the separate cabinet settings. The original
four-player opening still matches its exact RGB hash and CTest passes 4/4.

### Visual cave steering and first alternate Scene 2 route

`--cave-go` is an opt-in checkpoint mode for the fork approach. It samples
RGB every 12 frames independently of the screenshot stride. On GO Up it
steers all requested pads toward the background; it resumes Right on the
high GO Right inside the cave. It does not select the Right fork itself.
From `build/coop-3-cave/end.state`, use `--cave-go --policy forward --action 4
--frames 3800 --stride 300`. With Stern/Dora/Goah the cues triggered at
39201 (Up) and 40017 (Right), and frame 43000 shows all three HUDs inside the
cavern. Repeating the first 900 frames with screenshot stride 77 produced
the same cues and identical gameplay input words (excluding the render bit).

Stern/Goah/Trix took the **Right fork** and reached the burning settlement
with all three HUDs visible at frame 69020. Chain the following runs with
positional player count `3`, `--pads 1,3,4`, and the same EEPROM and native
executable. After the first row, load the preceding output's `end.state`.

| Output directory under `build/combinations/` | Replay options |
| --- | --- |
| `long-1,3,4` | From boot, `--frames 53000` (default practice policy) |
| `aim-1,3,4` | `--policy aim-live --target 6efa9 --target 6ee58 --target 6ed64 --target 6cf1f --target 6f780 --target 8424c --target 85830 --reach 18 --frames 5400` |
| `return-fork-134` | `--segment 120:128` |
| `right-fork-134` | `--policy aim-live --target 829b8 --target 6ce94 --target 6cf1f --target 7c275 --frames 7000` |
| `mushrooms-134` | `--policy aim-live --target 7ee5d --reach 18 --frames 3500` |

The surviving `7ee5d` enemy was behind the party; adding that target broke
past the mushroom stall. No new Scene 4 combination was verified in this pass.

In the settlement, the legacy lane policy directed the three players Up
because their shadow depths included elevation (Stern's shadow reported
315 while his avatar lane was 128). From frame 77620, `--policy lane
--native-lane --lane 216 --frames 4200` brought Stern's avatar to lane 214
by frame 77971. The party still stopped at scroll 128. The original lane
policy is unchanged for existing replay recipes.

Dora/Goah/Trix also cleared the first boss and took the **Up fork** without
Stern. Use player count `3` and `--pads 2,3,4` on every row; start at boot
and then load each prior output's `end.state`:

| Output directory under `build/combinations/` | Replay options |
| --- | --- |
| `sim-2,3,4` | `--frames 3201` |
| `long-2,3,4` | `--frames 49799` (default practice policy) |
| `aim-2,3,4` | `--policy aim-live --target 6efa9 --target 6ee58 --target 6ed64 --target 8424c --target 85830 --target 9a2c3 --reach 18 --frames 5400` |
| `cave-234` | `--cave-go --policy forward --action 4 --frames 4000` |
| `lane-234` | `--policy lane --lane 216 --cave-go --frames 4500` |
| `boss-234` | `--policy aim-live --only-targets --target 8424c --target 85830 --reach 18 --cave-go --frames 4200` |

The final row detected GO Up at 70165 and the cave's GO Right at 70465.
The RGB capture at 71100 confirms all three named HUDs in the cavern.
From there `--policy aim-live --target 79426 --target 7ee5d --target 7c275
--reach 18 --frames 4600` reached active cavern combat at frame 75700
(`cavern-fight-234/075700.png`), still with all three HUDs.

### Stage 2 terrain steering and platforming checkpoints

Extend `--native-lane` to aim policies as well: elevated terrain can put the
shadow's depth on the opposite side of the target from the avatar's true
lane. On the settlement trace (avatar lane 128, shadow depth 315, enemy lane
151), the old aim moved Up; native aim moved Down. Checked the correction
for both P1 and the noncontiguous physical P3. Existing aim recipes retain
their original behavior unless `--native-lane` is specified.

For both parties, chain the following checkpoint segments (use the same
physical pad list as before). Aim rows with `native` use `--native-lane`.
Targets listed are additional `--target` entries; reach defaults to 24
unless specified.

| Pads | Load directory → output directory (under `build/combinations/`) | Options |
| --- | --- | --- |
| `1,3,4` | `native-lane-134` → `ground-aim-134` | `aim-live`, native, reach 18, targets `92114 79426 7c275 94dc5 71487`, 5800 frames |
| `1,3,4` | `ground-aim-134` → `settlement-forward-134` | `forward --action 3`, 3200 frames |
| `1,3,4` | `settlement-forward-134` → `wall-134-80` | `forward --direction 80 --action 2`, 2100 frames |
| `1,3,4` | `wall-134-80` → `trees-134` | `aim-live`, native, reach 18, target `7fef7`, 4000 frames |
| `1,3,4` | `trees-134` → `forest-lane-134` | `lane --native-lane --lane 265`, 1600 frames |
| `1,3,4` | `forest-lane-134` → `trees-live-134` | `aim-live`, native, reach 30, target `7ee5d`, 3400 frames |
| `2,3,4` | `cavern-fight-234` → `ground-aim-234` | same aim options as `ground-aim-134`, 5800 frames |
| `2,3,4` | `ground-aim-234` → `dark-forward-234` | `forward --action 4`, 3700 frames |
| `2,3,4` | `dark-forward-234` → `dark-aim-234` | `aim-live`, native, reach 17, targets `7c275 6b071 79426`, 4500 frames |
| `2,3,4` | `dark-aim-234` → `lit-234` | `aim-live`, native, reach 18, targets `7ee5d 79426 7c275`, 5000 frames |
| `2,3,4` | `lit-234` → `stalagmites-234` | `lane --native-lane --lane 216`, 2700 frames |
| `2,3,4` | `stalagmites-234` → `bridge-safe-234` | `lane --native-lane --lane 163`, 170 frames |

Stern/Goah/Trix crossed the settlement wall at 92920 and reached the forest
ledge at 101920 with all three HUDs. A shared dash-and-jump follow-up lost
Stern at the ledge; keep `trees-live-134/end.state`. Dora/Goah/Trix passed
from the dark to the lit cavern and reached the broken bridge at 97570
with all three HUDs. A 925-frame bridge approach fell and respawned; keep
`bridge-safe-234/end.state` instead. Neither route has a verified gap
crossing or Scene 4 entry in this pass.

### Staggered gap attempts

Stern/Goah/Trix regrouped on the upper forest lip at frame **102143** with
all three HUDs. From `trees-live-134/end.state`, use the following segments
with `--pads 1,3,4` (one `--segment` per item):

- To `stair-step-134`: `4:66 70:64 6:0 2:64 2:0 8:96 6:98 56:96`.
- To `stair-regroup-134-64`: `12:0,66,66 25:0,64,64 12:0,66,66 20:0`.
  Stern stays neutral while Goah and Trix climb. The final shadow coordinates
  are approximately (160,119), (154,131), and (163,127).

From that lip, 125 dash/jump offsets (each pad 0/4/8/12/16 frames) and
125 ordinary-jump offsets (0/3/6/9/12 frames) did not yield a full-party
crossing without falls. Keep the regroup checkpoint rather than the grid
endpoints.

For Dora/Goah/Trix, from `bridge-safe-234`, a 240-frame lane-163 follow-up
first dropped Dora at 97687 (shadow y=1259). Two 125-trial staggered dash
and jump grids from earlier checkpoints (97651 at target lane 163 and
97685 at target lane 155) did not produce a fall-free crossing. Ordinary
end-frame positions after a respawn were rejected. No new Stage 4 entry.

For checkpoint probes, `--fall-y 500` checks each selected physical pad's
shadow every frame, reports the first pad and absolute frame at or below
the cutoff, and exits nonzero without publishing an end checkpoint. This
is a platforming heuristic, not a generic survival oracle. Replaying the
240-frame lane-163 attempt above with the guard reproduced Dora's fall and
left no `end.state`.

### Two-player follow-up without Stern

Dora/Trix cleared the first boss, took the Up fork and reached active
combat in the dark cavern at frame **68900** with both named HUDs. To
reproduce, use positional player count `2`, `--pads 2,4`, and chain the
following checkpoints under `build/combinations/`:

| Output directory | Replay options |
| --- | --- |
| `sim-2,4` | From boot, `--frames 3201` |
| `long-2,4` | Default practice policy, `--frames 49799` |
| `boss-2,4` | `--policy aim-live --native-lane --cave-go --target 6efa9 --target 6ee58 --target 6ed64 --target 8424c --target 85830 --target 9a2c3 --reach 18 --frames 9500` |
| `cavern-24` | `--policy aim-live --native-lane --target 79426 --target 7c275 --target 94dc5 --target 7ee5d --reach 18 --frames 6400` |

The boss segment detected GO Up at 58965 and the cave's GO Right at 59253.
The equivalent boss segment with Dora/Goah needed another targeted run
(`boss-only-23`, `--policy aim-live --native-lane --only-targets --target
8424c --target 85830 --reach 18 --cave-go --frames 5400`). It detected Up
at 62729 but did not verify cave entry. Goah/Trix retained both HUDs but
was still near the cart encounter at 62500.

A separate forest test held Goah/Trix neutral and tried 432 Stern-only
approaches from `stair-regroup-134-64`, varying retreat distance, double-tap
run-up, jump timing, direction, and Jump versus Attack+Jump. It did not
verify a first landing across the gap. No new Stage 4 combination was
verified in this pass.

### Dora pair checkpoints

Dora/Goah reached Stage 2 cavern combat with both named HUDs at 87300
(`cavern-23/087300.png`). Dora/Trix advanced to the broken bridge with
both named HUDs at 75400 (`next-2,4/075400.png`). Neither crossed the
bridge in this pass. Use positional player count `2`, the listed physical
pads, and load each previous output's `end.state`:

| Pads | Load → output under `build/combinations/` | Options |
| --- | --- | --- |
| `2,3` | `boss-only-23` → `next-2,3` | `--policy aim-live --native-lane --target 79426 --target 7c275 --target 94dc5 --target 7ee5d --target 6b071 --target 8424c --target 85830 --reach 18 --frames 6500` |
| `2,3` | `next-2,3` → `gate-2,3` | `--policy aim-live --native-lane --only-targets --target 8424c --target 85830 --target 9a5fc --target 9a5aa --target 92114 --reach 12 --cave-go --frames 6500` |
| `2,3` | `gate-2,3` → `cavern-23` | `--policy aim-live --native-lane --target 79426 --target 7c275 --target 94dc5 --target 7ee5d --reach 18 --frames 6400` |
| `2,4` | `cavern-24` → `next-2,4` | Same options as `next-2,3` |
| `2,4` | `next-2,4` → `bridge-ready-24` | `--policy lane --native-lane --lane 160 --fall-y 500 --frames 104` |

The Dora/Goah gate replay saw Up at 77713 and the cave's Right at 78001.
For Dora/Trix, extending the bridge approach to 160 frames first dropped
Trix at 75529. A 78-case Trix-only sweep from `bridge-ready-24` (Dora
neutral, 0–24 frames of lead-in in steps of two, Right or either diagonal,
Jump or Attack+Jump) did not find a fall-free crossing. Retain the safe
75504 launch checkpoint. Goah/Trix moved beyond the cart and reached
outdoor combat but did not verify a Stage 2 entry. Stage 4 coverage is
unchanged.

### Continue-path fix and Dora/Goah/Trix bridge recovery

Goah made the far side during the 925-frame lane-163 attempt; Dora and Trix
fell. Keeping Goah live and pulsing the other two Start buttons exposed a
native stop at frame 100327 (`0x132945` → `0x0645a0`). The callback is
installed by the ROM at `0x064556`. After lifting that target, the same
input segment finished and restored both HUDs. The follow-up verified all
three avatars in play on the far side, eventually reaching the dark
cavern's treasure area at 118825. This is an **arcade continue**, not a
fall-free crossing or a Stage 4 entry. The probe now accepts Start (256)
in fixed segments; coin and global controls are still excluded.

Use player count `3` and `--pads 2,3,4` throughout; each output below loads
the preceding `end.state`:

| Output under `build/combinations/` | Input/policy |
| --- | --- |
| `bridge-prepare-234` | From `bridge-safe-234`'s predecessor **`stalagmites-234`**, `--policy lane --native-lane --lane 163 --frames 925` |
| `bridge-recovery-234` | `--policy forward --action 2 --frames 2000` |
| `bridge-rejoin-234` | `--segment 8:256,1,256 --segment 24:0,1,0 --segment 8:256,1,256 --segment 60:1` |
| `bridge-regroup-234` | `--policy aim-live --native-lane --target 7ee5d --target 92114 --target 79426 --target 7c275 --reach 18 --frames 2200` |
| `ice-down-234` | `--policy forward --direction 80 --action 2 --frames 2500` |
| `ice-fight-234` | `--policy aim-live --native-lane --target 829b8 --target 8146c --target 6cec9 --target 7eb39 --reach 18 --frames 4800` |
| `ice-exit-234-96` | `--policy forward --direction 96 --action 2 --frames 3600` |
| `treasure-234` | `--policy aim-live --native-lane --target 7c275 --target 6cf1f --target 6ce94 --reach 18 --frames 5300` |

A 240-case Trix-only run-up sweep from the separate `bridge-ready-24`
checkpoint did not verify a crossing. A frame-by-frame check of the
historical Stern/Dora/Goah `12/18/35` replay also shows Stern and Dora
falling during that short segment; its matching ending image alone does
not establish a fall-free jump. The later Scene 4 checkpoint still
verifies that full party in active play.

### Eighth roster verified in playable Scene 4

Dora/Goah/Trix (`--pads 2,3,4`, player count `3`) exited the treasure
cavern into the banner battlefield, cleared the courtyard and tavern, and
reached the Scene 4 waterfront at 167475. The replay below continued into
active ship combat with all three HUDs at **168276**
(`build/combinations/scene4-234/168276.png`). It left a full-party save at
169275. This route uses the bridge continues documented above.

Starting from `treasure-234/end.state`, chain the following output
checkpoints under `build/combinations/`. Aim rows use `--policy aim-live
--native-lane`; the listed addresses are `--target` arguments.

| Output | Options |
| --- | --- |
| `treasure-push-234-80` | `--policy forward --direction 80 --action 1 --frames 3000` |
| `barrels-234` | Aim, targets `6519f 673f3 9a14b 6cf1f 6cec9 8168f`, reach 18, 5400 frames |
| `market-234` | Aim, targets `79426 7c275 92114 8424c 85830`, reach 20, 6400 frames |
| `court-entry-234` | `--policy center-up --center-x 182 --frames 1450` |
| `court-fight-234` | Aim, targets `8424c 85830 6efa9 6ee58 6ed64 92114`, reach 17, 8500 frames |
| `court-push-234` | `--policy forward --direction 80 --action 3 --frames 3700` |
| `court-live-234` | Aim, `--only-targets`, targets `72880 7660e 8424c 85830`, reach 20, 6200 frames |
| `tavern-234` | Aim, targets `86fe6 86ca7`, reach 16, 6800 frames |
| `tavern-green-234` | Aim, `--only-targets`, targets `8a4e1 85830 8424c 86fe6`, reach 18, 7200 frames |
| `scene4-234` | Aim, targets `8168f 97bda`, reach 20, 1800 frames |

From the final checkpoint, the same 220-frame single-pad comparison used
above independently changed the respective avatar's position/depth versus
neutral on 142/220 samples for Dora, 214/220 for Goah, and 142/220 for Trix.
This brings verified playable Scene 4 coverage to **8 of 15** unordered
character combinations. No Scene 4 clear was tested here.

### Forest recovery and two-player battlefield entry

Stern/Goah/Trix reached the far side of the Right-fork forest gap using
falls, respawns, and Start pulses, not a fall-free jump. From
`stair-regroup-134-64/end.state`, replay with `--pads 1,3,4`:

| Output under `build/combinations/` | Repeated `--segment` arguments |
| --- | --- |
| `ledge-up-134` | `28:32 16:0` |
| `forest-far-134` | `7:66,66,64 2:64 7:64,64,66 156:64` |
| `forest-rejoin-134` | `100:0,0,65 8:256,256,65 24:0,0,65 8:256,256,65 180:65` |
| `forest-regroup-134` | `8:256,1,1 25:0,1,1 8:256,1,1 300:65` |

All three avatars and HUDs are on the far side at 103020. From there
`--policy aim-live --native-lane --target 7ee5d --target 829b8 --target
6ce94 --target 6cf1f --target 7c275 --reach 18 --frames 6200` first stopped
at frame 108324 (`0x132945` → `0x083282`). The callback is installed at
ROM address `0x083209`. After lifting it, the identical replay reached
festival combat at 109220 with all three HUDs (`forest-exit-134`).

Dora/Goah advanced from `cavern-23` to the banner battlefield at 136550 with
both avatars and HUDs. Chain with `--pads 2,3` and player count `2`:

| Output | Options |
| --- | --- |
| `cavern-ground-23` | `aim-live`, native lane, targets `92114 79426 7c275 94dc5 71487`, reach 18, 8000 frames |
| `dark-forward-23` | `forward --action 4`, 3700 frames |
| `dark-aim-23` | `aim-live`, native lane, targets `7c275 6b071 79426`, reach 17, 4500 frames |
| `lit-23` | `aim-live`, native lane, targets `7ee5d 79426 7c275`, reach 18, 5200 frames |
| `stalagmites-23` | `lane --native-lane --lane 216`, 2700 frames |
| `bridge-approach-23` | `lane --native-lane --lane 163`, 950 frames |
| `bridge-jump-23` | `forward --action 2`, 1200 frames |
| `ice-fight-23` | `aim-live`, native lane, targets `79426 7ee5d 7c275 829b8 8146c 6cec9 7eb39`, reach 18, 5500 frames |
| `ice-exit-23-96` | `forward --direction 96 --action 2`, 3800 frames |
| `treasure-23` | `aim-live`, native lane, targets `7c275 6cf1f 6ce94`, reach 18, 5300 frames |
| `treasure-push-23` | `forward --direction 80 --action 1`, 3000 frames |
| `barrels-23` | `aim-live`, native lane, targets `6519f 673f3 9a14b 6cf1f 6cec9 8168f`, reach 18, 5400 frames |

The bridge approach dropped Dora, who respawned during the jump replay;
both were fighting on the far side at 113550. Dora/Trix remain blocked at
the bridge: neither remained on the far side in the 1050-frame approaches
at target lanes 155, 163, 175, and 185.

Later segments reuse the `234` Stage 4 route's policies, targets, and frame
counts, with the physical pad lists for each party:

- `23`: from `barrels-23`, run `market`, `court-entry`, `court-fight`,
  `court-push`, `court-live`, `tavern`, `tavern-green`, and `scene4` as above,
  replacing the `234` output suffix with `23`.
- `134`: from `forest-exit-134`, first use `--policy aim-live --native-lane
  --target 829b8 --target 6ce94 --target 6cf1f --target 7c275 --target 94dc5
  --reach 18 --frames 7000` to `settlement-next-134`. Then use the same
  `234` options for `market` with **6500** frames, and reuse the succeeding
  options, replacing the output suffix with `134`.

Both parties reached playable Stage 4. From each `scene4` output above,
repeat its aim options for 1800 frames for `ship-23`, or 2600 frames for
`ship-134` (use `--stride 200` for the named captures).

| Party | Active ship combat capture under `build/combinations/` | Pad samples different from neutral (out of 220) |
| --- | --- | --- |
| Dora / Goah | `ship-23/179601.png` | P2 213, P3 219 |
| Stern / Goah / Trix | `ship-134/160970.png` | P1 217, P3 216, P4 217 |

All named HUDs and avatars were visible; the independent pad checks used
the same Left/Down and pulsed Attack sequence as above. Stage 4 entry is
now verified for **10 of 15** combinations. Neither route tested a clear.

### Remaining-roster fork and cart follow-ups

Dora/Trix tried the **Right fork** instead of continuing to retry the
broken bridge. Starting from `long-2,4/end.state`, repeat the `boss-2,4`
options with only 5965 frames (`fork-before-24`), then switch off
`--cave-go`. Chain these segments with `--pads 2,4`:

| Output | Options |
| --- | --- |
| `right-fork-24` | `aim-live`, native lane, targets `829b8 6ce94 6cf1f 7c275 7ee5d`, reach 18, 7500 frames |
| `settlement-24` | `aim-live`, native lane, targets `7c275 79426 71487 94dc5 92114`, reach 18, 8000 frames |
| `wall-24` | `forward --direction 80 --action 2`, 3500 frames |
| `trees-24` | `aim-live`, native lane, targets `7ee5d 7fef7`, reach 27, 6200 frames |

The Right fork reached the settlement with both HUDs at 66465. The
separate Up-fork Dora-only run-up grid (306 cases, with Trix neutral) did
not yield a verified bridge crossing.

Goah/Trix cleared the first boss and passed the cavern boulder with both
HUDs at 122400 (`boulder-up-34`). Starting with `field-34/end.state`, chain
these native replays with `--pads 3,4`:

| Output | Options |
| --- | --- |
| `obstacle-3,4` | `aim-live`, native lane, `--only-targets --cave-go`, targets `6f780 6cf1f 6ce94 8424c 85830`, reach 12, 5800 frames |
| `pull-34` | `aim-live`, native lane, `--cave-go`, targets `6efa9 6ee58 6ed64 8424c 85830`, reach 15, 7800 frames |
| `pull-lane-34` | `lane --native-lane --lane 216 --cave-go`, 4800 frames |
| `finalboss-34` | `aim-live`, native lane, `--only-targets --cave-go`, targets `8424c 85830 92114`, reach 16, 7500 frames |
| `cavern-34` | `aim-live`, native lane, targets `79426 7c275 94dc5 7ee5d`, reach 18, 9000 frames |
| `boulder-up-34` | `up-quiet`, 3200 frames |
| `lit-34` | `aim-live`, native lane, targets `7ee5d 79426 7c275`, reach 18, 5300 frames |

The first boss replay detected cave GO Up at 107237 and GO Right at 108029.

Dora/Trix then regrouped on the far side of the forest gap and reached
festival combat at **103362** with both HUDs (`festival-24/103362.png`).
Trix advanced after a fall; Dora rejoined with Start. From `trees-24`,
chain the following with `--pads 2,4`:

| Output | Options |
| --- | --- |
| `forest-lane-24` | `lane --native-lane --lane 265`, 1700 frames |
| `trees-live-24` | `aim-live`, native lane, target `7ee5d`, reach 30, 4000 frames |
| `stairs-24` | Segments `4:66 70:64 6:0 2:64 2:0 8:96 6:98 56:96` |
| `stair-regroup-24` | Segments `12:0,66 25:0,64 12:0,66 20:0` |
| `forest-gap-24-12` | Segments `12:32 7:66,64 12:64 7:64,66 175:64` |
| `forest-rejoin-24` | Segments `8:256,1 25:0,1 8:256,1 420:65` |
| `forest-exit-24` | `aim-live`, native lane, targets `7ee5d 829b8 6ce94 6cf1f 7c275`, reach 18, 6400 frames |
| `festival-24` | `aim-live`, native lane, targets `79426 7c275 92114 6cf1f 6ce94`, reach 18, 6200 frames |

Goah/Trix also got both players past the broken bridge through an arcade
continue. From `lit-34`, run `--policy lane --native-lane --lane 163
--frames 1100` (`bridge-prep-34`), then `8:1,256 24:1,0 8:1,256 200:65`
(`bridge-rejoin-34`). Follow with `aim-live` plus native lane, targets
`79426 7ee5d 7c275 829b8 8146c 6cec9 7eb39`, reach 18, 6200 frames
(`ice-fight-34`), then `forward --direction 80 --action 2`, 2500 frames
(`ice-down-34`). Both avatars are visible at the ice steps at 137740.

Stern/Goah cleared the cart and first boss, saw GO Up at 98885 and the
cave's GO Right at 99701 (`finalboss-13`), and fought in the cavern with
both HUDs at 110680 (`cavern-13/110680.png`). The latest `ground-cavern-13`
checkpoint is at the boulder approach. Stern/Dora/Trix cleared the cart
and reached the first-stage fork area; no cavern entry was verified.
Stern/Trix is still blocked near the cart approach. No new Stage 4 entry
was verified in this pass (coverage remains 10 of 15).

### Dora/Trix verified on Stage 4

The pair reached live ship combat with both avatars visible at **166563**
(`build/combinations/ship-24/166563.png`). From `ship-24/end.state`
at 167662, independent 220-frame input replays changed pad 2's actor
trajectory on 59 frames and pad 4's on 54 frames versus neutral.
Coverage is now **11 of 15**; this was not a Stage 4 clear.

From `court-fight-24/end.state` (127312), the final replay chain uses
physical pads `2,4`. All `aim-live` rows use `--native-lane`:

| Output | Options |
| --- | --- |
| `court-up-24` | `center-up --center-x 182`, 1450 frames |
| `court-boss-24` | `aim-live`, targets `8424c 85830 6efa9 6ee58 6ed64 92114`, reach 17, 8500 frames |
| `court-push-24` | `forward --direction 80 --action 3`, 3700 frames |
| `court-live-24` | `aim-live --only-targets`, targets `72880 7660e 8424c 85830`, reach 20, 6800 frames |
| `tavern-24` | `aim-live`, targets `86fe6 86ca7`, reach 16, 6800 frames |
| `tavern-green-24` | `aim-live --only-targets`, targets `8a4e1 85830 8424c 86fe6`, reach 18, 9200 frames |
| `ship-24` | `aim-live`, targets `8168f 97bda`, reach 20, 3900 frames |

Stern/Goah also crossed the broken bridge without Start in this replay:
from `bridge-prep-13`, run `forward --action 2` for 1600 frames. Both
avatars are visible beyond the bridge in `bridge-jump-13/129630.png`.
Goah/Trix reached the settlement beyond the cavern with both avatars
visible in `treasure-clear-34/169540.png`.

The default state stream omits slots beyond 47, even though the game
updates object slots 0–254. Opt into higher-slot telemetry with
`GA2_STATE_ALL_OBJECTS=1`. The 220-frame Dora/Trix neutral replay reported
25 additional slots (highest 140) with identical avatar trajectories.
The stalled Stern/Dora/Trix fork checkpoint had a defeated enemy in slot
48; higher-slot telemetry alone does not establish what blocks that exit.

### Goah/Trix verified on Stage 4

Both are visible on the Stage 4 dock in live gameplay at **209341**
(`build/combinations/ship-deck-34/209341.png`). At the following checkpoint
(209390), pad 3 changed its trajectory on 190 of 220 comparable frames and
pad 4 on 219 of 220. An inactive pad 1 produced zero comparable frames and
failed the check as expected. This brings coverage to **12 of 15**, not a
Stage 4 clear.

From `tavern-34/end.state` (203590), use physical pads `3,4` and chain:

| Output | Options |
| --- | --- |
| `tavern-up-34` | `center-up --center-x 248`, 1700 frames; Stage 4 title at 205290 |
| `ship-verified-34` | `aim-live --native-lane`, targets `8168f 97bda`, reach 20, 3900 frames |
| `ship-deck-34` | Segments `60:64,80 140:65` |

Use `python tools/check_coop_controls.py EEPROM CHECKPOINT --pads 3,4`
to repeat the response check. It compares each driven pad against the same
neutral start under practice locks; review the RGB captures separately to
confirm roster and scene.

### Stern/Goah verified on Stage 4

Both characters are clearly visible in ship combat at **226981**
([capture](evidence/scene4-stern-goah.png)). At the 228880 checkpoint, pad 1
changed its trajectory on 153 of 220 comparable frames and pad 3 on 152.
Coverage is **13 of 15**; this was not a Stage 4 clear.

From `barrels-deep-13/end.state` (159730), chain these passes with
`--pads 1,3`. The first `aim-live` pass uses full object telemetry
(`GA2_STATE_ALL_OBJECTS=1` for `courtyard-boss-13` only); all `aim-live`
and `lane` rows use `--native-lane`.

| Output | Options |
| --- | --- |
| `courtyard-boss-13` | `aim-live --only-targets`, targets `86fe6 86ca7`, reach 14, 10000 frames |
| `barricade-13` | `aim-live`, targets `6e14a 72880`, reach 18, 5000 frames |
| `court-center-13` | `center-up --center-x 180`, 1800 frames |
| `court-live-13` | `aim-live`, targets `8424c 85830 92114 86fe6`, reach 18, 8500 frames |
| `market-lower-13` | `lane --lane 269`, 3500 frames |
| `market-fight-13` | `aim-live`, targets `79426 7c275 92114 8424c 85830`, reach 18, 7500 frames |
| `court-entry-13` | `center-up --center-x 182`, 1450 frames |
| `court-boss-13` | `aim-live`, targets `8424c 85830 6efa9 6ee58 6ed64 92114`, reach 17, 8500 frames |
| `courtyard-push-13` | `forward --direction 80 --action 3`, 3700 frames |
| `courtyard-live-13` | `aim-live --only-targets`, targets `72880 7660e 8424c 85830`, reach 20, 6800 frames |
| `tavern-new-13` | `aim-live`, targets `86fe6 86ca7`, reach 16, 6800 frames |
| `tavern-up-13` | `center-up --center-x 248`, 1700 frames |
| `ship-new-13` | `aim-live`, targets `8168f 97bda`, reach 20, 3900 frames |

### Unblocking the cart and first fork for the last two rosters

The two stalled replays had no free pairs in the ordinary object pool
(slots 8–103). In both, most occupied slots were settled drops handled by
`0x653a8`. The cart wave advanced the scheduled-event count to 52 but the
activation count remained 50; the first-fork wave showed 59 versus 57.
Steering at the already-stalled gate did not restore those spawns.

Instead, reload before the trigger and use `--policy pickup --frames 2600`.
It uses the full object stream and taps Attack without Jump at nearby drops.
The target selection stays away from the right screen edge. Both pickup
replays matched their prototype input logs and end states byte for byte.

- `1,4`: `long-1,4` (53000) → `food-14` (55600), then full-object
  `aim-live --native-lane`, targets `765b9 94dc5 86fe6`, reach 18,
  8500 frames (`cart-open-14`). Scroll passed the previous cap by 56601.
  Follow with `center-up --center-x 162`, 1900 frames (`cart-bossup-14`)
  and `aim-live --native-lane`, targets `86fe6 86ca7 8424c 85830 6f780`,
  reach 18, 9200 frames (`cart-bosslive-14`). The replay took the Right fork.
- `1,2,4`: `pull-124` (98980) → `food-124` (101580), then full-object
  `aim-live --native-lane --cave-go`, targets `92107 92114 8424c 85830`,
  reach 17, 9000 frames (`fork-food-fight-124`). GO Up at 104569 and
  cave GO Right at 104869; all three reached the cavern.

The trio's successful bridge continuation starts at `fork-food-fight-124`.
For `aim-live` use `--native-lane`:

| Output | Options |
| --- | --- |
| `cavern-124` | `aim-live`, targets `79426 7c275 94dc5 7ee5d`, reach 18, 9000 frames |
| `boulder-up-124` | `up-quiet`, 3200 frames |
| `lit-124` | `aim-live`, targets `7ee5d 79426 7c275`, reach 18, 5300 frames |
| `bridge-direct-124` | `forward --action 2`, 640 frames from `lit-124` (no lane prep) |
| `bridge-far-124` | Repeat `8:65,65,256 24:65,65,0` 24 times; Trix uses the arcade continue |
| `ice-fight-124` | `aim-live`, targets `79426 7ee5d 7c275 829b8 8146c 6cec9 7eb39`, reach 18, 5500 frames |
| `ice-exit-124` | `forward --direction 96 --action 2`, 4200 frames |
| `treasure-124` | `aim-live`, targets `7c275 6cf1f 6ce94`, reach 18, 5300 frames |
| `treasure-push-124` | `forward --direction 80 --action 1`, 3000 frames |
| `barrels-124` | `aim-live`, targets `6519f 673f3 9a14b 6cf1f 6cec9 8168f`, reach 18, 5400 frames |
| `treasure-down-124` | `forward --direction 80 --action 1`, 3300 frames |
| `treasure-clear-124` | `aim-live`, same targets as `barrels-124`, reach 18, 6000 frames |
| `market-124` | `aim-live`, targets `79426 7c275 92114 8424c 85830`, reach 20, 6800 frames |
| `chest-skeletons-124` | `aim-live`, targets `8168f 6cf1f 9a14b`, reach 20, 6800 frames |
| `market-new-124` | Same options as `market-124`, 6800 frames |
| `court-entry-124` | `center-up --center-x 182`, 1450 frames |
| `court-fight-124` | `aim-live`, same options as `court-boss-13`, 8500 frames |
| `court-push-124` | `forward --direction 80 --action 3`, 3700 frames |
| `court-live-124` | `aim-live --only-targets`, same options as `courtyard-live-13`, 6800 frames |
| `tavern-124` through `ship-124` | Same options as the final three Stern/Goah rows |

The resumed trio is visible at the ice steps at **129021**
(`bridge-far-124/129021.png`), and at the live treasure fight at **168988**
(`market-124/168988.png`).

For Stern/Trix, chain from `cart-bosslive-14` with physical pads `1,4`:

| Output | Options |
| --- | --- |
| `prisoner-14` | `aim-live --native-lane --cave-go`, targets `6efa9 6ee58 6ed64 92114`, reach 17, 9800 frames |
| `mushrooms-14` | Same options as `right-fork-24` except 6500 frames |
| `settlement-14` through `trees-live-14` | Same options as `settlement-24`, `wall-24`, `trees-24`, `forest-lane-24`, `trees-live-24` |
| `stairs-14` then `stair-regroup-14` | Same segments as `stairs-24` and `stair-regroup-24` |
| `forest-gap-14` | Same segments as `forest-gap-24-12`; here they approach the gap rather than clearing it |
| `forest-exit-14` then `festival-14` | Same options as the equivalent `-24` rows; here they arrive at the foot of the forest lip |
| `ledge-long-14` | `forward --direction 96 --action 2`, 180 frames |
| `gap-a-14` | Segments `12:32 7:66,64 12:64 7:64,66 175:64` |

At **128329** (`gap-a-14/128329.png`), both are on the far forest bank.

### Stern/Dora/Trix verified on Stage 4

The trio reached the ship at **215438** (`ship-124/215438.png`). A short
`40:0,16,128` follow-up visibly separates all three avatars at **215478**
([capture](evidence/scene4-stern-dora-trix.png)). At the 215438 checkpoint, pads 1, 2 and 4
changed their respective actor trajectories on 219, 219 and 215 of 220
comparable frames. Coverage is **14 of 15** at this point, not a clear.

### Stern/Trix verified on Stage 4

The final pair is visible in live ship gameplay at **189830**
([capture](evidence/scene4-stern-trix.png)). At the 190529 checkpoint,
pad 1 changed its trajectory on 219 of 220 comparable frames and pad 4
on 215 of 220. That completes **15 of 15** playable Scene 4 entries.

From `gap-a-14` use physical pads `1,4`. All `aim-live` rows use native lane:

| Output | Options |
| --- | --- |
| `forest-far-exit-14`, `festival-new-14` | Same options as `forest-exit-24`, `festival-24` |
| `market-new-14` | Same options as `market-124`, 6800 frames |
| `court-entry-new-14` | `center-up --center-x 182`, 1450 frames |
| `court-fight-new-14` | Same options as `court-fight-124`, 8500 frames |
| `court-up-alt-14` | `center-up --center-x 182`, 1450 frames, after reaching the Up cue |
| `court-boss-alt-14` | Same options as `court-fight-124`, 8500 frames |
| `court-push-alt-14`, `court-live-alt-14`, `tavern-alt-14`, `tavern-up-alt-14`, `ship-alt-14` | Same options as the last five Stern/Goah rows |

## Stage 4 completion follow-up

All 15 rosters were replayed into Stage 4 with practice locks. **No roster has a verified clear.** The furthest verified run (Stern, Dora, Goah) crossed the cliff gap, entered the inner castle, and defeated the visible armored boss. [Frame 161131](evidence/scene4-stern-dora-goah-inner-pit.png) records the trio at the next pit. The longer replay went to Continue after falls, not to the next stage. Alternate lane and jump trials did not get all three across. Other rosters remain at earlier checkpoints, including the ship stairs and palace balcony.

Fixed two native dispatch stops found on the trio route. Replaying the original input logs with dispatch tracing confirmed `0x134c18 → 0x829b8` in both cliff runs (1,324 and 1,331 recorded frames), and `0x132945 → 0x8423f` in the inner castle run (576 recorded frames). Each replay continued for another 30 frames with neutral controls and practice locks. This verifies the fixes against the original stop paths, not a stage clear.

### Alternate routes

The four-player route broke through the balcony gate, entered another castle hall, and reached the [bridge encounter with all four heroes](evidence/scene4-quartet-bridge.png) at frame 194931. From the quartet's balcony endpoint, the replay used a Right running jump, then native-lane targeting of `8146c 829b8 71487 77f21 7ee5d 6a587 6a63e` (4,600 frames, reach 24). In the next hall it targeted `79426 7c275 8168f 97bda 984cb 829b8 7a9f6 7d762 6a707 8146c 7ee5d` (7,200 frames, reach 18), then followed the Right GO cue with Down+Right and attack/jump (1,400 frames). The first bridge wave was defeated; the next wave spawned two enemies handled by `72880`. Walking up the bridge during that encounter did not trigger a transition. The quartet is still alive at the saved bridge checkpoint, not past Stage 4.

The quartet subsequently cleared both `72880` enemies by pulsing stationary Magic (4 frames on, 12 off, repeated 190 times from frame 197931). The enemy counter reached zero. From frame 200971, 2,400 frames of Up+Right with pulsed Attack+Jump advanced all four to the [cliff beyond the bridge](evidence/scene4-quartet-cliff.png) at frame 203371. Right and Down+Right did not reproduce that transition. Goah's solo also advanced through the cliff fight (native-lane targeting `7d762` and `72880`, reach 28), but the tested jumps toward the lower pillar fell. Neither route produced a Stage 4 clear.

The quartet later crossed both cliff gaps with all four heroes, verified at the [far-bank checkpoint, frame 210493](evidence/scene4-quartet-far-bank.png). From the approach replay `quartet-cliff-gate-18`, branch at frame 209953. Use `1:66 55:64 105:0` to land Stern and Dora on the pillar, then `18:0,0,64,0 7:0,0,66,0 34:0,0,64,0 24:0,0,0,64 7:0,0,0,66 34:0,0,0,64 90:0` to bring Goah and Trix onto it. For the second jump, hold Right on every pad for 75 frames; add Jump on Goah/Trix for the first seven frames and on Stern/Dora for frames 13–19. Then wait 90 frames. Do not use the immediate `--fall-y` cutoff for this crossing: shadow depth can briefly spike during a successful landing.

From the far bank, `2:64 2:0 14:64 7:66 160:64` advanced the quartet up the ledge. The subsequent combat replay reached the [inner castle with all four heroes](evidence/scene4-quartet-inner-castle.png). This is a checkpoint, not a Stage 4 clear.

The quartet defeated the inner-castle armored boss and the two enemies that spawned afterward. At the boss, retreating Left for 100 frames before pulsing Attack+Magic brought the boss away from the right camera boundary; the encounter counter then reached zero. For the two following enemies, the lane-248 approach followed by stationary Magic cleared the wave. The quartet then advanced to [frame 226770 at the post-boss pit](evidence/scene4-quartet-post-boss-pit.png), with four grounded actor shadows at scroll 464. Later timings lost Stern, so the earlier checkpoint was kept. This is not a stage clear.

After pulling `0903d38`, the quartet crossed the post-boss pits. The key was moving Goah, Dora, and Trix together while delaying Stern's approach, then using the upper lane before the last running jump. From `q-pit-step-8-80-3`, use `12:64,0,0,0 7:66 38:64 70:0`, then `3:64 7:66 36:64 85:0`, then `36:32 2:64 2:0 5:64 7:66 48:64 90:0`. The quartet reached the [lower castle floor beyond the pits](evidence/scene4-quartet-past-pits.png). That replay exposed a new object callback (`70d9c`, which can install `70eee`) with a two-entry state table at `70da4`. This remains short of a verified Stage 4 clear.

With the post-pit callback chain enabled (`70d9c`, `70e5c`, `70eee`), the original inputs passed the frame-230687 stop. The quartet remained active through frame 231006. The replay then stopped at frame 231096 on untranslated callback `8bdc1` at `132945`; that is the next native blocker.

### First verified Stage 4 clear: quartet

**Stern, Dora, Goah, and Trix cleared Stage 4 with practice locks.** From `q-drop-80`, replay 4,300 frames of native-lane targeting (`9a5fc 79426 7c275 72880`, only those targets, default reach). From that save, target `7ee5d 8a4e1 8bdc1 8be1f` for 3,800 frames (native lane, reach 29, only those targets). Finish with Right and pulsed ground Attack (`--policy forward --direction 64 --action 1`). [Frame 237091](evidence/scene4-quartet-boss-defeated.png) shows all four after the lower-hall boss defeat. [Frame 237826](evidence/scene5-title-after-quartet.png) shows the native Scene 5 title; the telemetry still lists all four players. Stage 5 is not yet playable on this route: it stops at the indirect jump at `0x102b04` on frame 237835, after the title appears. No other roster clear has been verified.

### Remaining roster clears

The quartet remains the only verified clear. A follow-up pass exercised all 14 other rosters from their saved routes. Stern/Dora/Goah advanced with all three intact to the intermediate post-boss ledge (`tri-mid-32-8-10`, frame 161544; scroll 473). The successful inputs from `pit-ready-123` were `32:16 15:64 7:82 27:80 85:0`, then `4:64 7:82 29:80 80:0`. Then hold Right on all three for 47 frames, adding Jump on Stern for frames 9–15 and on Dora/Goah for frames 11–17; wait 80 frames. The far-side attempts did not preserve the full trio. Running jumps advanced Stern/Trix, Dora/Goah, Stern/Goah/Trix, and Dora/Goah/Trix farther up the ship stairs, but did not get them off the ship in this pass. No new clear is counted.

### Second verified Stage 4 clear: Stern, Dora, and Goah

All three survived through the [Stage 4 exit](evidence/scene4-stern-dora-goah-exit.png) and the [Scene 5 title](evidence/scene5-title-after-stern-dora-goah.png) with practice locks. From `tri-mid-32-8-10`, hold Down+Right for 8 frames, then Right through frame 52, pulsing Jump for six frames starting at frames 27 (Stern), 15 (Dora), and 18 (Goah), followed by 68 neutral frames. Then wait 8 frames and hold Right through frame 52 of the next segment, pulsing Jump for six frames starting at frames 21 (Stern), 23 (Dora), and 9 (Goah), followed by 68 neutral frames. These two jumps landed the full trio beyond the pit. Continue `24:32 260:64 75:80 85:64`. Target `9a5fc 79426 7c275 72880 7ee5d 8a4e1 8bdc1 8be1f` with native-lane aim, default reach, and only those targets. At frame 166259 switch to `8168f 7ee5d 8a4e1 8bdc1` with those same settings for 5,200 frames; then wait 800 neutral frames for the title at 172259. Stage 4 tally: **2 of 15 verified clears**.

The Stern/Trix and Dora/Goah/Trix ship replays also exposed a shared native transition fault. Added the ROM-installed callbacks `7016f`, `702e4`, `704d1` and verified the six-entry `70188` jump table. Both original routes pass their previous stops and now reach the indirect control flow at `70677`; neither has cleared Stage 4.

### Third verified Stage 4 clear: Goah solo

Goah crossed the cliff via the pillar, survived the inner-castle pits, and defeated the lower-hall boss with practice locks. See the [solo exit at frame 264939](evidence/scene4-goah-exit.png) and [Scene 5 title at frame 265104](evidence/scene5-title-after-goah.png). The replay stopped on the known Scene 5 startup jump at frame 265113; no Scene 5 gameplay is claimed. Stage 4 tally: **3 of 15 verified clears**.

Key route checkpoints: `goah-edge-12-15` → `goah-pillar-64-45` → `goah-far-64-45-18` → `goah-ledge` → `goah-inner` → `goah-inner-go` → `goah-boss` → `goah-pit-24-20` → `goah-pit2-24-0` → `goah-pit3-24-47` → `goah-pit4-24-3` → `goah-pit-magic-24` → `goah-wall-24-25` → `goah-last-10-64` → `goah-lower` → `goah-finish` → `goah-hall-64` → `goah-final-32`. Finish with pulsed ground Attack and Right (`--policy forward --direction 64 --action 1`).

Stern/Trix and Dora/Goah/Trix replays now pass `70677` (ROM spawn-table dispatch), `70575` (deferred byte comparison), `69b25` (four-state exit table), and `68a55` (additional ROM callback records). They are now blocked by object callback `6a8e8`; neither is counted as cleared.

The next native build resolves `6a8e8`, `67f0b`, `70f90` (including its four-state table at `70fa9`), `71142`, and `711d9`. Stern/Trix and Dora/Goah/Trix now advance beyond the scroll-400 ship encounter, but both lose party members after the transition. Stern/Trix eventually returns to the main title, not the Scene 5 title. Dora/Goah advanced to ship scroll 290 with both actors present after targeting the `7ee5d` guards; Stern/Goah/Trix reached scroll 144 with all three present. Solo Trix cleared the first bridge wave and reached the second wave (`trix-bridge-center-18`, frame 296847). None of these runs adds a verified clear. Native tests: 4/4 passed.

For versioned recovery saves and load instructions, see the [native checkpoint index](../playtest-checkpoints/README.md).

### Fourth verified Stage 4 clear: Dora solo

Dora survived the ship interior, cleared the skeleton room, and finished the outer-deck boss and remaining wave with health and magic practice locks. The [Stage 4 exit at frame 293399](evidence/scene4-dora-exit.png) shows Dora alive, and the [Scene 5 title at frame 293934](evidence/scene5-title-after-dora.png) confirms the transition. The longer replay stops at the known Scene 5 startup instruction `0x102b04` (mode `0x94`) on frame 293937; no Scene 5 gameplay is claimed. **Stage 4: 4 of 15 verified clears; 11 remaining.**

Resume the tracked [final-wave save](../playtest-checkpoints/solo/dora/stage4-final-wave.state) with `GA2_STATE_ALL_OBJECTS=1`, one player, `--policy aim-live --native-lane --only-targets --reach 16 --frames 1048 --stride 8`, and repeated `--target` options for `8168f 7ee5d 7c275 79426 72880 7660e 8a4e1`. The [exact input log](../playtest-checkpoints/solo/dora/stage4-final-wave-inputs.txt) and [title save](../playtest-checkpoints/solo/dora/scene5-title.state) are tracked alongside it.

### Fifth verified Stage 4 clear: Trix solo

Trix survived the ship transition pit, cleared the skeleton room, and finished the outer-deck fight with health and magic practice locks. Trix is alive at the [Stage 4 exit, frame 372639](evidence/scene4-trix-exit.png); the [Scene 5 title at frame 373400](evidence/scene5-title-after-trix.png) confirms the clear. The longer replay stops at the known `0x102b04` Scene 5 startup instruction on frame 373402. **Stage 4: 5 of 15 verified clears; 10 remaining.**

The [exit save](../playtest-checkpoints/solo/trix/stage4-exit.state), [761-frame input log](../playtest-checkpoints/solo/trix/stage4-exit-inputs.txt), and [title save](../playtest-checkpoints/solo/trix/scene5-title.state) are committed together. The probe used the same target list and reach as Dora's finishing replay, with `GA2_STATE_ALL_OBJECTS=1`.

### Goah/Trix festival blocker

From the pair's `festival-guards.state` (155972), retreating Left, Down+Left, or Up+Left for 65 frames, holding Magic for 200 frames, and retargeting the live `7937d` enemy did not move the camera beyond scroll 152. Ground-only aimed attacks (`--aim-attack 1`) and split-lane follow-ups also retained both actors without advancing. The original festival save remains the recovery point. No Stage 4 clear is counted.

### Sixth verified Stage 4 clear: Goah/Trix

Both heroes are visible at the [Stage 4 exit, frame 280223](evidence/scene4-goah-trix-exit.png), followed by the [Scene 5 title at frame 280704](evidence/scene5-title-after-goah-trix.png). This run used health and magic practice locks and an earlier Trix Start rejoin. The known `0x102b04` startup stop occurred at frame 280710; Scene 5 gameplay was not verified. **Stage 4 tally: 6/15 overall, 1/6 pairs.**

From `pairs/34/stage4-ship-interior.state`, use physical pads `3,4`, `GA2_STATE_ALL_OBJECTS=1`, and chain: forward direction 96/action 3 for 900 frames; native-lane `aim-live` targeting `79426 72880 8168f 7ee5d 7c275 8424c 8a4e1` (reach 18, 4200 frames); forward direction 96/action 2 for 850 frames. From the resulting skeleton room use native-lane `aim-live --only-targets` with `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`, reach 12 for 9000 frames. Then use `--segment 481:0` to reach the title. Saves and the final fight input log are indexed under `playtest-checkpoints/pairs/34/`.

### Seventh verified Stage 4 clear: Dora/Goah

Dora and Goah survived to the [Stage 4 exit at frame 279666](evidence/scene4-dora-goah-exit.png), then reached the [Scene 5 title at frame 280116](evidence/scene5-title-after-dora-goah.png). The route used health/magic practice locks and earlier arcade Start rejoins. The native guest hit the known `0x102b04` startup stop at frame 280124, after showing the title. **Stage 4: 7/15 rosters, 2/6 pairs verified.**

From `pairs/23/stage4-skeleton-room.state`, replay with two players, physical pads `2,3`, `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. A 9001-frame run ends on the title; the exact inputs and both saves are in the checkpoints directory.

### Eighth verified Stage 4 clear: Stern/Goah

Both heroes are alive at the [exit at frame 391209](evidence/scene4-stern-goah-exit.png), followed by the [Scene 5 title at frame 391746](evidence/scene5-title-after-stern-goah.png). The route used health/magic practice locks and arcade Start rejoins, including Goah's rejoin inside the ship. The known startup stop occurred on frame 391747. **Stage 4: 8/15 rosters, 3/6 pairs verified.**

From `pairs/13/stage4-final-wave.state`, replay 5538 frames on physical pads `1,3` with `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12`, and targets `8168f 7ee5d 8a4e1 79426 72880 7660e`. The exact inputs and exit/title saves are indexed alongside the final-wave save.

### Ninth verified Stage 4 clear: Stern/Trix

Both heroes are alive at the [exit, frame 307510](evidence/scene4-stern-trix-exit.png). The [Scene 5 title appears at frame 308007](evidence/scene5-title-after-stern-trix.png), one frame before the known `0x102b04` startup stop. Health and magic practice locks and earlier arcade Start rejoins for both heroes were used. **Stage 4: 9/15 rosters, 4/6 pairs verified.**

From `pairs/14/stage4-skeleton-room.state` use two players, physical pads `1,4`, `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12 --frames 10098`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. The exact finishing inputs and exit/title saves are indexed with the skeleton-room save.

### Tenth verified Stage 4 clear: Dora/Trix

Both heroes survived to the [exit at frame 266789](evidence/scene4-dora-trix-exit.png) and reached the [Scene 5 title at frame 267268](evidence/scene5-title-after-dora-trix.png). Health/magic practice locks and a Dora Start rejoin were used. The known `0x102b04` startup stop occurred at frame 267269. **Stage 4: 10/15 rosters, 5/6 pairs verified.**

From `pairs/24/stage4-skeleton-room.state`, run two players on pads `2,4` with `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12 --frames 8379`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. The exact finishing inputs are saved with the checkpoints.

### Stern/Dora forest approach follow-up

From `pairs/12/forest-approach.state` (132650), the paired stair sequence `4:66 70:64 6:0 2:64 2:0 8:96 6:98 56:96 40:0` left both heroes on the near side at scroll 319. A 2300-frame Down+Right jump approach followed by 9500 frames of native-lane aim at `804de 79426 803d3 72880 7ee5d` (reach 18, only those targets) still showed GO Right at scroll 319. Moving down and sweeping the lower lane brought both farther right on screen, but did not advance the camera or cross the gap. Keep the existing forest-approach save; no Stage 4 clear was verified.

### Eleventh verified Stage 4 clear: Stern/Dora

Both heroes survived to the [Stage 4 exit at frame 251521](evidence/scene4-stern-dora-exit.png) and reached the [Scene 5 title at frame 252030](evidence/scene5-title-after-stern-dora.png). The run used health and magic practice locks and earlier arcade Start rejoins. The known startup stop occurred at `0x102b04` on frame 252031. **Stage 4: 11/15 rosters, all 6/6 pairs verified.**

From `pairs/12/stage4-skeleton-room.state`, use two players on pads `1,2`, `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12 --frames 8509`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. The saves and exact inputs are indexed with the other checkpoints.

### Twelfth verified Stage 4 clear: solo Stern

Stern was alive at the [Stage 4 exit](evidence/scene4-stern-exit.png) at frame 304087 and reached the [Scene 5 title](evidence/scene5-title-after-stern.png) at frame 304577, using health and magic practice locks. The replay stopped one frame later at the known `0x102b04` startup instruction (mode `0x94`). **12/15 rosters verified, including all solos and pairs.**

From the solo interior-guard save, use `GA2_STATE_ALL_OBJECTS=1` and native-lane `aim-live` with `--only-targets`, targets `74775 71487 72880 79426`, reach 10, for 12500 frames. Follow with `forward`, direction 80, action 3, for 1400 frames. Use the finishing policy below with targets `74775 71487` appended for 13000 frames, then `forward`, direction 64, action 2, for 1800 frames to reach the skeleton-room checkpoint.

From the skeleton-room checkpoint, use one player on pad 1, `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. Replay 10400 frames for the exit or 10890 for the title.

### Thirteenth verified Stage 4 clear: Stern/Dora/Trix

All three heroes and their HUDs are visible at the [Stage 4 exit](evidence/scene4-stern-dora-trix-exit.png), frame 380148. The native replay reached the [Scene 5 title](evidence/scene5-title-after-stern-dora-trix.png), frame 380691, before stopping at `0x102b04` (mode `0x94`) on frame 380692. Health and magic practice locks and arcade Start rejoins were used. **13/15 verified clears**; Stern/Goah/Trix and Dora/Goah/Trix remain.

From `trios/124/stage4-interior-far-bank.state`, run `forward` direction 80/action 3 for 1800 frames. Then use full-object native-lane `aim-live --only-targets --reach 12`, targeting `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1 74775 71487` for 14500 frames. Run `forward` direction 80/action 2 for 2600 frames to reach the final approach.

From `trios/124/stage4-final-approach.state`, use `GA2_STATE_ALL_OBJECTS=1`, three players on pads `1,2,4`, and `--policy aim-live --native-lane --only-targets --reach 12` targeting `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. Replay 7750 frames for the exit or 8293 for the title.

### Fourteenth verified Stage 4 clear: Stern/Goah/Trix

All three heroes survived to the [Stage 4 exit](evidence/scene4-stern-goah-trix-exit.png), frame 344353. The native replay reached the [Scene 5 title](evidence/scene5-title-after-stern-goah-trix.png), frame 344883, then hit the known `0x102b04` stop (mode `0x94`) at frame 344884. Health and magic practice locks were active; Stern and Trix used arcade Start rejoins in the ship interior. **14/15 verified clears; only Dora/Goah/Trix remains.**

From `trios/134/stage4-final-approach.state`, use `GA2_STATE_ALL_OBJECTS=1`, three players on physical pads `1,3,4`, `--policy aim-live --native-lane --only-targets --reach 12`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1`. Replay 7950 frames for the exit or 8480 for the title.

### Fifteenth verified Stage 4 clear: Dora/Goah/Trix

The native replay shows all three named heroes alive at the [Stage 4 exit](evidence/scene4-dora-goah-trix-exit.png), frame 246762, and the [Scene 5 title](evidence/scene5-title-after-dora-goah-trix.png), frame 247212. The run used health and magic practice locks and arcade Start rejoins, including Goah's late interior rejoin. Attempts that selected Stern on a continue or reached the exit without Goah were rejected. The known Scene 5 startup stop occurred at frame 247246 (`0x102b04`, mode `0x94`). **All 15 rosters now have verified native Stage 4 clears. Scene 5 gameplay and a full-game clear are not verified.**

Replay with three players on physical pads `2,3,4`. From `trios/234/stage4-late-interior.state`, repeat `--segment 8:98,256,98 --segment 16:97,0,97` 90 times to reach `stage4-final-approach.state`. From there, use `GA2_STATE_ALL_OBJECTS=1`, `--policy aim-live --native-lane --only-targets --reach 12`, and targets `8168f 7c275 79426 8424c 72880 7660e 7ee5d 8a4e1 829b8`. Run 9001 frames for the exit or 9451 for the title. The checkpoint index links the exact input logs for both legs.

### Full-game quartet verification attempt

A fresh boot replay with Stern, Dora, Goah, and Trix reached the [opening forest at frame 56000](evidence/quartet-full-run-opening.png) with all four HUDs, using health and magic practice locks. The earlier quartet clear verifies Stage 4 only.

To isolate the shared Scene 5 blocker without conflating separate runs, replayed the existing Dora/Goah/Trix title checkpoint independently. The runtime now lifts the RAM-installed transition jump at `0x102b04`, the initial Scene 5 script handlers, an indexed halfword comparison, and the observed next stage-state callback. The same checkpoint advanced beyond the old stop at frame 247246 and reached a new untranslated object callback (`0x132945 → 0x0723c2`) at frame 247406. This is a startup smoke test, not a quartet Scene 5 verification or a full-game clear.

### Scene 5 native progression (no clear yet)

The Scene 5 callback, script-table, and operand changes let Dora/Goah/Trix progress from the saved Scene 5 title through the [storage hall](evidence/scene5-dora-goah-trix-storage.png), the green armored encounter, and into an outdoor arena. All three named HUDs appear in the arena at frame 316586. A replay stopped at the arena callback `0x132945 → 0x090408` on frame 316591; the target is now listed for the next replay. The checkpoint index links the durable route and replay inputs. No next-stage title or ending has been verified.

### First verified native Stage 5 clear: Dora/Goah/Trix

Dora, Goah, and Trix retain their named HUDs at the [ship exit](evidence/scene5-dora-goah-trix-exit.png) on frame 341286, after the ship boss's final defeat. The same replay reaches the [Fin screen](evidence/scene5-dora-goah-trix-fin.png) on frame 343386. The scripted cinematic includes Stern, so roster verification uses the live exit, not the cinematic cast. Health and magic practice locks were active; the earlier Stage 4 route used Start rejoins. **Stage 5: 1/15 verified.** The longer replay stops after Fin at `0x132945 → 0x06ae3b` on frame 343413; the post-ending loop is not verified.

From `scene5-final-approach.state`, use player count 3 on pads `2,3,4`, and repeat `--segment 4:4 --segment 12:0` for 3101 frames (193 cycles plus `13:4`). The exit is 1001 frames from the same checkpoint. See the checkpoint index for the exact logs.

### Three more verified native Stage 5 clears

Health and magic practice locks were active. The incoming Stage 4 co-op routes used Start rejoins; no new Start rejoins were used in these Stage 5 replays. Live ship HUDs establish the roster, not the scripted ending cast.

| Roster | Arena checkpoint frame | Live exit | Fin |
| --- | ---: | --- | --- |
| Stern/Dora/Trix | 455191 | [465512](evidence/scene5-stern-dora-trix-exit.png) | [467872](evidence/scene5-stern-dora-trix-fin.png) |
| Stern/Dora | 326530 | [337651](evidence/scene5-stern-dora-exit.png) | [339571](evidence/scene5-stern-dora-fin.png) |
| Stern | 379077 | [389518](evidence/scene5-stern-exit.png) | [391878](evidence/scene5-stern-fin.png) |

The recompiler now admits the observed `R8 = -3` attack-table entry at `0x105357`, guarded by the ROM branch opcode. To reproduce the finishing leg, load the roster's `scene5-arena.state` and feed `scene5-finish-inputs.txt` to the native executable in `--play-stream` mode using the same EEPROM. The known post-Fin callback stop remains. **Stage 5: 4/15 verified.**

### Stage 5: seven verified clears

Three additional native replays reached Fin with these named HUDs visible at the live ship exit. Health and magic practice locks were active; no new Start rejoins were used in the Stage 5 replays.

| Roster | Arena checkpoint frame | Live exit | Fin |
| --- | ---: | --- | --- |
| Stern/Trix | 382507 | [393628](evidence/scene5-stern-trix-exit.png) | [395548](evidence/scene5-stern-trix-fin.png) |
| Dora/Goah | 354616 | [365617](evidence/scene5-dora-goah-exit.png) | [367657](evidence/scene5-dora-goah-fin.png) |
| Stern/Goah/Trix | 443876 | [455357](evidence/scene5-stern-goah-trix-exit.png) | [457517](evidence/scene5-stern-goah-trix-fin.png) |

Stern/Goah/Trix escaped the burning storage hall by switching to forward movement without attacks before returning to aimed combat. The known post-Fin callback stop remains. **Stage 5: 7/15 verified.**

### Stage 5: nine verified clears

Stern/Goah and Dora/Trix both reached Fin natively with health and magic practice locks and no new Stage 5 Start rejoins. Dora/Trix switched from stationary magic to forward movement after the ship fight, which advanced the exit.

| Roster | Arena checkpoint frame | Live exit | Fin |
| --- | ---: | --- | --- |
| Stern/Goah | 466246 | [478087](evidence/scene5-stern-goah-exit.png) | [480247](evidence/scene5-stern-goah-fin.png) |
| Dora/Trix | 341768 | [357888](evidence/scene5-dora-trix-exit.png) | [361089](evidence/scene5-dora-trix-fin.png) |

### Stage 5: all six pairs verified

Goah/Trix reached the outdoor arena at frame 450544. The [live ship frame 466664](evidence/scene5-goah-trix-exit.png) shows the Goah and Trix HUDs. Aimed attacks on the remaining airborne boss, rather than walking right, advanced the ending to [Fin at frame 473589](evidence/scene5-goah-trix-fin.png); the native Fin save is at 473590. Health and magic practice locks were active; no new Start rejoin was used during Stage 5. **Stage 5: 10/15 rosters, 6/6 pairs verified.**

Dora and Trix solo Stage 5 titles remap each hero to the first input port. Right and combat on port 1 advance the named solo hero, rather than steering an empty port 2 or 4. Neither solo clear is counted yet.

### Stage 5: solo Dora verified

Dora was the only named hero on the [live ship HUD at frame 377951](evidence/scene5-dora-exit.png), and reached [Fin at frame 380071](evidence/scene5-dora-fin.png). The exact finishing replay starts at the arena on frame 367990 and uses health and magic practice locks. The Stage 5 transition moved solo Dora's controls to port 1. **Stage 5: 11/15 verified.**

### Stage 5: solo Trix verified

From the arena at frame 506956, Trix reached the [live ship exit at 525157](evidence/scene5-trix-exit.png) and [Fin at 528277](evidence/scene5-trix-fin.png). Trix was the only named hero on the ship HUD. Health and magic practice locks were active, and the solo hero used port 1 after the Stage 5 transition. **Stage 5: 12/15 verified.**

### Stage 5: all four trios verified

Stern/Dora/Goah joined at the Scene 5 opening via the preserved arcade Start and confirmation inputs; the starting title was from the prior Stern/Dora route. From the arena at frame 357640, the trio reached the [live ship exit at 380001](evidence/scene5-stern-dora-goah-exit.png) and [Fin at 383641](evidence/scene5-stern-dora-goah-fin.png). All three named HUDs appear on the ship. Health and magic practice locks were active. **Stage 5: 13/15, including all 4/4 trios.** This join-based Stage 5 replay is not an entire-game run of the trio.

### Quartet Stage 5 progress (not a clear)

The quartet entered Scene 5 after Goah joined the Stern/Dora/Trix title using the arcade controls. All four named HUDs remain present in the [storage encounter at frame 562301](evidence/scene5-quartet-storage.png). Pulsed jumping and forward movement got the three left-side heroes through the barrel obstruction to Goah, but the storage encounter remains unresolved. The checkpoint index links the complete input sequence from the opening. Health and magic practice locks were active. This is neither a Stage 5 clear nor proof of an entire four-player run.

The stored trio opening-to-arena and quartet opening-to-storage input streams were replayed from their saved opening states; both reproduced their destination native checkpoint byte-for-byte. This validates the saved routes, not the quartet clear.

### Quartet Stage 5 clear

A replay branched earlier in the storage hall: forward movement with pulsed Jump cleared the barrels before the object slots became crowded. The quartet reached the arena at frame 445301, the [ship exit with all four named HUDs at 473442](evidence/scene5-quartet-exit.png), and Fin at frame 477540; [Fin was rendered one frame after reloading that save](evidence/scene5-quartet-fin.png). Health and magic practice locks were active. Goah joined the Stern/Dora/Trix Scene 5 title via native arcade controls. The clear and its exact route are preserved; it does **not** verify an entire four-player game run. **Stage 5: 14/15 verified; solo Goah remains.**

Solo Goah recovery: an alternate targeted fight from the Stage 4 ship-interior save reached the [deck guard at frame 281756](evidence/scene4-goah-deck-guard.png) with the Goah HUD and practice locks. The checkpoint index has the exact 34500-frame replay; the remaining guard wave and Stage 5 title are not verified on this recovery route. A later probe that joined Trix is explicitly rejected as solo evidence.

The successful quartet opening-to-arena and arena-to-Fin inputs were independently replayed and reproduced both native checkpoints byte-for-byte.

### Solo Goah Stage 5 opening (not a clear)

From solo Dora's Scene 5 title, idle with the health lock off until the Continue countdown, then insert a coin, press Start, select Goah with Down and confirm. The [live opening at frame 295743](evidence/scene5-goah-solo-opening.png) shows Goah as the sole named hero. Magic lock remained active, and both locks were enabled after the Continue. The checkpoint and exact inputs are indexed. This character-switch route does not establish a continuous solo-Goah run from Stage 4; a Stage 5 ending remains to be verified.

### Stage 5 completion matrix

**All 15 nonempty rosters reached the native Fin screen.** Roster identity is taken from the live ship HUD, not the fixed cinematic cast. All Stage 5 clears used health and magic practice locks for the active clearing roster; earlier routes include arcade rejoins as documented above.

| Roster | Live ship evidence | Fin evidence |
| --- | --- | --- |
| Stern | [ship](evidence/scene5-stern-exit.png) | [Fin](evidence/scene5-stern-fin.png) |
| Dora | [ship](evidence/scene5-dora-exit.png) | [Fin](evidence/scene5-dora-fin.png) |
| Goah | [ship](evidence/scene5-goah-exit.png) | [Fin](evidence/scene5-goah-fin.png) |
| Trix | [ship](evidence/scene5-trix-exit.png) | [Fin](evidence/scene5-trix-fin.png) |
| Stern/Dora | [ship](evidence/scene5-stern-dora-exit.png) | [Fin](evidence/scene5-stern-dora-fin.png) |
| Stern/Goah | [ship](evidence/scene5-stern-goah-exit.png) | [Fin](evidence/scene5-stern-goah-fin.png) |
| Stern/Trix | [ship](evidence/scene5-stern-trix-exit.png) | [Fin](evidence/scene5-stern-trix-fin.png) |
| Dora/Goah | [ship](evidence/scene5-dora-goah-exit.png) | [Fin](evidence/scene5-dora-goah-fin.png) |
| Dora/Trix | [ship](evidence/scene5-dora-trix-exit.png) | [Fin](evidence/scene5-dora-trix-fin.png) |
| Goah/Trix | [ship](evidence/scene5-goah-trix-exit.png) | [Fin](evidence/scene5-goah-trix-fin.png) |
| Stern/Dora/Goah | [ship](evidence/scene5-stern-dora-goah-exit.png) | [Fin](evidence/scene5-stern-dora-goah-fin.png) |
| Stern/Dora/Trix | [ship](evidence/scene5-stern-dora-trix-exit.png) | [Fin](evidence/scene5-stern-dora-trix-fin.png) |
| Stern/Goah/Trix | [ship](evidence/scene5-stern-goah-trix-exit.png) | [Fin](evidence/scene5-stern-goah-trix-fin.png) |
| Dora/Goah/Trix | [ship](evidence/scene5-dora-goah-trix-exit.png) | [Fin](evidence/scene5-dora-goah-trix-fin.png) |
| Quartet | [ship](evidence/scene5-quartet-exit.png) | [Fin](evidence/scene5-quartet-fin.png) |

The last clear, solo Goah, used a native Continue at the Scene 5 opening: from Dora's title, Dora was left idle with **health lock off** until her Continue prompt, a coin was inserted, Start was pressed, and Goah was selected and confirmed. Magic lock remained on; Goah's Stage 5 run then used both health and magic locks. The [Goah-only HUD at frame 421004](evidence/scene5-goah-exit.png) precedes [Fin at 423084](evidence/scene5-goah-fin.png). The exact Continue, opening-to-ship, and ship-to-Fin inputs and states are saved under `solo/goah`; each leg was independently replayed to an identical native checkpoint. Goah's clear does not establish a continuous solo-Goah run from Stage 4.

Stern/Dora/Goah and the quartet in this matrix used opening arcade joins from smaller-roster Scene 5 titles. The **matrix's** quartet clear therefore does not by itself verify a continuous four-player run from boot. A separate later practice-locked boot-to-Fin quartet replay is documented in the [continuous quartet report](reference-and-quartet.md#continuous-quartet-post-boss-to-fin); it has no later Start joins but is not verified deathless or no-lock. That historical replay stopped at `0x132945 → 0x06ae3b`; later follow-up lifted the post-Fin callback chain and reached title/attract on one native quartet replay. See the [follow-up](jump-callback-troubleshooting.md#post-fin-dispatch) for scope and limitations.
