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

### Cliff approach and palace follow-up

The original 3P `aim-live` continuation from the balcony lost Goah between
frames 149546 and 149666 and reached Game Over at 151105. The actor trace
still included Goah after the fall, so it is not a survival check.

The following continuation instead reaches the cliff lip at frame 150301
with all three HUDs visible and all three characters on the upper ledge.
Stern, Dora, and Goah are at screen x≈178/157/143 respectively. The cliff
crossing itself is not verified. Do not continue with a shared held Right.
With the same executable and EEPROM as the matrix, chain these runs (use
`end.state` from each output directory as the next `--load`):

| Output directory under `build/` | Starting state | Options after `--load`/`--output` |
|---|---|---|
| `cliff-safe-3` | `scene4-balcony-3/end.state` | `--policy aim-live --target 7d762 --target 8168f --target 97bda --target 984cb --target 79426 --target 7c275 --reach 32 --frames 1321` |
| `cliff-regroup-3` | `cliff-safe-3/end.state` | `--segment 30:1,1,160 --segment 75:4 --segment 40:1` |
| `cliff-fight-3` | `cliff-regroup-3/end.state` | `--policy aim-live --only-targets --target 7c275 --reach 25 --frames 490` |
| `cliff-ready-3` | `cliff-fight-3/end.state` | `--policy aim-live --only-targets --target 7c275 --reach 25 --frames 240` |

The right GO cue appeared at samples 150237 and 150262, before the lip.
The 4P mounted-fight follow-up reached the palace at frame 182580 with all
four HUDs visible (`build/scene4-palace-next-4/182580.png`). The 2P, Dora,
and Trix follow-ups also ran for 2600 frames without a native stop; that
alone does not establish a scene clear. No Scene 5 entry or full clear was
verified in this pass.

The first cliff grid held Dora and Goah neutral while testing Stern from
`cliff-ready-3/end.state`. It varied jump onset, straight/diagonal steering,
a double-tap, release timing, and a 30-frame retreat followed by a running
approach. None of the tested inputs got Stern past the gap without a fall.
Some traces returned to an ordinary screen y after exceeding 1200; those
were respawns, not landings. Keep the original three-player checkpoint.

A separate 2100-frame `--policy lane --lane 272` follow-up from each
`scene4-palace-next-{2,4,dora,trix}/end.state` completed without a native
stop. The 2P endpoint at frame 158833 visibly retains Stern and Dora at the
palace walkway with mounted enemies still present. This is not a clear.
