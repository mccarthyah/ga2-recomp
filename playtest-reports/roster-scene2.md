# Solo roster follow-up toward Stern's Scene 4 checkpoint

Use the World ROM, the same EEPROM used by the Stern probes, and both practice locks. These are controlled input probes, not arcade-parity or multiplayer clears. Screenshots, not scroll numbers alone, identify the encounter; the camera counter changes across transitions.

```sh
python3 tools/probe_roster_progress.py "$EEPROM" dora --exe build/native/ga2_boot
python3 tools/probe_roster_progress.py "$EEPROM" dora --exe build/native/ga2_boot --follow-up
```

Repeat for `goah` and `trix`. For Trix, also run with `--trix-gate`: steering relative to the surviving fork enemy succeeded where simply turning left and casting Magic did not. The replay subsequently enters the mushroom area. Probe snapshots and final PNGs are saved under `build/roster-progress`.

Additional checkpoints can be reproduced by running `probe_scene2.py "$EEPROM" --exe build/native/ga2_boot --village <input.state>` with the mode and frame count below. To save the output state set `GA2_SAVE_AFTER` to the absolute frame and `GA2_SAVE_STATE` to the output path. Use a distinct `--output` folder for each run.

| Fighter | Starting snapshot | Probe | Frames | End frame | Result |
| --- | --- | --- | ---: | ---: | --- |
| Dora | `dora-follow-up` | `--village-wall-cross` | 7000 | 84461 | Past the mushrooms, into the burning settlement with catapults |
| Dora | Previous row | `--village-hold` | 7000 | 91461 | Still in the settlement |
| Goah | `goah-follow-up` | `--village-hold` | 7000 | 87461 | Repeated GO Right in the burning settlement |
| Goah | Previous row | default | 6000 | 93461 | Further into the catapult encounter |
| Goah | Previous row | `--village-hold` | 7000 | 100461 | Camera advanced from 137 to 233; GO Right still visible |
| Trix | `trix-gate` | `--mushroom-jump` | 7000 | 130801 | Camera reached 480, then stopped at 432; no verified mushroom exit yet |

None of these runs reached Stern's playable Scene 4 checkpoint. They cover the Right branch only; no alternate-character Up branch clear is claimed.

## Forest gap: checkpoint comparison, not a scroll target

Follow-up runs moved Trix past the mushrooms into the burning village and moved Dora and Goah across the stone wall into the forest. Dora's position-guided attacks cleared the nearby tree enemies (`dora-tree-3-30.state`); the existing `--village-wall` lane sweep from there reached the GO Right ledge (`dora-ledge-village-wall.state`). The ledge is not an exit marker by itself.

To isolate the crossing, sample every frame from the same snapshot with walking as a control and one four-frame Jump press as the experimental input. Only the player input changes:

```sh
p=build/roster-progress/dora-ledge-village-wall.state
python3 tools/trace_checkpoint.py "$EEPROM" "$p" 150:64 --exe build/native/ga2_boot --output build/dora-walk-control
python3 tools/trace_checkpoint.py "$EEPROM" "$p" 4:66 146:64 --exe build/native/ga2_boot --output build/dora-jump-control
```

At relative frame 149, walking held scroll 335 and screen y 145. Jumping reached scroll 455 but screen y 541: a fall, not a landing. A second Jump at frames 84, 94, or 104 still left Dora absent from the platform at frame 219. Longer attempts can return to the attract sequence; those are failures, not transitions. The original Stern crossing replay also shows a fall (screen y 355 at frame 680) before later active play. A route that survives or recovers that fall must not be used as a clean-jump timing reference.

Track a visible foothold and continued player control on the far side before declaring a crossing. The next useful reference is a known-good jump captured from the same ledge with no fall, rather than a longer rightward pulse train.

### Verified running jump

From Dora's ledge checkpoint, a short jump gets onto the upper lip. A Right double tap followed by a separate Jump (rather than pressing Right and Jump together on the second tap) enters actor state 25. In the successful replay, Dora lands (state 1, screen y 97 at relative frame 160) and walks right on the far platform. Starting the double tap ten frames earlier or later did not land.

```sh
p=build/roster-progress
python3 tools/trace_checkpoint.py "$EEPROM" "$p/dora-ledge-village-wall.state" \
  4:66 51:64 6:0 2:64 2:0 8:64 6:66 141:64 \
  --exe build/native/ga2_boot --output "$p/dora-crossing" --save-state "$p/dora-far.state"
```

The 220-frame trace ends with Dora visibly on the far side. A separate 7,200-frame `--village-hold` continuation reaches active combat in the next settlement and saves `dora-far-combat.state` at frame 123481. This is not a Scene 4 clear; Goah and Trix have not replayed the running jump yet.

### Dora exits the settlement

```sh
python3 tools/probe_roster_progress.py "$EEPROM" dora --exe build/native/ga2_boot \
  --dora-settlement build/roster-progress/dora-far-combat.state
```

The 14,600-frame replay uses position-guided Attack against the riders, then Magic against the shield encounter. It saves `dora-shared-field.state` at frame 138081, after the campfire/scroll sequence and in active combat in the grassy battlefield with banners. All three replay segments completed without a guest stop.

Additional targeted field probes advanced to scroll 160 and reached the catapults (`dora-field-next-3-12.state`, frame 154281), but did not enter the courtyard. An alternate Attack-only trial reached an untranslated object callback (`0x11ad08`, installed at `0x11acd8`); that variant was not fixed in this pass. No new Goah or Trix clear was tested.

### Dora advances through the banner field

The short attack replay from `dora-field-3-12.state` reproduced the `0x11ad08` callback stop. Its installer is at `0x11acd8`; its sibling `0x11afe8` is installed at `0x11af7f`. Continuing exposed two entries before the base of the `0x108871` jump table, callbacks installed in `0x064f98..0x0651dd`, and three V60 operand/condition forms. The corrected native replay completes all 3,600 inputs.

Reproduce the sequence after `--dora-settlement`, using the same EEPROM and native binary:

1. Run `probe_scene2.py` with `--village dora-shared-field.state --frames 9000` (default input) and save at frame **147081**.
2. Run `probe_roster_progress.py "$EEPROM" dora --exe build/native/ga2_boot --dora-field approach <step-1.state>`. It saves `dora-field-approach.state` at **150681**.
3. Run the same command with `--dora-field dispatch dora-field-approach.state`. It saves `dora-field-dispatch.state` at **154281**.
4. From the dispatch snapshot, use `probe_scene2.py --village <dispatch.state> --village-wall --frames 4800` and save at **159081**. The lane sweep reaches the field captain; plain Right stayed blocked.
5. Run the roster probe with `--dora-field captain <step-4.state>`. It saves `dora-field-captain.state` at **162681**. Dora defeats the captain and reaches combat at the stone marketplace entrance. Neither the courtyard boss nor Scene 4 is verified for Dora yet.

### Dora: playable Scene 4

From `build/roster-progress/dora-inner-aim-3-12.state` (frame 196281),
run `probe_scene2.py --village <checkpoint> --courtyard-boss --frames 4800`
with the same EEPROM and native ROM build. The aperture at the starting
checkpoint leads to a rope sequence, not directly to playable Scene 4.
Idle and Right alone left Dora on the rope. The courtyard-boss input policy
advanced the sequence and reproduced a missing object callback (`0x069d23`)
at indirect call `0x132945`. After lifting that entry, the same replay
showed the map (+2400), West Gate (+2700), and Dora moving and fighting
outdoors (+3000 through +4799). The final active-combat checkpoint is
`build/dora-rope-exit.state` (frame 201081); this verifies playability, not
a Scene 4 clear. Screenshots are under `build/dora-rope-exit/`.

### Goah and Trix: forest approach

These are intermediate checkpoints, not Scene 4 verification. Targeted
probes use `target_input` in `tools/probe_roster_progress.py`; the triples
below are frames, action mask, and reach, followed by hex actor handlers.

- Goah: from `goah-push-next.state` (116661), aim `(3600, 3, 30)` at
  `7ee5d`, then `--village-wall` for 4800 frames. Aim `(2400, 3, 30)` at
  `7ee5d 79426`, then `(2400, 3, 22)` at `72880 79426` to reproduce
  `build/roster-progress/goah-ledge-clear.state` (129861). GO Right was
  visible. The first wall approach pinned Goah at lane 304; backing left
  restored lane control. The running-jump attempt at lane 271 did not
  verify a landing on the far side.
- Trix: `trix-push-next.state` is actually frame 137501. Default village
  input for 1800 frames, then aim at the following encounters in order:
  `(1800, 4, 42) 72880 7660e 8424c 7c275 79426`;
  `(2400, 3, 12) 71487 7c275`; `(2400, 1, 27) 79426 7c275`;
  `(3000, 4, 34) 79426 7c275 72880 8424c 7660e`;
  `(2400, 3, 23) 92114`; `(2400, 3, 23) 92114 72880 7660e 8424c`;
  `(3000, 3, 20) 7ee5d 72880 79426 7c275 92114`.
  The rider probe exposed two omitted branch rows immediately before the
  indexed base at `0x10e793`; after lifting them it ran all 2400 frames.
  The targeted mantis probe produced GO Right. From `trix-settlement.state`,
  `100:96 8:98 110:96` with `trace_checkpoint.py` put Trix on the rocks
  (`build/trix-wall.state`), but has not confirmed entry to the forest.

### Goah and Trix: playable Scene 4 verified

Both characters landed on the far side of the forest gap, fought through the
settlement and banner field, and exited the tavern by rope. These are solo
replays with the health and magic locks, not full game clears.

Forest checkpoints and decisive inputs (`FRAMES:MASK`, via `trace_checkpoint.py`):

- Goah: after backing left and realigning, `goah-realign.state` to
  `goah-stair.state`: `4:66 70:64 6:0 2:64 2:0 8:96 6:98 122:96`.
  Follow with 1100 frames of Right, steering toward lane 265 with a
  four-unit dead zone and Attack+Jump for six of every 24 frames, to
  `goah-high.state`. The successful gap input was
  `4:66 81:64 6:0 2:64 2:0 8:64 6:66 111:64`.
- Trix: from `trix-wall.state`, `95:98 120:64` reached the forest side of
  the rocks. The tree at x339 was outside the original target window;
  extending that probe's upper bound from 336 to 368 let Trix finish it.
  From `trix-high-ledge.state`, the successful gap input was
  `4:66 70:64 6:0 2:64 2:0 8:96 6:98 65:96 6:0 2:64 2:0 8:64 6:66 140:64`.

For both characters, the settlement stall was resolved by targeting the
barrels and nearby objects (`829b8 6ce94 6cf1f 7c275`, Attack+Jump, reach 12,
2700 frames). In the courtyard, targeting chains and prisoner fixtures
(`6efa9 6ee58 6ed64` alongside `8424c 85830`, Attack, reach 18, 3500 frames)
opened the path to the armored pair. Goah's banner-field attack replay
reproduced an indexed jump stop at `0x10b94f`; lifting the two ROM branch
rows before its base allowed the same 3600-frame replay to finish.

From `build/roster-progress/{goah,trix}-inner.state`, run the village
probe with `--courtyard-boss --frames 4800`. The ending frames show the
characters in outdoor Scene 4 combat, not merely the transition:

| Character | Active checkpoint (absolute frame) | Screenshot |
| --- | --- | --- |
| Goah | `goah-scene4.state` (197740) | `build/goah-scene4/village-4799.png` |
| Trix | `trix-scene4.state` (248081) | `build/trix-scene4/village-4799.png` |

A separate 167-frame directional/combat trace from each ending checkpoint
showed continued player movement and actor state changes. Scene 4 completion
was not tested.

### Varied solo replays into Scene 4

`tools/probe_solo_variation.py` interleaves guided progression with seeded
5–20 frame bursts of directional, idle, attack, jump, and magic inputs. It
writes the exact mask stream, RGB samples, and the ending checkpoint. It
reports the first stopped frame and does not equate completion of the mask
stream with scene entry.

From `build/tavern-green.state` (Stern) and
`build/roster-progress/{dora-green,goah-tavern,trix-tavern2}.state`, run
8,300 frames each with seeds 11 and 47. Trix arrived at West Gate and needed
another 1,800 frames with `--center-gate` and the same seed. Active Scene 4
was visually verified in all eight variants: Stern on the ship, Dora and
Goah at the waterfront, and Trix beyond West Gate. These were continuations
of the existing runs, not new boot-to-Scene-4 replays.

A separate seed-29 batch used `--locks-off --exit-steering --frames 4700`
from `tavern-after-green.state` (Stern) and the roster checkpoints
`dora-inner-aim-3-12.state`, `goah-inner.state`, and `trix-inner.state`.
All four reached active combat without health and magic locks in this
segment, though some died afterward. The starting saves came from practice
runs, so this is not proof of an entirely locks-off route.

| Character | Example seed-29 RGB frame under `build/variation-<character>-29-unlocked/` |
| --- | --- |
| Stern | `205743.png` |
| Dora | `200981.png` |
| Goah | `197640.png` |
| Trix | `246642.png` |

Stern's varied inputs exercised `0x069da3`, its four-row table at `0x069db5`,
and callback `0x07008b`. The same 0x82dxx–0x830xx callback family appeared
in both Stern and Goah runs; the six ROM-installed entries are now lifted
as a batch. Goah with locks off also exercised `0x097bcd → 0x097bda` and
the 29-row table at `0x097d01`. Replaying the affected seeds completed.
The separate old 2P bridge-loss repro from `build/coop-2-jump/end.state`
now completes its 1,800-frame continuation through the continue timeout
after lifting `0x063464` and implementing its memory AND.W and
postincrement OR.W operands. This does not verify buying back in.
