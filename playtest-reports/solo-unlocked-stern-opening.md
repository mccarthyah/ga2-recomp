# Unlocked solo Stern: boot-to-opening continuation

## Status

**Not a full run or ending.** An exact single-pad native input stream from boot
reaches frame 50,248 with the Stern HUD and avatar visible in the opening's
cart area. Health and magic practice locks are **off on all 50,248 input
frames**. The sequence includes coin and Start presses; a native continue is
visibly confirmed early in the run. The 50,248-frame stream was independently
replayed from boot and produced its recorded v2 checkpoint byte-for-byte.
This does not establish that the player was alive or in control on every frame,
that all continues were successful, or that the result matches MAME/hardware.

| Frame | Observation |
| ---: | --- |
| 3,600 | [Continue countdown](evidence/solo-unlocked-stern/003600.png), prior to inserting another coin. |
| 3,610–3,617 | P1 coin is held. |
| 3,634–3,641 | P1 Start is held. |
| 3,720 | [Stern reappears](evidence/solo-unlocked-stern/003720.png); [frame 4,200](evidence/solo-unlocked-stern/004200.png) shows him in play. |
| 6,000 | [Another continue countdown](evidence/solo-unlocked-stern/006000.png); this is an intermediate recovery checkpoint. |
| 9,600 | [Stern at a ledge](evidence/solo-unlocked-stern/009600.png). Automated aiming stalled around this section. |
| 30,000 | [Stern at the ledge](evidence/solo-unlocked-stern/030000.png). A short idle, up-right jump, and up-right movement moved him across the lip. |
| 30,248 | [Stern past the lip](evidence/solo-unlocked-stern/030248.png). |
| 37,448 | [Stern and the cart encounter](evidence/solo-unlocked-stern/037448.png). |
| 50,248 | [Stern visible near the cart area](evidence/solo-unlocked-stern/050248.png), saved as the current unlocked recovery point. |

The original opening is the recorded `stern-into-screen` player input with
both practice-lock bits removed. After frame 6,000 the continuation uses a
state-based aim policy with coin/Start pulses when P1 state 26 persists;
frame 30,001 starts the manually selected ledge sequence. A further automatic
continuation began at 30,249 and used the same lock-free policy. Continued
coin/Start sequences were attempted at frames 6,001, 16,487, 23,407 and 32,583.
Those are input events; the first confirmed continue described above is the one
supported by a before/after screenshot pair. The audit counts button-held frames,
not distinct coins, lives, or successful continues.

An additional 5,000-frame Up-oriented trial from the final checkpoint did not
produce a verified continuation. By the later sampled frames the display had
returned to attract mode; do **not** count that branch as gameplay or a clear.
A new strategy is needed to advance from the retained recovery point. No Dora,
Goah, or Trix boot-to-ending run has been established by this experiment.

## Reproduce

At the time of the original experiment, the checked-out branch pointed at
`bd7c73b` and project files were untracked. GitHub fetch failed, so that audit
used the older local source rather than a verified later branch tip. Since then,
the branch was safely reconciled and the retained 50,248-frame stream was
independently replayed against `ad80c66`, matching its checkpoint with both
locks off; see the [new audit](solo-unlocked-stern-50248-restored-audit.json).
For identification of the original local build, `tools/recompile.py` SHA-256 was
`ae74adf000aee5c07c21a96a7cc8f5ec1066bc3f90e2b19c8d9225e14b0105e0` and
`src/machine.h` was
`e96c0b0f616f3cf0675805e42380084893166c022254fbdaed057019cf03afe2`.
The assembled program SHA-256 was
`871d43dff2276de15b920452c37fd87312dbe285e3d6db7c15a340593e39c2e9`.

```sh
make -j4 all prep
python3 tools/audit_solo_unlocked.py \
  --inputs playtest-checkpoints/solo/stern/unlocked-opening/inputs-to-50248.txt \
  --expected playtest-checkpoints/solo/stern/unlocked-opening/frame-50248.state
```

The audit verifies frame count, the absence of practice-lock bits, normal
per-frame acknowledgements, and exact ending checkpoint equality. It suppresses
rendering while replaying; it does not independently inspect the HUD or assert a
clear. Its input SHA-256 is
`6c4afcf69be01c44441d1a70e9dd613bf4f0902dd8270ff08f964fc3a5cd934e`;
the frame-50,248 checkpoint SHA-256 is
`77caef9691fb193c3b2317ca28fa440ce13a7a6e1728b7fb83fde7a3ee69f6fb`.
The saved frame-6,000 and frame-30,000 inputs/checkpoints are intermediate
recovery points with their own exact-prefix audit support.
