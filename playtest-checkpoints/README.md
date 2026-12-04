# Native playtest checkpoints

**Reference opening alignment:** [native frame-1519 checkpoint, inputs and RAM samples](reference/mame2003-plus/opening-alignment/); see the [paired MAME/native jump experiment](../playtest-reports/mame-opening-alignment.md). These are Scene 1 data, not matched Stage 4 states.

**No-lock quartet opening:** [forest ledge, frame 20000](quartet/no-lock-progress/forest-ledge-20000.state), [regrouped far side, frame 21280](quartet/rock-regroup/quartet-far-21280.state), [forest encounter, frame 24680](quartet/forest-next/forest-24680.state), [alternate forest encounter, frame 25480](quartet/forest-next/staggered-300/checkpoint.state), and an alternate [waterfall split, frame 27320](quartet/no-lock-progress/waterfall-split-27320.state). Exact boot-to-checkpoint inputs and qualification are in the [continued troubleshooting report](../playtest-reports/continued-jump-and-reference-troubleshooting.md). The four modes of the fixed-input lock ablation are indexed in [lock-ablation](quartet/lock-ablation/). These are not clears or verified deathless runs.

**Experimental MAME checkpoints:** [Scene 1 frame 4000](reference/mame2003-plus/video-state-experiment/scene1-4000.state) and [combat frame 6000](reference/mame2003-plus/video-state-experiment/combat-6000.state) require the video-patched MAME core and are not native or unmodified-MAME states. The [waterfall frame-18000 states](reference/mame2003-plus/waterfall-state-experiment/) include a video-only state that crashes and a separate video-and-sound-patched state; their formats and limitations are in the [waterfall investigation](../playtest-reports/mame-waterfall-state-investigation.md). Later experimental [frame-30000](reference/mame2003-plus/deeper-attempt/video-and-sound-30000.state), [frame-38000](reference/mame2003-plus/deeper-attempt/video-and-sound-38000.state), [frame-48000](reference/mame2003-plus/deeper-attempt/continuation-48000/video-and-sound-48000.state), and [frame-60000](reference/mame2003-plus/deeper-attempt/continuation-60000/video-and-sound-60000.state) states also require both patches; [route index and hashes](reference/mame2003-plus/deeper-attempt/README.md). None establishes complete restoration or hardware accuracy.

**Post-Fin continuation:** [attract, frame 381500](quartet/post-fin/attract-381500.state), reached from the practice-locked `continuous-fin.state` with [neutral inputs](quartet/post-fin/fin-to-attract-inputs.txt). It is not an unassisted or deathless clear.

Start here when resuming a playtest after the ignored `build/` directory is lost. Each `.state` file is an uncompressed `GA2-WORLD-STATE-2` save, organized by roster. The saves use the World ROM and the repository's `ga2-settings.bin.txt`. Unless explicitly marked no-lock or as an ablation, they use health/magic practice locks. Recovery points do not count as clears; the indexed Scene 5 title save is explicitly marked. Most older Stage 4 saves were lost with the previous build directory; verified results and screenshots are in the [Stage 4 report](../playtest-reports/coop-scene4.md).

| Roster | Save point | Absolute frame |
| --- | --- | ---: |
| Stern | [Scene 2 opening](solo/stern/scene2-opening.state), verified boot replay | 65001 |
| Stern | [Cave fork](solo/stern/cave-fork.state), dark passage near the PULL prompt | 79701 |
| Dora | [Scene 2 opening](solo/dora/scene2-opening.state) | 59661 |
| Dora | [Settlement recovery](solo/dora/settlement-recovery.state) | 110561 |
| Dora | [Upper rocks](solo/dora/upper-rocks.state), before the forest crossing | 114581 |
| Dora | [Forest approach](solo/dora/forest-approach.state), beyond the rock wall and before the forest gap | 132505 |
| Dora | [Upper forest stair](solo/dora/upper-forest-stair.state), before the forest gap | 138608 |
| Dora | [Forest crossing](solo/dora/forest-crossing.state), landed alive beyond the gap | 140531 |
| Dora | [Courtyard boss](solo/dora/courtyard-boss.state), active fight after the festival and banner field | 210631 |
| Dora | [Stage 4 ship](solo/dora/stage4-ship.state), live after the courtyard and tavern | 225131 |
| Dora | [Stage 4 upper-deck gate](solo/dora/stage4-upper-deck.state), past the stairs with GO Right at scroll 439 | 241926 |
| Dora | [Stage 4 ship interior](solo/dora/stage4-ship-interior.state), alive past the transition pit at scroll 384 | 265086 |
| Dora | [Stage 4 final wave](solo/dora/stage4-final-wave.state), immediately before the verified finishing replay | 292886 |
| Dora | [Scene 5 title](solo/dora/scene5-title.state), after the verified clear; startup stops three frames later | 293934 |
| Goah | [Scene 2 opening](solo/goah/scene2-opening.state) | 59661 |
| Goah | [Settlement recovery](solo/goah/settlement-recovery.state) | 109761 |
| Goah | [Forest crossing](solo/goah/forest-crossing.state), alive in the next forest encounter | 120681 |
| Goah | [Banner battlefield](solo/goah/banner-battlefield.state), active combat after the festival | 132381 |
| Goah | [Inner courtyard](solo/goah/inner-courtyard.state), active boss fight after the outdoor courtyard | 197261 |
| Goah | [Stage 4 ship](solo/goah/stage4-ship.state), live route after the tavern | 223861 |
| Goah | [Stage 4 upper deck](solo/goah/stage4-upper-deck.state), past the ship stairs at scroll 423 | 237256 |
| Goah | [Stage 4 ship interior](solo/goah/stage4-ship-interior.state), fighting the interior wave | 247256 |
| Trix | [Scene 2 opening](solo/trix/scene2-opening.state) | 98001 |
| Trix | [Mushroom approach](solo/trix/mushroom-approach.state) | 130301 |
| Trix | [Settlement recovery](solo/trix/settlement-recovery.state) | 137001 |
| Trix | [Forest approach](solo/trix/forest-approach.state), alive beyond the rock wall before the forest gap | 174910 |
| Trix | [Upper forest stair](solo/trix/upper-forest-stair.state), stable foothold before the gap at scroll 355 | 180773 |
| Trix | [Forest crossing](solo/trix/forest-crossing.state), landed alive beyond the gap | 180973 |
| Trix | [Marketplace](solo/trix/marketplace.state), past the banner-field captain | 232923 |
| Trix | [Stage 4 ship](solo/trix/stage4-ship.state), live on the lower deck | 288423 |
| Trix | [Stage 4 exit](solo/trix/stage4-exit.state), alive after the last deck wave | 372639 |
| Trix | [Scene 5 title](solo/trix/scene5-title.state), verified clear before the known startup stop | 373400 |

## Resume a checkpoint

From the repository root, build the native game and extract the graphics if needed:

```sh
make prep
cmake -S . -B build/cmake-linux
cmake --build build/cmake-linux --parallel 4
```

Then load the save directly (no intermediate copy needed). This example advances eight neutral frames under the probe's practice settings and writes a new save and a screenshot under `build/`:

```sh
python3 tools/probe_coop_progress.py ga2-settings.bin.txt 1 \
  --exe build/native/ga2_boot \
  --load playtest-checkpoints/solo/trix/settlement-recovery.state \
  --segment 8:0 --trace-actors --output build/trix-resume
```

For new milestones, keep one named checkpoint per distinct recovery point, add its absolute frame and what was verified to the index, and preserve the earlier good save when trying risky inputs. Keep trial states, bulk captures, and recordings out of this directory. Record actual Stage 4 clears separately with the last live roster evidence and Scene 5 title capture.

## Two-player recovery points

Use `tools/probe_coop_progress.py ga2-settings.bin.txt 2 --pads <pads> --load <save> --output <dir>` to continue. All six native saves were reload-tested with both assigned actors present at frame 43,508. These are early-route saves at frame 43,500, not Stage 4 clears.

| Pair | Physical pads | Save |
| --- | --- | --- |
| Stern / Dora | `1,2` | [Early route](pairs/12/early-route.state) |
| Stern / Goah | `1,3` | [Early route](pairs/13/early-route.state) |
| Stern / Trix | `1,4` | [Early route](pairs/14/early-route.state) |
| Dora / Goah | `2,3` | [Early route](pairs/23/early-route.state) |
| Dora / Trix | `2,4` | [Early route](pairs/24/early-route.state) |
| Goah / Trix | `3,4` | [Early route](pairs/34/early-route.state) |

Later **frame 101,300** recovery saves, also reload-tested with both assigned actors: [Stern/Dora](pairs/12/settlement-progress.state), [Stern/Goah](pairs/13/settlement-progress.state), [Stern/Trix](pairs/14/settlement-progress.state), [Dora/Goah](pairs/23/settlement-progress.state), [Dora/Trix](pairs/24/settlement-progress.state), and [Goah/Trix](pairs/34/settlement-progress.state). Goah/Trix are at the forest ledge with a visible GO Right prompt; the gap has not been crossed. These saves do not count as Stage 4 clears.

Goah/Trix: [forest ledge](pairs/34/forest-ledge.state) at frame 101,732. Goah is on the upper ledge; Trix is alive below him. The gap remains uncrossed.

Goah/Trix: [forest far bank](pairs/34/forest-far-bank.state), frame 103,272. Goah crossed; Trix fell and used a native Start rejoin. Both HUDs and avatars are visible past the gap, and the save reloads. This is not a fall-free crossing or a Stage 4 clear. From the ledge use `--policy forward --direction 64 --action 2 --frames 900`, then repeat `--segment 8:65,256 --segment 32:65,0` sixteen times with physical pads `3,4`.

Goah/Trix: [festival guards](pairs/34/festival-guards.state), frame 155,972. Both players are active at scroll 152 after the forest rejoin. Follow-up aiming and ground magic did not pass the encounter; live handler `7937d` was observed near the right edge.

Goah/Trix: [Stage 4 ship](pairs/34/stage4-ship.state), frame 251,650, lower deck near the stairs. This alternate cavern route bypasses the festival blocker; both assigned actors survived the reload. Stage 4 entry, not a clear.

Goah/Trix: [Stage 4 ship interior](pairs/34/stage4-ship-interior.state), frame 265,273. Trix rejoined via Start after the night-deck fall; both are visible and reload-tested inside. Long aim-only runs lose the roster, so resume with shorter inputs and check each transition.

Goah/Trix **verified Stage 4 clear**: [skeleton room](pairs/34/stage4-skeleton-room.state) (271,223), [exit](pairs/34/stage4-exit.state) (280,223), and [Scene 5 title](pairs/34/scene5-title.state) (280,704). Both heroes were alive at the exit. Health/magic locks and a prior Trix Start rejoin were used.

Dora/Goah: [Stage 4 ship](pairs/23/stage4-ship.state), frame 221,300. Both heroes are active on the lower deck after the cavern route and an earlier Dora Start rejoin. Reload-tested; not a clear.

Dora/Goah **verified Stage 4 clear**: [skeleton room](pairs/23/stage4-skeleton-room.state) (271,115), [exit](pairs/23/stage4-exit.state) (279,666), and [Scene 5 title](pairs/23/scene5-title.state) (280,116). Both heroes are alive at the exit; the route used health/magic practice locks and arcade Start rejoins.

Stern/Goah: [upper forest ledge](pairs/13/forest-ledge.state), frame 129,050. Both heroes are active and the save reloads. Staggered running jumps did not verify a far-bank landing.

Stern/Goah: [forest far bank](pairs/13/forest-far-bank.state), frame 144,427. Both heroes are active past the gap after arcade Start rejoins and separate jumps. Reload-tested; not a clear.

Stern/Goah: [Stage 4 ship](pairs/13/stage4-ship.state), frame 338,727. Both assigned actors survived the reload; this is an entry checkpoint, not a clear.

Stern/Goah **verified Stage 4 clear**: [final wave](pairs/13/stage4-final-wave.state) (386,208), [exit](pairs/13/stage4-exit.state) (391,209), and [Scene 5 title](pairs/13/scene5-title.state) (391,746). Practice locks and arcade Start rejoins were used.

Stern/Trix: [forest far bank](pairs/14/forest-far-bank.state) (156,513) and [banner field](pairs/14/banner-field.state) (200,813). Both saves reload with the assigned pair active. Neither is a Stage 4 clear.

Stern/Trix: [tavern](pairs/14/tavern.state), frame 283,413. Both assigned actors survived the reload. The camera remains at scroll 488 near the bar; no Stage 4 entry on this replay yet.

Stern/Trix: [Stage 4 ship](pairs/14/stage4-ship.state), frame 263,513. Rebranching before the tavern avoided the scroll-488 stall. Both heroes are active on reload; not a clear.

Stern/Trix: [Stage 4 ship interior](pairs/14/stage4-ship-interior.state), frame 289,039. Trix rejoined with Start after falling. Both actors survived reload; longer shared movement lost the roster.

Stern/Trix **verified Stage 4 clear**: [skeleton room](pairs/14/stage4-skeleton-room.state) (297,909), [exit](pairs/14/stage4-exit.state) (307,510), and [Scene 5 title](pairs/14/scene5-title.state) (308,007). Practice locks and arcade Start rejoins were used.

Dora/Trix: [Stage 4 ship](pairs/24/stage4-ship.state) (229,950) and [night deck](pairs/24/stage4-night-deck.state) (249,785). Both reload with the assigned pair; no clear verified.

Dora/Trix **verified Stage 4 clear**: [interior](pairs/24/stage4-ship-interior.state) (251,989), [skeleton room](pairs/24/stage4-skeleton-room.state) (258,889), [exit](pairs/24/stage4-exit.state) (266,789), and [Scene 5 title](pairs/24/scene5-title.state) (267,268). Practice locks and a Dora Start rejoin were used.

Stern/Dora: [forest approach](pairs/12/forest-approach.state), frame 132,650. Both heroes are active on reload; the forest gap has not been crossed.

Stern/Dora: [Stage 4 ship](pairs/12/stage4-ship.state), frame 215,720. The alternate cavern route bypassed the forest gap and used a Dora arcade Start rejoin. Both heroes remain active on reload; this is not a clear.

Stern/Dora **verified Stage 4 clear**: [interior](pairs/12/stage4-ship-interior.state) (241,721), [skeleton room](pairs/12/stage4-skeleton-room.state) (243,521), [exit](pairs/12/stage4-exit.state) (251,521), and [Scene 5 title](pairs/12/scene5-title.state) (252,030). Practice locks and arcade Start rejoins were used.

Stern: [courtyard entry](solo/stern/courtyard-entry.state), frame 181,301, via the cavern route. It reloads with Stern active. The following native-lane fight replay stops at `0x65054` (indirect control-flow mode `0x70`) at frame 182,588; not a clear.

Stern: [Stage 4 ship](solo/stern/stage4-ship.state), frame 211,001. From courtyard entry, the same native-lane fight targeting with reach 24 for 10,000 frames bypassed the `0x65054` stop without changing native code. Both the tavern exit and live ship entry were reached; the save reloads with Stern active. Not a clear.

Stern: [Stage 4 interior pit approach](solo/stern/stage4-interior-pit.state), frame 246,437. Stern cleared the night-deck encounter and is active at interior scroll 176. Reload-tested; the following jump attempts fell, so no clear is counted.

Stern: [Stage 4 interior far bank](solo/stern/stage4-interior-far-bank.state), frame 246,987, scroll 345. From `stage4-interior-pit.state`, run these four solo `--segment` sequences in order (decimal pad masks):

1. `12:0 13:64 7:66 45:64 60:0`
2. `2:64 2:0 1:64 7:66 45:64 65:0`
3. `12:96 7:98 45:96 65:0`
4. `5:64 7:66 85:64 65:0`

Long follow-up combat replays fell back and reached attract mode. No clear counted.

Stern: [Stage 4 interior guard](solo/stern/stage4-interior-guard.state), frame 264,987. The reload-tested save places Stern beside the black-armored guard below the interior stairs. Stationary magic and follow-up running jumps did not get past scroll 431. No clear counted.

Stern solo **verified Stage 4 clear**: [skeleton room](solo/stern/stage4-skeleton-room.state) (293,687), [exit](solo/stern/stage4-exit.state) (304,087), and [Scene 5 title](solo/stern/scene5-title.state) (304,577). [Exact finishing inputs](solo/stern/stage4-finish-inputs.txt) are included. Practice locks were active.

### Remaining trios

The three remaining rosters have frame-56,000 opening-forest checkpoints with health and magic practice locks:

| Roster | Physical pads | Checkpoint |
| --- | --- | --- |
| Stern/Dora/Trix | `1,2,4` | [opening forest](trios/124/opening-forest.state) |
| Stern/Goah/Trix | `1,3,4` | [opening forest](trios/134/opening-forest.state) |
| Dora/Goah/Trix | `2,3,4` | [opening forest](trios/234/opening-forest.state) |

The first two reached scroll 64 after the transition; Dora/Goah/Trix remained at the preceding scroll 495. These are restart points, not Stage 4 clears.

Stern/Dora/Trix: [forest cart checkpoint](trios/124/forest-cart.state), frame 85,000. Native-lane targeting followed by Down+Right with pulsed Attack+Jump advanced the trio to scroll 162. Reload verified all three assigned actors; no clear counted.

Stern/Dora/Trix: [settlement boulders](trios/124/settlement-boulders.state), frame 124,800. All three HUDs were visible, and all three pads were active on reload. From the cart save, chain `forward` direction 64/action 1 (2800 frames); native-lane `aim-live` targeting `6ce94 6f780 72880 79426 7c275 7660e` at reach 22 (9500); `forward` direction 64/action 3 (6400); `center-up --center-x 185` (3200); native-lane `aim-live --cave-go` targeting `6efa9 6ee58 6ed64 72880 7660e 8424c` at reach 20 (8500); `forward` direction 80/action 3 (1800); and native-lane `aim-live` targeting `6efa9 6ee58 6ed64 72880 7660e 8424c 85830 8168f` at reach 18 (7600). Use `GA2_STATE_ALL_OBJECTS=1` throughout. This is not a Stage 4 clear.

Stern/Dora/Trix: [mushroom cavern](trios/124/mushroom-cavern.state), frame 162,000, scroll 304. All three HUDs visible; reload verified all three pads. From `settlement-boulders.state`, chain the following with `GA2_STATE_ALL_OBJECTS=1` and pads `1,2,4`:

1. `forward`, direction 64/action 3, 2300 frames.
2. Native-lane `aim-live --cave-go`, targets `6efa9 6ee58 6ed64 72880 7660e 8424c 85830 92114`, reach 22, 10500 frames.
3. Native-lane `aim-live --only-targets`, targets `74775 6efa9`, reach 12, 10000 frames.
4. `forward`, direction 96/action 3, 3400 frames; then `forward`, direction 80, default action, 3800 frames.
5. Native-lane `aim-live`, targets `74775 6efa9 6ee58 6ed64 92114`, reach 12, 7200 frames.

Stern/Dora/Trix: [mushroom guard approach](trios/124/mushroom-guard-far.state), frame 187,800, scroll 376. From the mushroom cavern save: forward direction 96/action 3 for 3300 frames; native-lane aim-live with cave-go, reach 16 and targets `6efa9 6ee58 6ed64 92114 92107 8424c 85830 79426` for 8800; native-lane aim-live with only-targets, reach 24 and targets `7ee5d 803d3 74454` for 9500; forward direction 80/action 3 for 4200. Use full object telemetry and pads `1,2,4`. Reload verified; no clear.

Stern/Dora/Trix: [village rocks](trios/124/village-rocks.state), frame 215,200, scroll 383. All three HUDs visible, all three actors verified on reload. From `mushroom-guard-far.state`, use pads `1,2,4` and chain:

1. `forward`, direction 80/action 2, 3200 frames.
2. Full-object native-lane `aim-live`, targets `803d3 804de 7ee5d 74454 79426 7c275`, reach 18, 6500 frames.
3. `forward`, direction 64/default action, 6200 frames.
4. Full-object native-lane `aim-live --only-targets`, targets `79426 7c275 92114 804de 71487`, reach 24, 9000 frames.
5. `forward`, direction 64/action 3, 2500 frames.

Stern/Dora/Trix: [beyond the village rocks](trios/124/village-rocks-far-bank.state), frame 235,587, scroll 96 after crossing. All three HUDs visible and all three actors active on reload. From `village-rocks.state` on pads `1,2,4`:

1. `forward` direction 64/action 2 for 3200 frames, then full-object native-lane `aim-live` targeting `79426 7c275 92114 804de 803d3 72880 7ee5d`, reach 18, for 8800 frames.
2. Segments `30:64,0,64 6:0 2:64,0,64 2:0 8:80,0,80 7:82,0,82 80:80,0,80 40:0`.
3. Repeat `7:67,1,67 11:64,0,64` 65 times, then apply `15:0,80,0 7:66,82,66 130:64,80,64 90:0`.
4. `forward` direction 80/action 3 for 6800 frames.

Stern/Dora/Trix: [forest gap approach](trios/124/forest-gap-approach.state), frame 252,681, scroll 319. All three pads active on reload. From the village far-bank save, run full-object native-lane `aim-live` with targets `803d3 804de 7ee5d 79426 92114 94dc5 72880`, reach 20, for 7300 frames; then `forward` direction 80/action 3 for 3100; then full-object native-lane `aim-live --only-targets` with targets `804de 803d3 79426 72880 7ee5d`, reach 24, for 6500. Finish with segments `4:66 70:64 6:0 2:64 2:0 8:96 6:98 56:96 40:0`. Synchronized jump timings did not cross the gap.

Stern/Dora/Trix: [banner field](trios/124/banner-field.state), frame 273,557; [all three HUDs](../playtest-reports/evidence/trio-124-banner-field.png). Trix used an arcade Start rejoin after falling. From the forest-gap approach with pads `1,2,4`:

1. Segments `55:80 6:0 2:64 2:0 8:80 7:82,64,64 9:64,66,64 7:64,64,66 140:64 60:0`.
2. `forward`, direction 80/action 2, 6500 frames. Stern and Dora crossed, but Trix fell.
3. Repeat `8:65,65,256 24:65,65,0` 65 times to bring Trix back.
4. Full-object native-lane `aim-live`, targets `79426 7c275 92114 6cf1f 6ce94 8424c 85830`, reach 18, 12000 frames.

Stern/Dora/Trix: [Stage 4 ship](trios/124/stage4-ship.state), frame 330,107; [all three HUDs](../playtest-reports/evidence/trio-124-ship.png). The replay used practice locks and Trix rejoined after the forest gap. Courtyard native-lane targeting at reach 24 bypassed the `0x65054` stop seen with reaches 17 and 30.

Stern/Dora/Trix: [ship interior far bank](trios/124/stage4-interior-far-bank.state), frame 353,498, scroll 352, all three grounded. The interior crossing used arcade Start rejoins.

Stern/Dora/Trix **verified Stage 4 clear**: [final approach](trios/124/stage4-final-approach.state) (372,398), [exit](trios/124/stage4-exit.state) (380,148), [Scene 5 title](trios/124/scene5-title.state) (380,691), and [exact finishing inputs](trios/124/stage4-finish-inputs.txt). Practice locks and arcade Start rejoins were used.

Stern/Goah/Trix **verified Stage 4 clear**: [ship](trios/134/stage4-ship.state) (278,420), [interior](trios/134/stage4-ship-interior.state) (300,103), [final approach](trios/134/stage4-final-approach.state) (336,403), [exit](trios/134/stage4-exit.state) (344,353), [Scene 5 title](trios/134/scene5-title.state) (344,883), and [exact finishing inputs](trios/134/stage4-finish-inputs.txt). Practice locks and arcade Start rejoins were used.

Dora/Goah/Trix: [Stage 4 ship](trios/234/stage4-ship.state) (169,275), [interior pit](trios/234/stage4-interior-pit.state) (204,225), [far-bank recovery](trios/234/stage4-interior-far-bank.state) (206,001), and [pit recovery inputs](trios/234/stage4-pit-recovery-inputs.txt). Use physical pads `2,3,4`. Health and magic locks and arcade Start rejoins were used. Check the named HUDs, not just occupied pad slots: some rejoin timings select a different hero.

Dora/Goah/Trix **verified Stage 4 clear**: [late interior](trios/234/stage4-late-interior.state) (235,601), [Goah rejoin inputs](trios/234/stage4-late-rejoin-inputs.txt), [final approach](trios/234/stage4-final-approach.state) (237,761), [exit](trios/234/stage4-exit.state) (246,762), [Scene 5 title](trios/234/scene5-title.state) (247,212), and [exact finishing inputs](trios/234/stage4-finish-inputs.txt). This completes all 15 rosters with health/magic practice locks; some rosters used Start rejoins.

**Continuous quartet boot-to-Fin route, practice-locked:** [opening forest](quartet/opening-forest.state) (56,000), [forest transition](quartet/continuous-forest-transition.state) (98,500), [settlement](quartet/continuous-settlement.state) (147,360), [forest far bank](quartet/continuous-forest-far-bank.state) (163,355), [courtyard](quartet/continuous-courtyard.state) (181,355), [ship](quartet/continuous-ship.state) (238,355), [ship interior](quartet/continuous-ship-interior.state) (259,355), [post-boss approach](quartet/continuous-postboss-approach.state) (281,075), [hallway regroup](quartet/continuous-hallway-regroup.state) (286,000), [skeleton room](quartet/continuous-skeleton-room.state) (286,400), [Stage 5 opening](quartet/continuous-stage5-opening.state) (302,000), [storage encounter](quartet/continuous-stage5-storage.state) (315,000), [arena](quartet/continuous-stage5-arena.state) (357,000), [final ship fight](quartet/continuous-stage5-final-ship.state) (363,000), and [Fin](quartet/continuous-fin.state) (369,500). The [report](../playtest-reports/reference-and-quartet.md#continuous-quartet-post-boss-to-fin) gives exact input concatenation, replay and pad-check commands, evidence, and qualifications. Four pads responded at the live final ship checkpoint; the scripted Stage 5 opening itself did not respond during a 220-frame comparison. No Start was used after the initial joins, but the route uses health and magic practice locks and is not verified deathless or no-lock. The separately stored [failed continuation](quartet/postboss-failed-continuation-inputs.txt) is not part of the successful route.

Scene 5 work in progress for Dora/Goah/Trix: [storage hall](trios/234/scene5-storage-hall.state) (306,712), [transition to the outdoor arena](trios/234/scene5-transition.state) (316,285), and [exact inputs between those saves](trios/234/scene5-storage-to-transition-inputs.txt). Practice locks were active. Neither save is a Stage 5 clear.

**First verified Stage 5 clear — Dora/Goah/Trix:** [arena boss](trios/234/scene5-arena-boss.state) (325,285), [ship boss](trios/234/scene5-ship-boss.state) (330,285), [final approach](trios/234/scene5-final-approach.state) (340,285), [exit](trios/234/scene5-exit.state) (341,286), and [Fin](trios/234/scene5-fin.state) (343,386). Exact replay inputs: [transition to arena boss](trios/234/scene5-transition-to-arena-boss-inputs.txt), [arena to ship](trios/234/scene5-arena-to-ship-inputs.txt), [ship to final approach](trios/234/scene5-ship-to-final-approach-inputs.txt), [final approach to Fin](trios/234/scene5-finish-inputs.txt).

**Stage 5: four rosters verified.** See [Stern/Dora/Trix](trios/124), [Stern/Dora](pairs/12), and [solo Stern](solo/stern) in addition to Dora/Goah/Trix. Each new roster has a `scene5-arena.state`, exact `scene5-finish-inputs.txt` from that checkpoint, and corresponding exit and Fin saves.

**Stage 5: seven rosters verified.** New arena-to-Fin replays and arena, exit, and Fin checkpoints: [Stern/Trix](pairs/14), [Dora/Goah](pairs/23), and [Stern/Goah/Trix](trios/134).

**Stage 5: nine rosters verified.** New arena-to-Fin replays and arena, exit, and Fin checkpoints: [Stern/Goah](pairs/13) and [Dora/Trix](pairs/24).

**Stage 5: ten rosters verified, including all six pairs.** [Goah/Trix](pairs/34) has arena, ship, and Fin checkpoints and exact arena-to-Fin inputs.

**Stage 5: eleven rosters verified.** [Solo Dora](solo/dora) has arena, exit, and Fin checkpoints and exact arena-to-Fin inputs. The game uses port 1 for solo Dora after the Stage 5 transition.

**Stage 5 opening joins (not clears):** [Stern/Dora/Goah](trios/123/scene5-opening.state), from the Stern/Dora title, and [quartet](quartet/scene5-opening.state), from the Stern/Dora/Trix title. Each has an exact `scene5-opening-join-inputs.txt` replay from its original title checkpoint. Goah joined via the arcade controls before the first encounter was cleared. The quartet save does not verify a full-game quartet run.

**Stage 5: twelve rosters verified.** [Solo Trix](solo/trix) has the arena-to-Fin replay and matched arena, ship and Fin checkpoints. Trix uses port 1 after the Stage 5 transition.

**Stage 5: thirteen rosters verified, all four trios.** [Stern/Dora/Goah](trios/123) includes exact opening-join and arena-to-Fin inputs and native opening, arena, ship and Fin checkpoints.

For Stern/Dora/Goah the complete Stage 5 route is now replayable from the prior pair title: `scene5-opening-join-inputs.txt` → `scene5-opening-to-arena-inputs.txt` → `scene5-finish-inputs.txt`, starting from [the Stern/Dora Scene 5 title](pairs/12/scene5-title.state).

Quartet Stage 5 **incomplete**: [storage encounter](quartet/scene5-storage.state) at frame 562301 and [exact opening-to-storage inputs](quartet/scene5-opening-to-storage-inputs.txt), continuing from `scene5-opening.state`. All four HUDs remain present; the green-armored storage boss has not yet been verified defeated. This opening began from the trio title with Goah's native arcade join, so it does not establish an entire four-player run.

**Stage 5: fourteen rosters verified.** The quartet's successful replay is [opening](quartet/scene5-opening.state) → [arena](quartet/scene5-arena.state) → [exit](quartet/scene5-exit.state) → [Fin](quartet/scene5-fin.state), with exact `scene5-opening-to-arena-inputs.txt` and `scene5-finish-inputs.txt`. The opening joined Goah to the three-player title; it is not an entire-game quartet replay.

**Solo Goah recovery, Stage 4 (not a Stage 5 clear):** [deck guard](solo/goah/stage4-deck-guard.state), frame 281756, and [exact inputs from the earlier ship-interior save](solo/goah/stage4-interior-to-deck-guard-inputs.txt). Practice locks were active; Goah remains the named solo hero. The surviving dark guard wave is not yet cleared. A later probe accidentally joined Trix and was rejected as solo evidence.

**Solo Goah Stage 5 opening (not a clear):** [opening state](solo/goah/scene5-opening.state), frame 295743, and [exact continue inputs](solo/goah/scene5-continue-inputs.txt), starting from [solo Dora's Scene 5 title](solo/dora/scene5-title.state). Dora was left idle with **health lock off** until Continue; the replay inserts an arcade coin, presses Start, selects Goah with Down and confirms. Magic lock remained active; health and magic locks are active at the saved Goah opening. This is a native Stage 5 character change, not a continuous solo-Goah run from Stage 4.

**Stage 5: 15/15 nonempty rosters verified through Fin.** The final [solo Goah](solo/goah) route starts from Dora's title and uses `scene5-continue-inputs.txt` → `scene5-opening-to-ship-inputs.txt` → `scene5-ship-to-fin-inputs.txt`. The Continue deliberately turns off health lock until Dora loses her lives, inserts a coin, and selects Goah; the Stage 5 solo-Goah gameplay then uses health and magic locks. All three legs were independently replayed and reproduced their destination checkpoints byte-for-byte. See the [full matrix and qualifications](../playtest-reports/coop-scene4.md#stage-5-completion-matrix). The quartet's Stage 5 clear begins with a Goah join to a trio title, and is not proof of a continuous full-game quartet run.

**Quartet no-lock smoke test:** [opening inputs](quartet/no-lock-smoke/boot-to-demo-inputs.txt) and [attract-mode endpoint](quartet/no-lock-smoke/demo.state), frame 16,000. This is a failed fixed-input experiment, not a recovery point or a no-lock clear; see the [report](../playtest-reports/reference-and-quartet.md#no-lock-smoke-test-of-the-same-opening-inputs).

**Jump matrix, first pass:** [Stern's reconstructed final approach](jump-matrix/stern-interior-final-approach.state) (246825) and its [exact approach inputs](jump-matrix/stern-interior-approach-inputs.txt), plus selected [Stern controls](jump-matrix/stern-final/), [Trix cases and follow-ups](jump-matrix/trix-forest/), [Dora](jump-matrix/dora-forest/), and [Goah/Trix cases](jump-matrix/goah-trix/). Source checkpoints and the 750-case locked/unlocked matrices are linked from the [jump report](../playtest-reports/jump-matrix.md). These are experimental observations, not independently confirmed glitches.

**Reference audio-state experiment:** [three distinct MAME-only checkpoints](reference/mame2003-plus/audio-state-experiment/) require three experimental patches and are incompatible with earlier states; 500-frame raw audio reload tests and limitations are in the [report](../playtest-reports/mame-audio-state-investigation.md). These are exploratory replay points, not verified clears.
