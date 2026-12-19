# Playtest status and recovery handoff

Start here after an interruption. This is an index and handoff, not a substitute
for the linked input streams, checkpoints, screenshots, or audit output. Update
it after each meaningful test: record the build, seed, exact inputs, checkpoint,
result, evidence location, limitations, and next action. Never describe a
checkpoint, HUD, or Fin screenshot alone as proof of survival or control.

## Important: recovery state of this workspace

The workspace was restored after an interruption with **only part of the
previous unpushed work**. Many later unlocked inputs, checkpoints, screenshots,
reports, and helper scripts are absent; the ignored `build/` directory and its
background processes also did not survive. Therefore the later results below
are a **historical record from the conversation**, not currently reproducible
from the surviving files. Do not silently claim that missing artifacts exist or
that a running process survived. Recover the missing files from an external
backup if available; otherwise regenerate and independently audit them.

The checked-out branch is `arena/f3888df2-ga2-recomp`, associated with open
PR [#2](https://github.com/mccarthyah/ga2-recomp/pull/2). The restored workspace
originally pointed to `bd7c73b` and had 1,694 untracked files. It was safely
fast-forwarded to the existing PR head `ad80c66278ef1e87269cf8dcf9c8a4056bf602ee`
without rewriting history. Beforehand, the untracked files were saved in a Git
stash and an independently verified local archive; the 20 unique newer files
were restored byte-for-byte and the handoff link reapplied. The archive under
ignored `build/` is only a temporary safety copy, not a durable backup.
The PR head contains earlier fixes and reports, **not** the missing later
unlocked playtest artifacts.

Turn-end artifacts have a best-effort size limit. A small status file alone
cannot protect large collections of local inputs/evidence from truncation.
Preserve important new artifacts in appropriately sized durable storage or on
the existing branch at milestones, then verify they are actually retrievable.
Do not assume files in `build/`, background processes, or unpushed artifacts
will survive a restore. Do not commit ROMs or generated builds solely for handoff.

## Goal and acceptance criteria

Document **unlocked boot-to-ending solo playthroughs for each hero**, allowing
normal arcade coins and continues; then comparable multiplayer coverage. Save
exact inputs, checkpoints, reproducible build/ROM/EEPROM identifiers, and visual
or other evidence. Independently replay each full stream from boot with both
health and magic practice locks disabled. Investigate reproducible blockers.
Identity, actual active control, and participation across continues need their
own evidence; lock-free deterministic state equality and an ending image alone
are not enough. Continue substantive work autonomously.

## Currently surviving, directly inspectable evidence

| Coverage | What was tested and how | Evidence / status |
| --- | --- | --- |
| Stern, unlocked opening | A 50,248-frame one-pad boot stream was replayed against the then-local build, with no practice-lock bits, per-frame acknowledgments and identical v2 checkpoint. A coin/Start continue was visually observed early. | [Stern opening report](playtest-reports/solo-unlocked-stern-opening.md); [inputs and states](playtest-checkpoints/solo/stern/unlocked-opening/). This is **not** an ending or continuous-control proof. |
| Quartet, unlocked opening | Boot replay to frame 24,680, zero lock bits, named HUD samples and separate 220-frame pad-response probes. | [Troubleshooting report](playtest-reports/continued-jump-and-reference-troubleshooting.md); [checkpoint index](playtest-checkpoints/README.md). Presence and counterfactual response do not prove survival. |
| Older solo, pair, trio, quartet routes | Numerous checkpoints, inputs, visuals, and audits; many use practice locks or begin at checkpoints. | [Checkpoint index](playtest-checkpoints/README.md), [quartet no-lock/ablation](playtest-reports/quartet-no-lock-and-ablation.md), [earlier Stage 4/5 report](playtest-reports/coop-scene4.md). Check each report's qualifications; do not count locked routes as unlocked clears. |
| Combat dispatch regressions, remote tip | Three previously stopping Dora/Goah 4,000-frame checkpoint probes were fixed and regression-covered. A 26/26 quartet stress sweep with locks off during continuation also completed; most starting checkpoints were locked. | At remote `ad80c66`, `playtest-reports/combat-dispatch-regressions.md`, `tools/check_gameplay_regressions.py`, and `tests/gameplay_regressions.json`. These are stress probes, not clear/survival/hardware proof. |
| Reference / rendering | Earlier native/MAME comparison and renderer investigations documented nonzero mismatch; no full-game hardware comparison. | [MAME opening alignment](playtest-reports/mame-opening-alignment.md) and [continued troubleshooting](playtest-reports/continued-jump-and-reference-troubleshooting.md). |

The surviving Stern 50,248 input SHA-256 is
`6c4afcf69be01c44441d1a70e9dd613bf4f0902dd8270ff08f964fc3a5cd934e`;
its state SHA-256 is
`77caef9691fb193c3b2317ca28fa440ce13a7a6e1728b7fb83fde7a3ee69f6fb`.
The prior report tested the older local source. A new independent boot replay
on isolated remote tip `ad80c66` has now also acknowledged all 50,248 frames,
matched this checkpoint, and reported zero health- and magic-lock frames;
[its result](playtest-reports/solo-unlocked-stern-50248-restored-audit.json)
records program and EEPROM hashes. This remains only an opening checkpoint.

## New restarted solo progress

All four heroes have newly recorded no-lock opening streams and matching
independent boot audits: Stern through frame 308,848, Goah gap-jump branch through its Fin checkpoint at 610,300,
Trix through 204,000, and Dora alternate branch through 246,600. These audits reproduce checkpoints;
they do not prove continuous identity, survival, control or a clear. Stern
showed a tombstone at 104,848 and a later Stern HUD/avatar. Several earlier
rejoin trials visibly switched identities and were rejected. Candidate-state
hold and player-associated RAM fields are experimental, not validated death,
identity or liveness oracles. Captures are samples. Goah has an independently
reproduced Fin checkpoint, but identity/control validation remains pending.

Latest saved exploratory continuations reach Stern 416,848 and Goah gap-jump
branch 610,300; the Goah Fin endpoint is boot-audited, whereas Stern’s later endpoint is not. Trix has a boot-audited 204,000-frame stream; Dora has a separate 246,600-frame
audited branch and a later exploratory endpoint at 306,600. Goah appeared
again after an earlier Continue screen. The [restarted solo report](playtest-reports/solo-unlocked-restarted.md)
contains hashes, routes, evidence, earlier audits and qualifications. Earlier
lost ending artifacts remain missing; these prefixes do not replace them.

## Historical later results — artifacts currently missing

The prior session reported the following before the restore. These are useful
for search/recovery and planning, but **cannot now be audited from the surviving
workspace**. Hashes identify the reported originals; a hash does not recreate
the missing stream or validate the result.

| Run | Reported result | Reported input SHA-256 | Reported state SHA-256 |
| --- | --- | --- | --- |
| Stern solo | Fin at 401,000; independent boot replay to 401,300, locks off | `fd6bd5731417f81c6df4bfdf7ef3afdc5bf0503bf46784a595a5eb921473ad89` | `b7a6d1b836a6360169dd3853aef29ce27c5772a43de1057d9e58f8a432a4f23f` |
| Trix solo | Fin at 733,980; independent boot replay, locks off | `94686b2fac4f1e25cde890b702bdc737eb5b53ab290a63dc3086d5eead5c62ab` | `8d10e5016980c3adb284efc8716ec4db1cf4699358c4c54ac1180290b4d97e13` |
| Dora solo | Fin at 667,480; independent boot replay, locks off | `6f996e501b22e6897ed582a924d34503d9c73d97154a6af8eccc87fd618eb58b` | `072aaf7ccab3a4fb4ff7ee1cc682159547c84e828075b57e4b72e62293e3cd84` |
| Goah solo | Fin at 572,300; independent boot replay, locks off | `8761e0544c5a87bd139178045a48dc56f1fe44611a102420d493231534a1bd3a` | `bc34f9758a2281dfd321b2eff96d0cf810d598e465916bff826393dff8e4e315` |
| Quartet | Fin at 564,980; independent boot replay, locks off; earlier GAME OVERs and identity swaps | `3228c95a0929642f954f2da08d0a642b2d1c26ba383b2a0da5ad0c210ab4579a` | `ca1e11c231c20a6d81ee95d9e9e804ec564d1e2fc8b805ac1cf8914f6ac9a783` |
| Pair | Fin candidate at 632,900; full boot audit was running when last observed | `efc6f4a263243562c0e1742ddd12414061147d76730eb6157aa49bd61077fa6b` | `99b339d135b358048e82703c73814c8c9314cbaf7753f673718f07ee1eb645e6` |
| Trio | Fin candidate at 646,700; full boot audit was running when last observed | `8dfa710966bb5977c7a18aa05d5f28f6136b278b37c4da989caaaa2e8f4c821b` | `10d5f4cfff934b421df37825d66edaa2ac9e849801255811b7646dd85ae37246` |

The four solo runs had only sampled HUD identity; uninterrupted identity and
control were **not established**. The multiplayer runs had interruptions or
changed HUD identities; the quartet was **not** a continuous four-player clear.
The pair/trio audit outcomes after the interruption are unknown. Earlier
reports of these results were `solo-unlocked-other-heroes.md`,
`quartet-unlocked-continues.md`, and `pair-trio-unlocked-openings.md`; those
files and the corresponding later streams are absent from this restored
workspace. The previous isolated build used program SHA-256
`871d43dff2276de15b920452c37fd87312dbe285e3d6db7c15a340593e39c2e9` and
EEPROM seed SHA-256
`c36c4ca45c5d339f533dff9cadb08176763fe93a42cd1a679ecc545f6a97aa05`.

## Rebuild and re-test safely

To rebuild the previously tested remote tip in an isolated directory:

```sh
git fetch origin refs/heads/arena/f3888df2-ga2-recomp:refs/remotes/origin/arena/f3888df2-ga2-recomp
git show origin/arena/f3888df2-ga2-recomp:playtest-reports/combat-dispatch-regressions.md
mkdir -p build/latest-source
git archive origin/arena/f3888df2-ga2-recomp | tar -xf - -C build/latest-source
make -j4 -C build/latest-source all prep
```

`build/` is disposable and must be recreated after a restore. The remote-tip
suite is `make -C build/latest-source test`; its regression and browser checks
are described in the remote combat report. A complete earlier run reported
154 Python tests and CTest 7/7; WASM CI passed at run `47736052100`. Those are
historical results for those revisions, not evidence of a new playthrough. After
reconciliation, `make -j4 test` passed: 158 Python tests, native machine and web
runtime tests, the reset check, and all three 4,000-frame combat regressions.

For the surviving Stern inputs, `tools/audit_solo_unlocked.py` validates input
format and lock bits, acknowledges every frame, and checks the saved v2 state.
The auditor now accepts `--cwd` and hashes the actual `build/program.bin`
relative to that runtime directory; its four input/path unit tests pass. The
isolated remote-tip build completed successfully. A new remote-tip boot replay
passed; its result is saved in
`playtest-reports/solo-unlocked-stern-50248-restored-audit.json`. The disposable
build must be recreated after a workspace restore:

```sh
python3 tools/audit_solo_unlocked.py --timeout 1800 \
  --exe build/latest-source/build/ga2_boot --cwd build/latest-source \
  --inputs playtest-checkpoints/solo/stern/unlocked-opening/inputs-to-50248.txt \
  --expected playtest-checkpoints/solo/stern/unlocked-opening/frame-50248.state
```

## Next actions

1. **Recover missing later artifacts** from any external backup/session if
   available; compare recovered files to the hashes above. If not available,
   regenerate the unlocked routes and boot audits from surviving checkpoints,
   saving each new input, state, audit output, and screenshot durably in small
   batches. Update this table with actual locations and verified hashes.
2. Rebuild the isolated remote tip, run targeted tests, and separately verify
   any retained prefix before extending it. Never assume the older local source
   behaves like `ad80c66`; an old ship path stopped where that tip continued.
3. Develop and validate a continuous identity/active-control oracle, including
   continue and character-selection states, rather than relying on occasional
   HUD screenshots or player-associated slot presence. Neutral selection
   timing experiments previously showed characters could still change.
4. Independently audit full solo ending streams and multiplayer candidates;
   visually inspect unknown HUDs and explicitly record GAME OVER/Continue,
   changing identities, and all qualifications. Compare against MAME/hardware
   where feasible; native reproducibility alone is not hardware equivalence.
5. Commit and push small, verified milestones to the current PR branch; confirm
   both the handoff and its referenced evidence can be retrieved from GitHub.
   Update this file whenever a result or recovery status changes.

### Chronological continuation notes

These entries describe the state at the time of each experiment; references
to running processes or pending audits may be superseded by later entries.

Stern's stalled castle scene was explored with three saved alternate trials
from 206,848. `jump-up-right` reached an exterior scene; its branch eventually
reached a sampled ship. It does not include the separate stalled 224,848
stream. Trix appears after an earlier Continue sample, and Dora likewise later
reappears, but that does not verify continuous identity or a robust rejoin.
Goah reappears after an earlier Continue sample; this is not continuous identity evidence. Latest endpoints are not boot-audited.

The checkpoint-loaded traces through Stern 230,848, Trix/Dora 150,000 and
Goah 178,000 matched their endpoints. Stern's second candidate byte briefly
read 255 three times (details in the report), so do not describe that trace as
constant or as an identity oracle. No ending is established. Full boot audits through Stern 308,848, Trix/Dora 204,000 and Goah 358,000
passed with zero health and magic lock frames. Continue longer runs, verify any successful
rejoins, and independently audit later endpoints. Multiplayer coverage remains
outstanding.

Route-specific 6,000-frame forest ledge, ship and village trials are saved
under `route-trials-dec` evidence folders. Both forest trials failed to reach
the guessed launch lane; Stern right moved the sampled scroll from 383 to 415.
The boot audits to those four checkpoints passed and are saved. The experimental `ledge-jump` policy is documented in the
solo report; its scene coordinates and candidate-state handling are unvalidated.

Stern's 290,848 `right` ship trial was promoted to a saved exploratory branch;
its full stream/state are in the opening checkpoint folder and it has not been
boot-audited. More route trials are running from earlier forest checkpoints and
Goah's village wall, plus a continuation from Stern's new branch.

Goah's saved down-right branch from 232,000 enters a marketplace by 238,000;
Stern's saved continuation reaches 308,848 on the ship. Trix/Dora one-shot
jumps from earlier checkpoints launched but did not visibly clear the ledge;
their trial branches and exact input streams are saved. These branches have not
been boot-audited; inspect ongoing replays and jump samples before conclusions.

Goah's marketplace branch has been saved through 256,000 (not yet boot-audited).
Detailed checkpoint-loaded Trix/Dora jump samples and two additional Stern ship
trials are saved. Trix is visible over the gap and absent from the view later;
this is not a proven cause or successful crossing. Additional launch-coordinate
trials and a Goah continuation were started; check their outcomes.

Goah's marketplace branch is saved through 274,000 with a castle combat sample,
not a clear. Five further Trix/Dora ledge launch-coordinate trials are saved;
none establishes crossing. The Goah continuation was saved and four long boot audits passed.

Goah's saved branch reaches 292,000 with a likely courtyard stall; route trials
are running from there. Trix/Dora diagonal jump trials are saved and did not
establish crossing. The four long boot audits to prior checkpoints passed and their JSONs are saved.


Goah's courtyard jump branch is saved at 298,000, showing combat beyond the
courtyard. Four practice-derived running-jump scripts were tried from unlocked
Trix/Dora checkpoints, but no far-side landing was established; a retry
interrupted the Trix 186,000 attempt. These are not clears or survival proof.

Goah's saved marketplace/courtyard branch reaches 316,000 in a sampled tavern;
this newer endpoint is not boot-audited. A test of the existing courtyard-boss
steering policy without practice locks is running. Stern's alternate 18,000-frame
ship jump trial is saved and remains at the ship. Neither establishes a clear.

Goah's current saved branch is 334,000 in sampled desert combat (not yet
boot-audited). Eight running-jump lead timings are saved; none establishes a
crossing. Dora's 21-frame lead endpoint is a saved exploratory checkpoint at
168,600, with more ledge trials launched from it. See the solo report.

Goah is saved through 352,000 in a sampled gold-walled interior, with a likely
stall; three route trials are running from that state. Four Dora upper-ledge
running-jump timings are saved; they ended in candidate state 26, with no
established far-side landing. Newer branches remain unaudited.

Goah's 352,000 exit trials are saved; Down+Right reached a sampled outdoor
battle and its 358,000 endpoint is retained. The final image does not clearly
show Goah, so the HUD alone does not prove survival or control. A further
continuation is running; the branch is not yet boot-audited.

Goah's 376,000 checkpoint and inputs are saved; the last sample shows Goah in
combat. A checkpoint-loaded trace to 358,000 matched and both candidate bytes
stayed 2, but those bytes are not validated as identity/liveness oracles. Full
boot audits for Stern 308,848 and Goah 358,000 were launched; inspect their
outcomes before claiming success. Neither 376,000 nor an ending is audited.


Latest saved Stern 326,848 and Goah 394,000 candidates remain in sampled ship
and rooftop scenes. Further route trials are running from both. They have not
been independently boot-audited and no ending is established.

Goah's 400,000 bridge-Up branch and Stern's 332,848 ship-Down+Right branch are
saved, together with alternative trials; both continuations are running. These
new branches are not boot-audited and do not establish a clear.


Stern 350,848 (ship interior sample) and Goah 418,000 (candidate state 26 at
cliff) are saved; their current continuations and independent audits of earlier
branches are running. Neither newer endpoint is boot-audited or proves control,
survival or a clear.


Independent boot audits for Stern 308,848 and Goah 358,000 passed with zero
health and magic lock frames. Latest saved candidates Stern 368,848 and Goah
436,000 show no clearly visible hero in the last sample and are not boot-audited;
candidate states 65 and 26 respectively require careful recovery. No ending or
continuous control has been established.


Stern 374,848 visibly shows Stern after the prior state-65 sample; Goah 442,000
ends in state 26 without a clearly visible hero. An alternate Goah 412,000
checkpoint from 400,000 visibly shows Goah before a gap. All three are saved
but unaudited; none proves continuous identity, rejoin correctness or a clear.

Goah's alternate gap-jump branch shows Goah beyond the gap at 418,000 after
multiple retries; its inputs/state are in `gap-jump-branch/`, separate from
the other frame-418,000 stream. Stern's target-only tentacle trial is saved at
380,848. Both are unaudited exploratory branches with continuations running;
the Goah sample does not establish a clean crossing or continuous identity.

Stern's targeted encounter branch reaches a sampled GO Right prompt at 398,848.
Goah's separate gap-jump branch reaches 436,000 in candidate state 26 without a
clearly visible hero. Both saved branches have continuations running, remain
unaudited and do not establish an ending or continuous identity/control.

Stern's 416,848 `right` continuation repeatedly retried in candidate state 65
and appears stalled. New trials from 398,848 disable candidate-state hold,
which may change identity during selection; audit/inspect before accepting.
Goah's alternate gap branch reached a skull scene sample at 448,000 after
retries, but neither endpoint is boot-audited or establishes an ending.

Both Stern no-hold trials from 398,848 ended in candidate state 65 at the ship;
identity can change during selection and no escape was established. Goah's
separate `gap-jump-branch` reaches 466,000, with Goah visible at the cliff in
the last sample after retries. That branch is unaudited and does not prove
continuous identity/control or an ending.

Goah's gap-jump branch is saved through 484,000, with a likely cliff stall,
repeated retries and no clearly visible hero at the endpoint. An independent
boot audit to this branch's 418,000 checkpoint was started; its outcome must be
checked and saved. No ending or continuous identity/control is established.

Stern state-65 mashing trials, Goah cliff route alternatives, and shorter Dora
running-jump leads have been recorded. Excluding 65 from candidate holds/retries can
send input during selection and change identity; do not accept trials without
independent checks. The Goah gap-branch 418,000 full-boot audit passed with zero lock frames; later endpoints remain unaudited.

Goah's alternate gap branch has a new 472,000 jump-up-right checkpoint from
466,000, with Goah visible at a doorway and no retry recorded in that segment;
it is exploratory and does not establish identity continuity. Four doorway
routes were recorded. Stern's speculative state-65 exclusion and Dora's shorter
jump leads did not demonstrate reliable escape or crossing; see report.
Goah's selected doorway-right trial reached an interior room at 478,000 after
several retries; interior continuations were recorded through 496,000. No identity/control or
ending claim follows from the visible endpoint.

Goah 502,000 jump branch shows Goah at a right-side doorway after three
retry attempts; three doorway continuations were recorded. The prior 478,000 to
496,000 field trace reproduced its endpoint but does not establish identity or
control. The 496,000 full-boot audit later matched with zero health and magic lock frames.
Goah's 508,000 down-right branch shows a boss encounter after five segment
retries; boss continuations were recorded. The endpoint is not boot-audited and
does not establish a defeat, ending or continuous identity/control.
Goah's exploratory 526,000 checkpoint follows boss-area and outdoor samples;
twelve retry attempts occurred in its segment and the endpoint shows clouds.
That continuation was recorded. The samples do not establish an ending or identity
continuity, and this endpoint has not been boot-audited.
Goah's exploratory 544,000 endpoint shows Goah in a later interior, after eleven
segment retry attempts; two continuations were recorded. It is not boot-audited
and does not establish continuous identity, control or an ending.
Goah's exploratory 562,000 checkpoint is in a barrel room, following twelve
retries in its segment. Three further route trials were recorded; it is not an
audited or continuous-identity clear.
The independent Goah 496,000 gap-branch full-boot audit matched with zero
practice-lock frames. The later exploratory 574,000 checkpoint has a boss bar
and six segment retry attempts; its continuation was recorded and later endpoints
are unaudited. Neither audit nor screenshot proves identity/control or a clear.
Goah 592,000 shows a tombstone and near-empty later boss bar, after 19 segment
retries. The 592,000 full-boot audit was later stopped to prioritize the Fin audit; the
continuation reached 610,000. No ending or continuous identity/control has been established.
Goah's exploratory 610,000 endpoint shows a group cutscene following a boss
encounter and twelve retries. The continuation showed Fin at frame 610,300. The Fin endpoint was later boot-audited; it is not a continuous-control run.

Goah **Fin candidate at 610,300**: exact prefix, state and screenshot are
saved, and a checkpoint-loaded 300-frame rerun reproduced its inputs/image.
The Fin 610,300 full-boot audit later passed with zero practice locks. The
592,000 audit was stopped to prioritize it. Numerous retries and tombstones occur: identity, active
control and survival continuity are not established. Other solo characters
and multiplayer still require start-to-ending coverage and validation.
The 610,000→622,000 checkpoint-loaded replay matched its endpoint and four
images including Fin. This is not an independent boot audit; the 592,000 audit
was stopped to prioritize the 610,300 audit, which later passed.

If the running Fin audit or disposable `build/` output disappears after a
restore, rebuild the native runtime and rerun it before making any full-boot
claim. The command used was:

```sh
python3 tools/audit_solo_unlocked.py --timeout 14400 \
  --inputs playtest-checkpoints/solo/goah/unlocked-opening/gap-jump-branch/inputs-to-610300.txt \
  --expected playtest-checkpoints/solo/goah/unlocked-opening/gap-jump-branch/frame-610300.state \
  > build/audit-goah-fin-610300.json
```

Check exit status, save successful JSON under `playtest-reports/`, and report
a failure rather than treating an empty or missing file as a pass.

New Dora `continuous-jump-branch` 174,600 shows a later forest area after eight
segment retries; Trix continuous-jump comparisons remain near the gap. New
Stern `ship-upper-branch` 404,848 has Stern visible and no recorded retries in
that segment. Both are unaudited exploratory branches; their follow-ups were recorded;
no clean crossing, fixed identity or control continuity is established.
Dora's alternate 192,600 field sample shows Dora in combat after six segment
retry attempts. Stern's 422,848 upper-branch sample remains on the ship after
fifteen retries. Both are exploratory and not boot-audited. Dora field trials and Stern prompt-point reproduction were recorded.
Dora's alternate 210,600 checkpoint shows a courtyard after nine segment
retries; further courtyard trials were recorded. Three Stern prompt-point route
trials ended on Continue screens. Neither establishes fixed identity/control.
Dora's alternate 216,600 specialized courtyard route reaches a later outdoor
scene after five retries, without clearly visible Dora at the endpoint. The
continuation was recorded; this branch has not been boot-audited.
Dora alternate 234,600 follows a Scene 4 title and shows Dora at a dock after
seven segment retries; two follow-ups are running. It is unaudited and does not
prove identity or control continuity.

Goah's 610,300 Fin checkpoint now independently boot-replays with zero health
and magic lock frames; saved audit JSON is linked in the restarted report. Fin
video was reproduced in a separate checkpoint-loaded replay. Neither proves
continuous identity, survival or active control. Dora's exploratory 240,600
ship branch has six segment retries; ramp trials were recorded.
Dora 246,600 `aim` branch shows GO on the ship after four retries. The
independent 246,600 boot audit later passed with zero practice locks; prompt-point route trials were recorded. The audit output is disposable under `build/` until saved.
Dora 252,600 down-right trial shows Dora at the right edge of the ship ramp after five segment
retries; a continuation is running. This later branch is not independently
boot-audited and does not establish identity or control continuity.
Dora's 270,600 `aim` trial returned to the ramp; the 252,600 screenshot alone
did not prove passage. Three alternatives from 252,600 were recorded.
Dora's independent alternate-branch boot audit passed through 246,600 with zero
practice-lock frames. The later 258,600 down-right sample shows Dora inside the
ship after four retries; it is not boot-audited and its continuation was recorded.
Identity and active-control continuity remain unestablished.
Dora's 276,600 exploratory checkpoint reaches ship tentacles after fourteen
segment retries, with no clearly visible Dora in the final sample. Two further
trials were recorded; the endpoint is not boot-audited.
Dora 282,600 `up` branch shows Dora above tentacles after two segment retries;
four follow-up trials were recorded. The branch is unaudited and proves no
identity or control continuity.
Dora 288,600 jump branch shows Dora at a later ship position after seven segment
retries. The aim continuation was recorded; the branch is not boot-audited and no
identity or control continuity is established.
Dora's latest retained exploratory branch reaches 306,600 inside the ship,
with seven segment retries and Dora visible in the final sample. It has not
been independently boot-audited and is not a clear or fixed-control proof.

Dora alternate 312,600 shows a GO prompt after one segment retry; Trix alternate
192,600 remains at the forest ledge after one retry. Repositioning follow-ups
were recorded. Four checkpoint-loaded Goah candidate-field traces (178k–298k,
298k–418k, 418k–478k, 496k–610300) later matched their endpoints. Their
candidate bytes are not validated identity/control/liveness oracles.
Goah's 418k–478k checkpoint-loaded field trace matched its endpoint, with both
candidate bytes equal to 2 throughout; this is not an identity/control proof.
The remaining three field traces later matched their endpoints.
Trix 198,600 alternate branch shows a GO-prompt ledge after nine segment retries;
Dora 318,600 shows the right side of the ship after five. Follow-ups were recorded.
Neither endpoint is boot-audited or establishes a clean crossing/identity.
The Goah candidate fields have now been traced through all frames 178001–610300
in checkpoint-loaded matching segments: `0x20b412` stayed 2, `0x2049fd` was 2
except 17 isolated 255 values. These unvalidated bytes do not prove identity or
control continuity. Trix and Dora follow-ups stayed at their obstacles; new
trials were recorded.
Trix's four upper-running-lead tests did not establish a far-side landing.
Dora's 324,600 specialized route shows Dora on a later green ship deck after six
segment retries. Two follow-ups were recorded; the branch is not boot-audited.
Dora 342,600 shows a later stone walkway after thirteen segment retries; the
branch is unaudited and a continuation is running. The visible sample is not
proof of uninterrupted identity or control.

Dora's 360,600 branch shows a stone-area boss bar after ten segment retry
attempts. An independent full-boot replay to that checkpoint was started.
The retained exploratory branch reaches a barrel room at 378,600 after ten
more retries, and a further barrel-room view at 384,600 after six; an aim
continuation was started. These samples do not establish identity, survival,
continuous control, a clean crossing, or an ending. See the restarted report
for input/state hashes and trial comparisons.
Dora's 402,600 sample shows a later outdoor boss encounter after fifteen retry
attempts in that segment. Its branch is unaudited, does not prove boss defeat
or continuous identity/control, and an aim continuation was started.
Dora's independent full-boot replay matched frame 360,600 with zero practice
lock frames. At 420,600 the exploratory input has sampled a group scene and
“See you next game”; a checkpoint-loaded replay reproduced seven images and
the final state. Eleven retries occurred in that last segment, and continuous
identity, active control, and survival are not established. A separate full-
boot audit of 420,600 was started; see the restarted report for details.
Stern's upper-ship branch remains in the ship at 446,848: an `up` trial sampled
Stern and a GO prompt after one segment retry, while jump/down comparisons
ended on Continue screens. Follow-ups were started; the branch is unaudited and
does not establish passage or identity/control continuity.
Dora's 420,600 endpoint now independently boot-replays with both practice locks
off; ending-sequence PNGs were reproduced separately from a checkpoint. No
continuous character/control claim follows from either result.
Stern's exploratory branch sampled a later ship stairway, then green deck at
494,848 and stone boss area at 512,848. The latest segment recorded five retry
attempts. Its full-boot audit and an aim continuation were started. This is not
proof of survival, boss defeat, uninterrupted identity or active control.
Stern's latest saved exploratory 530,848 sample shows a barrel obstacle after
three additional retries; it is not boot-audited. The 512,848 full-boot audit
was started as process `stern-full-boot-replay-c6b07c3b`, with disposable output
`build/audit-stern-upper-512848.json`; inspect and preserve its result if it
survives. No fixed identity/control or ending claim follows.
Trix's paired jump/no-jump matrix from 198,600 produced a far-side sample at
198,720 and a standing far-side sample at 198,920; the paired control fell back.
The selected segment checkpoint and image replayed from the loaded checkpoint.
A full-boot audit was started; earlier retries prevent identity/control
continuity claims. An aim continuation sampled later forest combat at 216,920
after fifteen retries; that endpoint is unaudited.
Stern's exploratory branch reached a later outdoor boss scene at 554,848 after
six segment retries, ending on a tombstone sample. Follow-ups were started.
Trix's far-side 198,920 endpoint now independently boot-replays with zero
practice locks; crossing images were reproduced separately from 198,600.
Trix's later unaudited 270,920 sample remains against a courtyard wall after
18,000 frames without retry attempts; repositioning comparisons were started.
Stern sampled `Fin` at 560,848. A reconstructed checkpoint and two images
matched in a checkpoint-loaded replay. Full-boot audits for 512,848 and 560,848
were running when last checked; neither screenshots nor replay alone establish
uninterrupted identity/control. See the restarted report for hashes.
Stern 512,848 full-boot audit matched with both locks off; the 560,848 Fin audit
remains pending. Trix 276,920 specialized repositioning reached a later
exterior sample after four retries; the unaudited continuation was started.
Trix's unaudited 300,920 specialized branch sampled a dark boss room after six
retries; aim and up comparisons remained at the previous wall. A continuation
was started; no boss defeat or identity/control continuity is established.
Stern's 560,848 Fin checkpoint now matches a full-boot replay with zero practice
locks; the Fin PNG was reproduced separately from 554,848. This does not prove
fixed-character control or survival. Trix's unaudited route reached the ship
ramp at 318,920, but follow-ups through 342,920 remain at the ramp. Alternate
trials were started from 324,920; no clean passage or continuity is established.
Trix's alternate 330,920 right branch and 348,920 aim continuation remain on
the ship ramp, with the interior visible at right in the latter sample after
five segment retries. Neither is boot-audited or establishes passage. A full-
boot audit for the earlier 318,920 endpoint is running as process
`trix-ship-route-full-boot-audit-ee974984`, with disposable output
`build/audit-trix-ledged-318920.json`; inspect and preserve if successful.
Trix's 318,920 ship-ramp checkpoint independently boot-replays with zero
practice locks. An alternate aim-attack3 branch reached a farther doorway view
at 390,920 after six segment retries, but Trix remained left of the doorway.
Further comparisons were started; the later state is unaudited and does not
prove passage, continuous identity, survival, or control.
Trix follow-ups from 390,920 stayed left of the doorway. A short paired
jump/no-jump matrix was started from that checkpoint; results were pending.
Trix's paired ship-lip matrix produced a 391,240 lower-deck sample; the
no-jump pair remained behind. Its image and endpoint matched a checkpoint-loaded
replay. Follow-up samples remained around the lip; a further matrix and doorway
repositioning trial were started. No doorway passage or continuity is claimed.
Trix's paired 391,560 jump sample shows a raised deck in front of the door;
its no-jump control remained below. A loaded-checkpoint replay matched the
selected image and endpoint. Its full-boot audit is running as process
`trix-upper-deck-full-boot-audit-297b589e`, output
`build/audit-trix-upper-391560.json`; preserve if successful. An exploratory
continuation sampled Trix inside the ship at 415,560 after six segment retries;
it is unaudited and does not establish identity or control continuity.
Trix's latest saved interior checkpoint at 433,560 remained at ship tentacles;
up, jump and specialized follow-ups stayed at the right edge. Optional aim
clipping was added and tested to avoid selecting target actors beyond the edge;
three comparisons from 433,560 were started. The checkpoint is unaudited and
zero retry signals in some tests do not prove liveness or control.
Trix 391,560 now independently boot-replays with both locks off; its crossing
images replayed separately. At 451,560 the exploratory bound-and-combined-
attack trial sampled a later green ship deck after three retries. Trix remains
near the mast at 469,560 and follow-ups, with zero recorded retries in some
segments. This is not a life/control oracle. Leftward jump trials were started.
Trix's down-left mast experiment sampled a lower view at 475,560 after five
retries; its aim-attack3 continuation had nineteen retries and ended in an
earlier-looking ship room. No cleared encounter or continuity is established.
Full `make -j4 test` passed (177 Python tests plus native/runtime/combat checks).
The workspace was safely resynchronized to `7aaf2ce` after archiving/stashing
the restored untracked files; all archived paths existed on the branch and
changed versions were already present as Git objects. Baseline `make -j4 test`
passed. A 144-case paired mast sweep sampled Trix left of the mast at 469,880,
and the loaded checkpoint replay matched its endpoint and image. Long combat
follow-ups returned to earlier-looking rooms after retries. A shorter reach-60
branch sampled a boss bar at 475,880 after five retries; further trials and a
full-boot audit of the earlier 469,560 checkpoint were started. None proves
continuous identity, control, survival, a boss defeat or an ending.
Trix 469,560 now independently boot-replays with zero practice locks. The later
475,880 combat continuations had many retries and returned to earlier-looking
rooms, but sampled a transition and GO prompt at 477,680. A checkpoint was
reconstructed there and replay/route comparisons were started. The later state
is unaudited and no identity/control continuity or clear is established.
Trix's reconstructed 477,680 transition state and two images matched a
checkpoint-loaded replay. Follow-ups stayed at the transition or returned to
an earlier-looking room after retries. A paired matrix was started from the
retained 489,680 specialized branch; it remains unaudited and proves no
identity/control continuity or ending.
Trix's paired 490,000 sample reached an adjacent wooden room; its selected
checkpoint and image matched a checkpoint-loaded replay. A full-boot audit matched the 490,000 state with zero health/magic lock
frames; see `playtest-reports/solo-unlocked-trix-transition-490000-audit.json`.
An unaudited 514,000 up branch sampled a further room view after four segment
retries. Continuations were started; none establishes uninterrupted identity,
survival, active control or a clear.
From Trix 514,000, several trials returned to the tentacle room or tombstone
after repeated retries. A 532,000 mash branch remained in the wooden room with
no recorded retry attempts; further direction trials were started. This is an
unaudited exploratory state, not a life/control oracle.
A later exploratory Trix jump branch sampled armored enemies in a different
wooden area at 562,000 after seven retry attempts in that segment; further
trials started. No ending, identity, survival, or control is established.
An exploratory Trix branch sampled a stair lip at 574,000 after additional
retries. A paired stair sweep was started; the branch remains unaudited.
The paired Trix stair matrix sampled a farther-right stair position at 574,320;
state and PNG matched checkpoint-loaded replay. A full-boot audit matched the state with zero health/magic locks; see
`playtest-reports/solo-unlocked-trix-stairs-574320-audit.json`. An unaudited up continuation sampled a
higher stair position at 580,320 after one retry; follow-ups started.
Exploratory Trix continuations sampled the skeleton deck at 586,320 and a
cannon area at 604,320, after numerous retry attempts; the latter shows a
tombstone, not active control. Follow-ups started, with no continuity claim.
Further Trix cannon-area continuations sampled a Trix sprite after retries;
the 640,320 branch stayed in that area with no recorded segment retries.
Neither sampled sprite nor retry count validates control or continuous identity.
Trix trial branches sampled boss and later-looking hall views after many
retries. A 676,320 full-boot audit is running as
`trix-later-checkpoint-full-boot--1feab001` with output
`build/audit-trix-purple-676320.json`; preserve if successful. The 694,320
barred-hall branch is unaudited; follow-ups started.
Trix follow-ups from 694,320 sampled a barred boss room at 712,320 in
18,000-frame aim and mash trials; a 6,000-frame up trial sampled a skeleton
room. The aim/mash/up trials recorded zero/three/eight retry attempts. These
are unaudited exploratory observations, not evidence of a boss defeat, ending,
or continuous identity/control. Evidence and hashes are in the restarted
solo report. A checkpoint-loaded replay and further boss trials were started.
The 712,320 endpoint and three selected PNGs now match a checkpoint-loaded
replay from 694,320, not a full-boot audit. A later mash branch sampled a
skeleton-room boss view at 730,320 after two segment retry attempts; further
trials started. `make -j4 test` again passed 180 Python tests, native and web
runtime checks, and all three combat regressions. No continuity or ending is
established.
From 730,320, an aim/attack-3 continuation sampled an outdoor fire arena at
748,320 after eighteen retry attempts; Trix is prone in the endpoint sample.
The input and state were saved; a checkpoint-loaded replay and further trials
were started. The result is exploratory, not an ending or continuity claim.
The 748,320 checkpoint and three selected images matched a loaded replay.
One follow-up sampled an apparent attract/demo scene (not active Trix play);
an alternate mash trial stayed in the outdoor boss fight at 766,320. Its
segment inputs and state are preserved; a loaded replay and further trials
started. These observations do not establish an ending or continuity.
The 766,320 mash endpoint and three PNGs matched checkpoint-loaded replay.
The next aim branch sampled a title/attract sequence; mash-right still sampled
the boss fight at 784,320 with no detected retries (not a control oracle).
The latter segment and state are saved, and alternate boss trials started.
The 676,320 full-boot audit passed with zero health/magic lock frames;
`playtest-reports/solo-unlocked-trix-hall-676320-audit.json` records the
hashes. A 796,320 courtyard-boss trial sampled a nearly empty boss bar after
15 retry attempts; a left trial showed Continue. Follow-ups started. Neither
checkpoint equality nor these samples establish survival, control, or a clear.
A later courtyard-boss continuation sampled a bridge boss scene at 808,320
after 15 more retry attempts. Its segmented input and state are preserved;
loaded replay and further trials started. No uninterrupted clear is claimed.
The 808,320 state and three selected images matched a loaded-checkpoint
replay. A full-boot audit was started as `trix-bridge-full-boot-replay-e22d952f`;
output is `build/audit-trix-bridge-808320.json`, pending and disposable. From
808,320, courtyard-boss stayed on the bridge with 25 retry attempts, and an
aim trial sampled attract mode. The 826,320 trials and inputs are preserved;
no ending or uninterrupted control is established. Multiplayer remains open.
Bridge 826,320 and 844,320 checkpoints and three images each matched loaded
replays. Targeted trials ended in apparent attract sequences. A 24,000-frame
courtyard continuation sampled a tombstone beside a nearly depleted boss bar
at 868,320 after 34 retry attempts; its segment and state are preserved.
Further trials and a loaded replay started. These results establish neither a
boss defeat nor uninterrupted identity, survival or control; the 808,320
full-boot audit remains pending.
The 868,320 checkpoint and three PNGs matched checkpoint-loaded replay. Both
later alternatives sampled attract; further mash/up alternatives also sampled
attract and a retry-policy variation ended at the bridge tombstone. No Trix
ending or continuous-control claim is supported. The 808,320 full-boot audit
remains pending.
The 808,320 bridge checkpoint now independently boot-replays with zero health
and magic lock frames (`solo-unlocked-trix-bridge-808320-audit.json`). A paired
220-frame local probe from the 868,320 tombstone sample showed a visible Trix
response to driven P1 inputs, and its state and PNGs matched loaded replay;
this does not establish continuous control or identity. A continuation sampled
Fin at 871,540. Its checkpoint and seven selected ending PNGs matched a loaded
replay; the full-boot audit is running as `trix-ending-full-boot-audit-4f755aab`,
output `build/audit-trix-fin-871540.json`. The stream and regeneration command
are documented in the restarted solo report. Many prior retry attempts prevent
an uninterrupted-clear claim; zero recorded retries is not a liveness oracle.
