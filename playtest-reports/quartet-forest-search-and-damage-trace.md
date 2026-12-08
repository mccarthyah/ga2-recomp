# No-lock quartet: forest policy sweep and damage-byte traces

## Forest policy matrix

From the independently boot-replayed [frame-31980 checkpoint](../playtest-checkpoints/quartet/forest-next/up-combat-31980/), we ran 26 separate 3200-frame native trials with both locks off: six movement directions with Attack, Jump, or Attack+Jump pulsed, plus eight live-target aim combinations. They are finite **alternative** input branches, not one long run. The [fixed sweep](../tools/quartet_forest_sweep.py) was run twice: all 26 input logs, endpoint state hashes and endpoint PNGs reproduced byte-for-byte. All [exact inputs](../playtest-checkpoints/quartet/forest-next/forest-sweep-31980/), [26 endpoint images](evidence/quartet-forest-sweep/), parameters and hashes in the [matrix JSON](quartet-forest-sweep-31980.json) are retained. These are sampled endpoint images, not a full-frame HUD audit.

One rightward Attack+Jump case ended at [35180](evidence/quartet-forest-sweep/d64-a3-35180.png) with four named HUDs and a rightward prompt. The [saved state and input segment](../playtest-checkpoints/quartet/forest-next/forward-jump-35180/) independently reproduced from boot: full input SHA-256 `d3d795aba63b1a169de76aafbd5e145ccd913be4bc74850a2534bcf34d71d51c`, state SHA-256 `385c79c84f1e0f15ab4eb2fb3fca692da7eeaf4890a615d4f8d3a03b7f894cdc`. The [audit](quartet-35180-audit.json) found zero health-lock, magic-lock, or late-Start frames and all player-associated slots present after joining. Separate pad perturbations changed 215/219/219/219 of 220 comparable shadow-position samples. Neither this nor the HUDs prove uninterrupted survival or a clear.

Four additional [4000-frame follow-ups](quartet-35180-followups.json) from 35180 did not preserve the quartet through their endpoints: continuing rightward Jump+Attack shows four named HUDs at [37581](evidence/quartet-forest-sweep/037581.png), then [Continue at 37981](evidence/quartet-forest-sweep/037981.png), and a [non-gameplay ranking screen at 39180](evidence/quartet-forest-sweep/followup-continue-39180.png). Upper-right jump attacks, live-target aim, and rightward ground attacks ended at title/attract screens; their exact inputs and endpoint PNGs are retained. No late Start was sent. No policy established a no-lock clear.

Four further 1200-frame split-pad regroup attempts from 31980 held P1, P2 and P4 right (or diagonally right) while P3 stayed neutral or held Attack. All four ended with Continue/Push Button indicators at frame 33180. The [inputs, arguments and endpoint hashes](quartet-regroup-31980.json) and [images](evidence/quartet-forest-sweep/) are retained. Holding a button is not equivalent to a pulsed action, and these tests do not rule out more careful per-pad movement.

## Damage-store byte trace

The native [damage store](../src/machine.h) writes object offset `+0x6c`; the four player body slots give work RAM addresses `0x20010c`, `0x20024c`, `0x20038c`, `0x2004cc`. A read-only FIFO probe recorded these **candidate damage bytes**, one byte per pad after every frame of the exact 35180-frame boot replay. The final state matched the checkpoint; a second independent trace was byte-identical. The compact [raw trace](../playtest-checkpoints/quartet/forest-next/forward-jump-35180/player-damage-bytes.bin) is four bytes per frame, SHA-256 `67caaefed81c76480466d555bfa0a0884f8505b1fe5b5116d10419e057acfc57`; [all transitions and provenance](quartet-35180-damage-trace.json) are saved.

After frame 3201, the candidate byte was zero for **41/111/91/91 frames** for pads 1–4 respectively. In each case it subsequently returned to 24 (pad 1 frames 18329→18370, pad 2 8975→9086, pad 3 20703→20794, pad 4 13844→13935). Pad 2 also increased 2→8 at frame 30448 without an intervening zero. These are observations, **not a validated life counter or definitive death/respawn classifier**: healing and other game state have not been ruled out. They rule out claiming these bytes remained positive throughout this route and reinforce that slot presence and a named HUD cannot establish deathless survival. At the pad-2 transition, sampled images [8974](evidence/quartet-forest-sweep/8974.png), [8975](evidence/quartet-forest-sweep/8975.png), [9020](evidence/quartet-forest-sweep/9020.png), and [9086](evidence/quartet-forest-sweep/9086.png) provide context but do not resolve the byte's full semantics. The comparison is native-only, not a hardware or matched Stage 4 result.

## Candidate per-player counters and executed decrement

Further RAM comparisons found four candidate per-player counters at `0x20b430`, `0x20b530`, `0x20b630`, `0x20b730`. The native lift initializes the corresponding byte from a settings byte at guest PC `0x1014fc`, decrements it at `0x101642`, and tests it at `0x10164b`; instruction bytes are respectively `09 80 39 1b 33 15 30`, `d0 15 30`, and `f0 15 30`. The four addresses correspond to adjacent player structures. The [full counter trace](quartet-35180-counter-trace.json) records every frame; the [raw bytes](../playtest-checkpoints/quartet/forest-next/forward-jump-35180/player-counters.bin) SHA-256 is `23ad3a8660242d4e3e51426f4f08c228860a05eb5659f6a569689c09fce5adc6`.

A separately instrumented native executable logged the **executed** decrement at PC `0x101642`. Two independent boot replays produced the same [events](quartet-35180-counter-events.json) and exact endpoint state. At each event, that player's damage byte changed 0→24 while its candidate counter changed 2→1; the other candidate counters did not change on that frame:

| Pad | Frame | Decremented address |
| --- | ---: | --- |
| 2 | 9086 | `0x20b530` |
| 4 | 13935 | `0x20b730` |
| 1 | 18370 | `0x20b430` |
| 3 | 20794 | `0x20b630` |

This combination is **consistent with each player consuming a reserve life**, and materially weakens any deathless interpretation of the route. The field's full semantics have not been independently verified against the reference or hardware; the evidence establishes the native counter decrements and simultaneous damage-byte resets, not an authoritative life/death classifier. In particular, a no-lock, no-late-Start replay is not necessarily deathless.

The instrumentation only adds an stderr diagnostic to a separate generated C++ file; it does not change guest state. `tools/quartet_counter_events.py` maps diagnostics to frontend frames and checks the complete endpoint. Its default requires at least one event to catch an accidentally uninstrumented executable. Reproduce it after the boot-input concatenation below:

```sh
python3 tools/instrument_counter_decrement.py build/reset.cpp build/reset-counter-trace.cpp
g++ -O0 -std=c++20 -Isrc -Ibuild -c build/reset-counter-trace.cpp -o build/reset-counter-trace.o
g++ -O2 -std=c++20 -Isrc -Ibuild src/main.cpp build/reset-counter-trace.o -o build/ga2-counter-trace
python3 tools/quartet_counter_events.py --inputs build/quartet-35180.txt \\
  --expected playtest-checkpoints/quartet/forest-next/forward-jump-35180/checkpoint.state \\
  --exe build/ga2-counter-trace --minimum-events 4 --output build/quartet-counter-events.json
```

Pass `--counters` to the FIFO trace command below to reproduce both four-byte streams. Exact binary hashes depend on the local toolchain; the artifact JSON records the binaries used here. A native generated-code observation does not establish MAME or hardware equivalence.

## Controlled action comparison

To check the hypothesis that simultaneous Attack+Jump *by itself* consumed the damage byte, we replayed the quiet frame-29480 checkpoint for 900 frames under four paired P1-only inputs: neutral, pulsed Attack, pulsed Jump, and pulsed Attack+Jump (seven frames on, eleven off); no movement, practice locks, or Starts were sent. Other pads were neutral. Across **all 900 post-frame samples**, the four damage-byte vectors stayed `[10, 2, 18, 6]` in every trial. The trials produced distinct final states; endpoint RGB is retained, including the [jump-only](evidence/quartet-forest-sweep/action-2-30380.png) case. A separate repeat reproduced each exact input, endpoint state and endpoint image.

This control **does not establish that a special attack was executed**, that no health is ever consumed by simultaneous buttons, or that a jump landed; it only rejects an automatic decrease of these bytes under this specific quiet-scene input schedule. Inputs, byte traces and endpoint checkpoints are [organized here](../playtest-checkpoints/quartet/forest-next/action-controls-29480/), with hashes and per-pad transitions in the [result](quartet-action-controls-29480.json).

## Reproduce

Run `make -j4 prep test` using the supported local ROM. The FIFO probes require POSIX and never modify game RAM. Outputs must be new directories.

```sh
python3 tools/quartet_forest_sweep.py --checkpoint playtest-checkpoints/quartet/forest-next/up-combat-31980/checkpoint.state \
  --exe build/ga2_boot --output build/forest-search-repro
cat playtest-checkpoints/quartet/no-lock-progress/0[1-3]-*.txt \
  playtest-checkpoints/quartet/rock-regroup/0[1-4]-*.txt \
  playtest-checkpoints/quartet/forest-next/staggered-300/inputs.txt \
  playtest-checkpoints/quartet/forest-next/aim-no-magic-29480/inputs.txt \
  playtest-checkpoints/quartet/forest-next/up-combat-31980/inputs.txt \
  playtest-checkpoints/quartet/forest-next/forward-jump-35180/inputs.txt > build/quartet-35180.txt
python3 tools/audit_quartet_replay.py --inputs build/quartet-35180.txt \
  --expected playtest-checkpoints/quartet/forest-next/forward-jump-35180/checkpoint.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs build/quartet-35180.txt \
  --expected playtest-checkpoints/quartet/forest-next/forward-jump-35180/checkpoint.state \
  --exe build/ga2_boot --output build/forest-damage-trace
python3 tools/quartet_action_probe.py --checkpoint playtest-checkpoints/quartet/forest-next/aim-no-magic-29480/checkpoint.state \
  --exe build/ga2_boot --output build/forest-action-controls
```

FIFO streaming avoids retaining full per-frame work RAM; both trace tools validate output lengths. The boot trace also checks the final serialized state byte-for-byte. All three tools record executable and EEPROM hashes, but finite experiments do not validate the meaning of all game state or behavior on another build.
