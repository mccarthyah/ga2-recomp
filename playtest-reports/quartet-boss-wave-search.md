# No-lock quartet: guard wave and boss encounter

The route branches from the previously audited [frame 27220 prison checkpoint](quartet-prison-search.md). A 200-frame alternative was independently boot-replayed at 27420, but its 72 tested continuations all lost at least one positive candidate damage byte or counter at their endpoints. A different 27420 branch produced four candidate-preserving 200-frame endpoints and allowed the route to continue.

The selected native route reached a boss encounter at frame 28720 and frame 30120 **with the boss still active**. Every selected checkpoint (27420, 27620, 28220, 28720, 28920, 29120, 29320, 29520, 29720, 29920, 30120) was independently replayed from boot and matched its native state bytes. The 30120 audit found no late Start or health/magic practice locks and all four player-associated slots present after frame 3200. From 3201–30120, all four candidate damage bytes stayed nonzero and all candidate counters stayed 2; final damage bytes `[2,2,2,2]`. Their meaning is provisional: **these observations do not prove uninterrupted life, a full-game clear, or hardware/reference agreement**.

| Checkpoint | Native state SHA-256 |
|---|---|
| 27420 selected branch | `df10f82f526ac00a0412af8d16ed1c7c28f02205a825185e606b5944d0c72b70` |
| 27620 | `d11eb44d9d9f1648882b1e0f6acd9d90380fc830d90e505757e46cb00736e94e` |
| 28220 | `60346b19fc3a56bfb71a287c6dddc25e1d91451a2bc590bc49964fc913044f25` |
| 28720 boss encounter | `bf5444f89c7072b0b654b16c9d4d1bfd90bff103ba8e1aea68547c944a2d317d` |
| 30120 active boss | `6cb4189f6b6388edcd1086a98ebdc63a93f8d376f48206e88955e2db02c67c58` |

The complete 30120-frame input SHA-256 is `d13f00e8d671d9ff1e3224f6fd0e7a38ef820fcbb13ad38ca293b5d30bb4854a`; interleaved candidate damage trace SHA-256 `ef8da2bc9699636fd6cdb01ff690500b732ed956a9dcf3ce4e24567024c906bb`. [Audit JSON](quartet-boss-wave-30120-audit.json), [screenshots](evidence/quartet-boss-wave/), [states, exact inputs, and traces](../playtest-checkpoints/quartet/boss-wave/) are stored in the repository. Independent 220-frame pad-differential probes at 30120 changed 216/214/219/207 frames. At 28720, the comparable figures were 115/28/219/219: a low response for P2 in that particular window must not be interpreted as proof of continuous control or survival.

## Search outcomes and next blocker

Nineteen no-lock pulse matrices, 1368 independent inputs, are archived with per-case endpoint hashes and parameters. They vary movement direction and pulse period 24/40/60, width 4/8 and phase offset 0/5; magic is enabled in the boss matrices where specified in each summary. The generator and procedure are documented in [the prior investigation](quartet-tent-search.md). The initial branch at 27420 had zero qualifying endpoint observations across 72 tests. Four alternative branch points were then tested: only the `d128-p24-w8-s5` checkpoint produced qualifying endpoints (four of 72). Endpoint qualification here means candidate counters `[2,2,2,2]` and four positive candidate damage bytes, not independently verified survival or progression.

At frame 28720, none of 72 600-frame magic-enabled trials retained those endpoint signals; 3 of 72 200-frame magic-enabled trials did, versus 0 of 72 without magic. Subsequent selected 200-frame steps led to 30120. At 30120, 23 of 72 200-frame magic-enabled alternatives retained the signals, but **none** of 72 600-frame alternatives did. The 30120 screenshot shows an active boss and hazards; merely retaining candidate bytes for a short time does not establish the fight is being won. No full-game no-lock quartet clear or matched Stern Stage 4 MAME reference state was obtained.

## Reproduction

```sh
make -j4 prep
D=playtest-checkpoints/quartet/boss-wave
cat playtest-checkpoints/quartet/prison-search/boot-to-27220.txt "$D"/segments/*.txt | cmp - "$D/boot-to-30120.txt"
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-30120.txt" --expected "$D/checkpoints/30120.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-30120.txt" --expected "$D/checkpoints/30120.state" --exe build/ga2_boot --counters --output build/replay-boss-wave-trace
python3 tools/check_coop_controls.py ga2-settings.bin.txt "$D/checkpoints/30120.state" --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
python3 tools/quartet_pulse_sweep.py --checkpoint "$D/checkpoints/30120.state" --output build/replay-boss-wave-600 --exe build/ga2_boot --frames 600 --directions 16 32 64 80 96 128 --magic
```

The restored workspace was rebuilt using `make -j4 prep test`. A fresh 12-case direction-128 sweep from 27220 reproduced all recorded input and endpoint hashes for that direction. The 19 new matrix archives contain exact recorded input timelines and hashes, not boot-audited endpoint states for every alternative.

## Targeting newly observed actors

At the native 30120 checkpoint, one neutral state-stream step showed live-looking object slots with handlers `0x92114`, `0x9a5fc`, and `0x8424c` amid the boss/guard scene. Visual attribution and object semantics are provisional; they are not independently identified boss hitboxes. To avoid relying only on fixed-direction pulses, sixteen 600-frame `aim-live` trials targeted those three handlers exclusively, with native lane, reaches 16/32/48/72, attack masks 1/3 and magic on/off. Every endpoint had at least one candidate counter below 2 (one also had a zero damage byte). They are not no-loss solutions. Exact input logs and endpoint hashes are in `boss-wave/targeted-30120/summary.json` and its sibling text files. An example can be rerun with:

```sh
python3 tools/probe_coop_progress.py ga2-settings.bin.txt 4 --exe build/ga2_boot --load playtest-checkpoints/quartet/boss-wave/checkpoints/30120.state --locks 0 --frames 600 --stride 200 --trace-actors --output build/replay-boss-targeted --policy aim-live --native-lane --reach 32 --aim-attack 1 --target 92114 --target 9a5fc --target 8424c --only-targets
```
