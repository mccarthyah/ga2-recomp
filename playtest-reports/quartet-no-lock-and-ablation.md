# Quartet no-lock opening, lock ablation, and post-Fin follow-up

## Scope and result

The independent boot replay below reaches **frame 27320 with health and magic
practice locks off and four named HUDs**. All four pads produce differential
responses at that checkpoint. It is not a clear, nor a verified deathless
run: the screenshot samples are intermittent, and differential state changes
are not by themselves proof that a particular hero is alive or across an
obstacle. In particular, at the forest rock the party is visibly split, not
confirmed to have crossed together. MAME and native Stern Stage 4 states are
still not matched; no cross-emulator Stage 4 conclusion is claimed.

## Reproducible no-lock route

The exact four-pad segments and three reloadable checkpoints are in
[`quartet/no-lock-progress`](../playtest-checkpoints/quartet/no-lock-progress/).
They use the same ROM and EEPROM as the other native checkpoints. Concatenate
in numerical order:

| Segment | Frames | Description |
| --- | ---: | --- |
| `01-boot-to-3200.txt` | 1–3200 | First 3200 frames of the previous no-lock smoke opening. |
| `02-aim-to-14000.txt` | 3201–14000 | Per-pad live-target aim, native lanes, automatic magic disabled. |
| `03-aim-to-20000.txt` | 14001–20000 | Same style from the 14000 checkpoint. |
| `04-ledge-to-20320.txt` | 20001–20320 | Shared up/forward/jump experiment. |
| `05-combat-to-27320.txt` | 20321–27320 | Live-target aim with periodic magic enabled. |

```sh
cat playtest-checkpoints/quartet/no-lock-progress/0[1-5]-*.txt > build/no-lock-quartet.txt
python3 tools/audit_quartet_replay.py --inputs build/no-lock-quartet.txt \
  --expected playtest-checkpoints/quartet/no-lock-progress/waterfall-split-27320.state \
  --eeprom ga2-settings.bin.txt --exe build/ga2_boot
python3 tools/check_coop_controls.py ga2-settings.bin.txt \
  playtest-checkpoints/quartet/no-lock-progress/waterfall-split-27320.state \
  --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
```

The combined input SHA-256 is `3204353dcc4624853c6b5a19e4cbac3d5ec1be1d0d0496e16ba46384e193a8d9`;
the endpoint SHA-256 is `0a452e09e315322b5dfaf166d006c875d2c587e93641b7b5a6663c7ae6c5e6bd`.
An independent boot replay reproduced the endpoint, with no Start after the
initial joins and all player-associated slots present in the 24120 frames
from 3201. Both lock bits were individually checked off in every input row;
`lock_off_frames` in the [audit JSON](quartet-no-lock-progress-audit.json)
means *at least one* is off, not that both are off. Slot presence is not a
life oracle. The sampled [frame 20000](evidence/quartet-no-lock/020000.png)
shows four named HUDs and pad differential counts 213/171/213/206 of 220.
At [frame 20321](evidence/quartet-no-lock/020321.png), Dora is on the near
side of the rock; the checkpoint at 20320 has counts 219/129/219/219. At
[frame 27320](evidence/quartet-no-lock/027320.png), four named HUDs remain
and counts are 219/217/205/193. The actors remain split around the rock.

Other [sampled captures](evidence/quartet-no-lock/) are spaced hundreds or
thousands of frames apart, not a continuous HUD or survival audit. At some
checkpoints scripted effects or player-object remnants can lead to misleading
control comparisons; neither the presence of slots nor a changed position
alone establishes living, independently controlled avatars. The prior fixed
input no-lock route returned to attract by frame 16000; this alternative
changes the control policy, so the outcomes do not isolate a single cause.

## Four-way lock ablation

The [JSON results](quartet-lock-ablation.json), exact rewritten inputs and
end states in [`quartet/lock-ablation`](../playtest-checkpoints/quartet/lock-ablation/),
and [screenshots](evidence/quartet-lock-ablation/) come from the **same first
16000 frames** of the practice-locked boot route, differing only in P1 lock
bits (and the common rendering schedule). Recreate with a fresh output path:

```sh
python3 tools/quartet_lock_ablation.py --exe build/ga2_boot \
  --eeprom ga2-settings.bin.txt --output build/my-quartet-ablation --workers 4
```

| Locks | Frame 16000 HUD/image | Differential pads 1–4 / 220 |
| --- | --- | --- |
| Neither (0) | Attract gameplay; four slots first jointly absent at frame 10859 | Not meaningful as a quartet endpoint |
| Magic only (2048) | Only Trix named; other HUDs show Push Button | 219 / 165 / 22 / 219 |
| Health only (4096) | Four named HUDs | 217 / 217 / 218 / 219 |
| Both (6144) | Four named HUDs | 0 / 0 / 0 / 219 |

All four associated slots remained populated throughout the audited interval
in the three lock modes, including the magic-only case with absent HUDs. The
magic-only control counts illustrate why this differential test must not be
used alone to claim all four are alive. Zero differences can also occur during
noninteractive effects, so they do not prove a broken control. These are
policy-specific outcomes, not proof that a health lock is necessary or that
magic lock has a general causal effect. Further shorter-interval HUD and
actor checks, and other input policies, are needed.

## Post-Fin follow-up

The original post-Fin `0x132945 → 0x06ae3b` stop at frame 369613 and the
stage callback `0x101056 → 0x102858` were lifted. The next stop, an indirect
**call** at `0x061f3e`, has since been investigated and lifted from its
bounded ROM schedule; the observed resulting object-handler chain is also
lifted. From [`continuous-fin.state`](../playtest-checkpoints/quartet/continuous-fin.state),
12000 neutral-input frames now reach the title and attract sequence; an
independent replay matched the frame-381500 state. Details, provenance,
commands, and remaining limitations are in the [troubleshooting report](jump-callback-troubleshooting.md#post-fin-dispatch).
The [old 247-input stop reproduction](../playtest-checkpoints/quartet/post-fin-neutral-to-stop-inputs.txt)
and [frame-369701 capture](evidence/quartet-postfin-369701.png) remain as
historical evidence. This checks native progress, not hardware equivalence.
