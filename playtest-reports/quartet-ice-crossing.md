# Staggered quartet crossing of the icy ledge

**Follow-up:** [Dark-cave continuation](quartet-dark-cave.md) independently boot-replays the previously exploratory 55340 state and extends a separate branch through frame 57540. The earlier qualifications still apply.

## Correction: shadow outliers can be transient

The earlier [split-pad report](quartet-ice-ledge-split.md) used shadow Y > 400 as an exploratory screen, not a validated fall oracle. That screen is too strict to classify an entire jump as a failure. From the independently boot-replayed **alternate** 52520 checkpoint (not the selected 52520 state), Trix's direction 64 jump beginning 25 frames into the segment produces shadow Y 1220 at 52554 and outliers until 52569. Her body is in native action 24 at the sampled outlier frames, but her shadow returns to normal, she appears on the far platform in the [52700 image](evidence/quartet-ice-crossing/52700.png), and she remains there during a 200-frame neutral probe. Compare the exact per-frame body and shadow data in `traces/52521-53440-actors.csv` and the saved native shadow trace. This demonstrates why *any* outlier is not sufficient to reject a trajectory; it does not establish an all-purpose landing or life oracle. Some other timing cases keep falling (for example P4 direction 64, delay 10), so a transient outlier alone is not proof of success either.

## Staggered route

With the other three pads neutral, four-frame jump pulses and no practice locks, the following native sequence puts all four characters visibly together on the far side in the [53240 screenshot](evidence/quartet-ice-crossing/53240.png). Endpoint action/position data and a subsequent 200-frame neutral probe also show the four player-associated slots remaining on the far side. These observations are stronger than endpoint candidate bytes alone, but they do **not** prove uninterrupted survival or hardware correctness.

| End frame | Moving pad | Direction | Jump starts at zero-based segment frame | Notes |
|---:|---:|---:|---:|---|
| 52700 | 4 (Trix) | 64 | 25 | Other pads neutral; P4 outliers 52554–52569 |
| 52880 | 3 (Goah) | 64 | 75 | P3 outliers 52812–52827 |
| 53060 | 1 (Stern) | 64 | 30 | P1 outliers 52940–52955 |
| 53240 | 2 (Dora) | 96 | 60 | P2 outliers 53145–53160 |

Each moving pad holds its direction throughout its 180-frame segment; pulse width is four frames. The frame-53240 neutral probe has four normal shadow Y readings at its sampled frames, with candidate damage/counter bytes all 2 at frame 53440. This probe's endpoint is **not** the same state as the frame-53440 forward continuation below.

The forward continuation moves from the far bank onto the next cave screen by frame 53440 and into the enemy encounter by 54040. Exact case names are `common64-p364-p24-s0-a2` (200 frames), `common64-p364-p40-s0-a2` (300 frames), and `common64-p364-p24-s5-a3` (300 frames). A further `common64-p364-p24-s5-a3` (300 frames) and `common96-p396-p24-s0-a2` (400 frames) reach the dark cave at 54740. Independently boot-replayed 53240, 53440, 54040 and 54740 states match the archived checkpoints; the 54740 boot replay has no late Starts, health or magic locks, or missing player-associated slots after frame 3200. Candidate damage bytes never hit zero and candidate counters remain 2 after joining, but both address interpretations remain unvalidated. Full native per-frame byte and shadow traces are archived. Two more exploratory segments and their checkpoints/images are saved at 55040 and 55340 under `probes/`; those two endpoints have **not** been independently boot audited.

The full boot trace has only four shadow-Y > 400 intervals after join, precisely the four jump intervals listed above, and no missing shadows through 54740. No claim of deathless/no-lock quartet **clear** follows: this is an intermediate cave checkpoint. The matched MAME/native Stern Stage 4 comparison is also unresolved. The historical MAME core, imperfect graphics, and unresolved reference-state differences remain qualified in the MAME reports.

## Finite searches and artifacts

`playtest-checkpoints/quartet/ice-crossing/` contains full boot timelines, per-segment inputs, native checkpoints, candidate-byte and shadow traces, neutral probes, and the actor CSV. `playtest-reports/evidence/quartet-ice-crossing/` contains endpoint screenshots. Matrices contain per-case summaries and ZIPs of exact inputs; candidate endpoints outside the selected sequence are not individually boot audited. All-frame shadow screens and endpoint bytes are exploratory, and the `quartet_single_jump.py` ground-like heuristic is not a validated landing detector. The 52520 grid comprised 108 quartet timing, 78 P4-only, and 120 P4 lane cases; all failed the original strict no-outlier filter, including the selected P4 crossing. Six 38-case single-pad grids explored subsequent approaches and alternatives. Split-pad continuation grids contain 128 cases apiece. These finite searches do not prove that other approaches are impossible.

To reproduce the principal crossing after `make -j4 prep`:

```
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/ice-crossing/boot-to-53240-crossing.txt --expected playtest-checkpoints/quartet/ice-crossing/checkpoints/53240.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/ice-crossing/boot-to-53240-crossing.txt --expected playtest-checkpoints/quartet/ice-crossing/checkpoints/53240.state --exe build/ga2_boot --counters --output build/recheck-53240-damage
python3 tools/quartet_shadow_trace.py --inputs playtest-checkpoints/quartet/ice-crossing/boot-to-53240-crossing.txt --expected playtest-checkpoints/quartet/ice-crossing/checkpoints/53240.state --exe build/ga2_boot --output build/recheck-53240-shadow
```

Frame 53240 input SHA-256 `4938aae4b7fdefe78a295e340d434de6dbd5e7c5b522436008a1096cd1dc3c2e`; state `07e51379025bb1768f3eecdf0302c1edddca2aca230cf2dafbf29176002f8ca3`; candidate damage trace `eb6d51c8107ebf282d21da05b023f8432bde867f6f7b4b7a7de9e94647e0834d`; shadow trace `74943ae07bccf73eacc1163eaf1abe38487675a2b1d307435ee9d4dd5fa066ca`. Frame 54040 input `431252560c9d7871529ccd26da0c518b797899971ee242500ea52ef46533052c`; state `c9d99f084445c1a32d22c16f336ad021db9db9d0f1d2487cd3eb4b86b85fe17c`; candidate damage trace `98775541eb1f8b158cb70e940e3609b45ffe6da4034504c6343b1d3fba37e8ff`; shadow trace `efb47fd0a98ea32e23138db51d1d36d408c59b4d4cba5f25fb316be348ab4a14`. Frame 54740 input `8aea5232621c89b44678ee053423f5741f3239bf8caad0a24f36a673e9bd46c3`; state `851eacc46c6bdf9c288ea04c65c07c4e43b9760a9cdd0c533dceaca86a735b91`; candidate damage trace `b33cd8a3ff5f11a837af45c8523c59341866355eb96268ac3e8e577dc7d61e38`; shadow trace `4edc7c8d0c99c2edea12eb867e8ceb47c1cc09b401fd6e9f47c19f8cd467d25a`. Traces are post-frame and in pad order; shadow values are unsigned 16-bit little-endian with 65535 for a missing slot. The CSV covers frames 52521–53440, and its action IDs and coordinates are raw native diagnostics, not independently established semantics.
