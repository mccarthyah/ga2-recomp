# Couch co-op Scene 4 attempts

These were three independent runs from native boot, with health and magic
practice locks. We used the 4P cabinet setting for all three and left the
unused pads neutral. This does not verify the separate 2P or 3P cabinet
settings. RGB snapshots confirm the intended party sizes, with these joins:
Stern/Dora, Stern/Dora/Goah, and Stern/Dora/Goah/Trix.

| Party | Best verified result with the full roster | Evidence |
| --- | --- | --- |
| 2P | Cleared Scene 1, entered the Up cavern, crossed the broken bridge, and reached the ice steps with both players. | `build/coop-2-gap-48/075533.png`, `build/coop-2-ice/079933.png` |
| 3P | Cleared Scene 1 and reached the broken bridge in the Up cavern. Dora and Goah made the far side on one attempt, but Stern did not. | `build/coop-3-bridge-prepare/071020.png`, `build/coop-3-gap-25/071085.png` |
| 4P | Cleared Scene 1 and passed the boulder with all four in active combat in the lit cavern. Later bridge attempts lost players. | `build/coop-4-up/088300.png`, `build/coop-4-gap-entry/099500.png` |

No run has finished the Up route with its full party or started the outdoor
Right route. Scene 4 has not been reached in co-op. Actor slots alone are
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
