# Scene 4 onward: seven-way checkpoint matrix

This pass continued the existing Scene 4 saves for Stern, Dora, Goah, Trix,
Stern/Dora, Stern/Dora/Goah, and the full roster. These are new input
segments from checkpoints with practice locks, not fresh boot runs. Scene 4
completion, Scene 5 entry, and full clears have not been verified.

Run `tools/probe_coop_progress.py` with the verified Scene 4 save for each
party, `--policy aim-live --reach 20 --frames 4800 --stride 300`.
All seven finished this segment after installing the two adjacent mounted
combat callbacks `0x098451` and `0x0984cb`. The saved inputs and samples are
under `build/scene4-matrix-{stern,dora,goah,trix,2,3,4}/`.

- Stern used diagonal Jump to get up the ship steps, then targeted
  `8168f 97bda 984cb` to fight skeletons and the mounted skeleton. He
  continued across the deck but did not verify an exit.
- Dora and Trix passed the initial mounted encounter with that target set.
  Goah and 2P remained in that encounter, and 4P remained in the preceding
  outdoor fight. Do not treat changes in scroll alone as encounter clears.
- The 3P branch went through the palace and fought on the rising rock
  platform. At frame 148105, all three HUDs were present in active combat.
  Evidence: `build/scene4-balcony-3/148105.png` and `end.state`.

3P sequence from `build/scene4-matrix-3/end.state`:

| Segment | Frames | Probe |
| --- | ---: | --- |
| `scene4-riders-3` | 3000 | `aim-live`, reach 26, targets `8168f 97bda 984cb` |
| `scene4-palace-3` | 2700 | `aim-live`, reach 18, targets `79426 7c275 7ee5d` |
| `scene4-palace-door-3` | 2100 | `lane`, target lane 272 |
| `scene4-balcony-3` | 3400 | `aim-live`, reach 17, targets `79426 7c275` |

The 3P deterministic replays exposed more palace callbacks and branch
families, REMUB, a MOVZHW immediate-to-memory form, TSTH, and the stage
callback `0x104b7c`. After the fixes, each previously failing segment
completed. The three instruction forms have decoder regression cases.
