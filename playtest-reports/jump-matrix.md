# Jump-and-fall matrix: first native sweep

This is a **bounded first pass**, not proof that every jump or glitch is covered.
At the time of this sweep no MAME executable was available, and native save
states cannot simply be loaded into MAME. A later [MAME-derived reference bring-up](reference-and-quartet.md)
reached Scene 1 but did not reach a matched Stern Stage 4 state. **There are no
confirmed MAME discrepancies and no newly confirmed gameplay glitches in this report.** Observed falls,
off-screen actors, and ignored buttons may be normal game behavior, terrain,
enemy interference, or a defect; the reference comparison remains open.

## Scope and method

We ran **750 native trials**: five scenarios, each with 75 input cases, once
with health and magic practice locks on and once with both off. Each scenario
uses the same saved starting state for its variants. Cases contain three
movement directions (Right, Up+Right, Down+Right), eight approach durations
(0, 3, 5, 7, 10, 13, 16, 20 frames), and three jump-button holds (3, 7, 11
frames), plus one no-jump movement control per direction. The Stern scenario
uses an 85-frame carry and 65-frame neutral follow-up; the forest scenarios
use a 12-frame neutral lead-in, a 45-frame carry, and a 60-frame neutral
follow-up. Input bit masks, checkpoint frame and SHA-256, EEPROM/program/native
executable hashes, selected actor coordinates/state, and full case sequences
are recorded in the machine-readable matrices. The code samples actor telemetry
at frame 1, every 20 frames, and the final frame; the detailed files below sample
every frame. The experiment is not a randomized or exhaustive timing sweep.

All 750 trials completed their planned native frames without an untranslated
instruction/callback stop. **This does not mean all 750 jumps crossed a gap or
that there are no glitches.** Actors can have a shadow slot while falling;
shadow depth and camera scroll alone are not a reliable landing verdict. Images
and follow-up replays below are used to interpret selected outcomes, not an
automated success classifier.

| Scenario | Starting checkpoint | Practice locks on | Practice locks off |
| --- | --- | --- | --- |
| Stern: Stage 4 interior, final approach | [frame 246825](../playtest-checkpoints/jump-matrix/stern-interior-final-approach.state) | [75 cases](jump-matrices/stern-interior-locked.json) | [75 cases](jump-matrices/stern-interior-unlocked.json) |
| Dora: forest upper stair | [frame 138608](../playtest-checkpoints/solo/dora/upper-forest-stair.state) | [75 cases](jump-matrices/dora-forest-locked.json) | [75 cases](jump-matrices/dora-forest-unlocked.json) |
| Trix: forest upper ledge | [frame 180773](../playtest-checkpoints/solo/trix/upper-forest-stair.state) | [75 cases](jump-matrices/trix-forest-locked.json) | [75 cases](jump-matrices/trix-forest-unlocked.json) |
| Goah/Trix: Goah controlled, Trix neutral | [frame 101732](../playtest-checkpoints/pairs/34/forest-ledge.state) | [75 cases](jump-matrices/goah-trix-on.json) | [75 cases](jump-matrices/goah-trix-off.json) |
| Goah/Trix: synchronized inputs | Same co-op checkpoint | [75 cases](jump-matrices/goah-trix-both-on.json) | [75 cases](jump-matrices/goah-trix-both-off.json) |

For each solo scenario all 75 lock-on/off pairs have identical **sampled actor
telemetry**, not identical full machine states. In each Goah/Trix scenario,
73/75 lock-on/off pairs have identical sampled telemetry; the two no-jump
controls (`right-control`, `up-right-control`) differ at their final sample in
Goah's actor-state value (27 with locks versus 26 without). This is not enough
to diagnose a bug or establish what changed between samples. The locks themselves
are recorded in machine state, so do not interpret this as full-state equality.

## Selected observations

### Stern: a no-jump control reached the same saved state

The [final approach](evidence/jump-stern-interior-approach.png) was reconstructed
from [Stern's earlier pit save](../playtest-checkpoints/solo/stern/stage4-interior-pit.state)
using [the exact first-three-jump inputs](../playtest-checkpoints/jump-matrix/stern-interior-approach-inputs.txt).
From it the documented `5:64 7:66 85:64 65:0` baseline reproduces the existing
[far-bank state](../playtest-checkpoints/solo/stern/stage4-interior-far-bank.state)
byte-for-byte and the [final RGB](evidence/jump-stern-interior-baseline.png).

Surprisingly, the matched movement-only control `5:64 7:64 85:64 65:0` has the
**same final checkpoint SHA-256** as the baseline, and the chosen actor's
position, actor state, scroll, and shadow are identical at each of the 162
sampled frames. The jump-button window is frames 6–12, where the observed actor
state is 31 throughout. This only establishes that the input difference did
not affect this particular final state/telemetry; it does not establish whether
the original hardware should respond to that button at this moment. Nearby
enemies may affect control. See the [control](jump-matrices/stern-detail-right-control.json)
and [jump](jump-matrices/stern-detail-right-a05-j07.json) per-frame telemetry and
[exact inputs](../playtest-checkpoints/jump-matrix/stern-final/).

### Trix: timing changes the observed outcome at the forest ledge

From the saved ledge, with both locks on:

- The [no-jump control](evidence/jump-trix-right-control.png) ended with Trix's
  body at telemetry y=628 and no visible avatar in the final RGB; after 420
  neutral frames Trix was [visible back on the near ledge](evidence/jump-trix-right-control-followup.png).
- An [early jump](evidence/jump-trix-right-a05-j07.png) (12 neutral, 5 Right,
  7 Right+Jump) ended with Trix visible on the near ledge; the [neutral follow-up](evidence/jump-trix-right-a05-j07-followup.png)
  still shows that ledge. It does **not** demonstrate crossing the gap.
- A [later jump](evidence/jump-trix-right-a20-j07.png) (12 neutral, 20 Right,
  7 Right+Jump) ended with body y=535 and no visible avatar; the [follow-up](evidence/jump-trix-right-a20-j07-followup.png)
  shows Trix on the near ledge again. This is consistent with a fall/recovery,
  not proof of a defect without a reference run.

These selected probes have [exact inputs and native end/follow-up states](../playtest-checkpoints/jump-matrix/trix-forest/)
and per-frame telemetry in the `trix-detail-*` files. All screenshots must be
interpreted in context; y above 224 is not used as a universal fall detector.
The prior documented crossing recipe starts from a different, no-longer-saved
`trix-high-ledge.state`; applying it directly to this upper-stair save did not
reproduce that crossing. No success is claimed for that attempted transfer.

### Dora and Goah/Trix: confounded starts

Dora's starting frame has her on/above the stair with nearby enemies. All 75
locked cases end at camera scroll 239, and the matching unlocked cases do too;
this is not a crossing or a glitch verdict. [Example RGB](evidence/jump-dora-right-a05-j07.png).

In the Goah/Trix checkpoint Goah is above Trix, with enemies active. For the
75 locked cases, Goah's sampled position/state/scroll/shadow were the same
between the neutral-Trix and synchronized-input runs, while Trix's final
actor/shadow telemetry differed in 73 cases. This is evidence about these
specific input windows, not proof that the heroes cannot interfere. Compare
[neutral Trix](evidence/jump-goah-trix-on-right-a05-j07.png) with
[synchronized](evidence/jump-goah-trix-both-on-right-a05-j07.png). The two
lock-sensitive no-jump controls are retained [on](evidence/jump-goah-trix-on-right-control.png)
and [off](evidence/jump-goah-trix-off-right-control.png).

## Native versus browser

Six selected locked cases were independently replayed in WebAssembly and
native code: Stern baseline, Trix no-jump/early/late, Dora early jump, and Goah
co-op early jump. In each case the **complete final checkpoint and final RGB
pixels matched**, not merely screen coordinates. The same exact P1–P4 input
words and lock flags were used. This checks browser parity for these cases; it
is **not** a comparison to MAME or original hardware.

## Reproducing and expanding

Run `make prep && make test` first. For a fresh full matrix use, for example:

```sh
python tools/jump_sweep.py trix-forest --locks on --output build/trix-jump-sweep
python tools/jump_sweep.py goah-trix-both-forest --locks off --output build/both-jump-sweep
```

To reproduce a single recorded trial directly from its tracked matrix, generate
the exact four-pad input stream (its SHA-256 is verified before writing):

```sh
python tools/materialize_jump_replay.py playtest-reports/jump-matrices/trix-forest-locked.json \
  right-a20-j07 --output build/trix-late-inputs.txt
```

Alternatively rerun that case with screenshots and a native final state:

```sh
python tools/jump_sweep.py trix-forest --locks on --case right-a20-j07 \
  --jobs 1 --sample-every 1 --output build/trix-late-rerun
node tools/check_jump_web.cjs build/trix-late-rerun/matrix.json right-a20-j07
```

The WebAssembly comparison requires the local browser build (`docs/browser.md`).
A fresh output directory is mandatory so earlier evidence cannot be silently
overwritten. In the tracked matrix files, per-case `last_image` paths describe
the original generated run directory; only the explicitly linked representative
images and checkpoints are retained in Git. Exact input streams for **every**
case can be regenerated and verified from the matrix's segments and hashes.

## Outstanding reference work

The later [reference bring-up](reference-and-quartet.md) runs an older
MAME-derived core, but has not reached this Stern location. A defensible
reference test needs the same ROM revision and cabinet/settings, a MAME-native state independently reached at a
visually and semantically matching approach, and the same per-frame inputs.
The native checkpoint format is not MAME's save-state format; matching frame
numbers, health locks, RNG, or scroll alone does not establish equivalent
initial conditions. Record MAME version, ROM hashes, inputs, preconditions,
video and state observations, and classify a discrepancy only after repeatable
comparison. Untested work includes other gap checkpoints, both branches of
routes, sustained no-lock gameplay, differing character speeds/lanes, late
joins, four-player crossings, and a continuous quartet game from boot.
