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
