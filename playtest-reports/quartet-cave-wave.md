# Quartet no-lock cave-wave search

## Result and limitations

An alternative crossing and short segmented cave-combat route was independently replayed from boot through **frame 39320**. The replay exactly matches the archived native checkpoint, has no magic or health practice locks or late Start presses, and after frame 3200 has no missing player-associated slots, no zero candidate damage bytes, and candidate counters continuously equal to 2. These are provisional RAM indicators, not independently validated lives or HP. They do **not** prove continuous individual survival, a successful hardware-equivalent landing, or a full-game clear. The native/MAME Stern Stage 4 comparison also remains unmatched.

Exact inputs, every selected checkpoint, full boot trace, and 19 matrices containing 1368 exact exploratory inputs are under `playtest-checkpoints/quartet/cave-wave/`. Screenshots and JSON audits are in `playtest-reports/evidence/quartet-cave-wave/` and `quartet-cave-wave-*-audit.json`. Previous prefix and the distinct, earlier 36520 routes are documented in [quartet-cave-route.md](quartet-cave-route.md). Direction/pulse identifiers below describe fixed policies, with staggered magic enabled; exact per-frame inputs are authoritative.

## Reproduction

```
make -j4 prep
python3 tools/audit_quartet_replay.py --inputs playtest-checkpoints/quartet/cave-wave/boot-to-39320.txt --expected playtest-checkpoints/quartet/cave-wave/checkpoints/39320.state --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs playtest-checkpoints/quartet/cave-wave/boot-to-39320.txt --expected playtest-checkpoints/quartet/cave-wave/checkpoints/39320.state --exe build/ga2_boot --counters --output build/recheck-cave39320
```

Input SHA-256 `fcc18fb3ac5cf85183aed0d3b679db05de2d6356014d0f4437fe1b458227013c`, state `4d86fe7e1e8574d404f41f5ea6f8189025e6986a3aeb7481d81a1ccbdd5b9df0`, damage trace `d783480c5d3d49bfe09b2d282b2940db132033b6219b697d40c0e85e5181dfba`. Damage is interleaved four bytes per post-frame, pad order, from frame 1. Slot audit covers 3201–39320. Boot audits and traces were generated separately for every selected endpoint except 37920-alt, which was checked through the later frame-38120 boot replay.

## Route

| Frames | Selected action | Endpoint |
|---|---|---|
| 35520–35920 | `d64-p24-w4-s0` | alternate gap approach |
| 35920–36520 | `d16-p24-w8-s0` | cave gap/room transition |
| 36520–36820 | `d96-p60-w4-s5` | next cave combat room |
| 36820–37120 | `d64-p24-w4-s0` | cave combat |
| 37120–37520 | `d128-p24-w4-s5` | cave regroup |
| 37520–37920 | `d80-p24-w4-s0` | alternate wave approach |
| 37920–38120 | `d64-p24-w4-s0` | cave wave |
| 38120–38320 | `d96-p40-w4-s0` | cave wave |
| 38320–38520 | `d128-p24-w4-s5` | cave wave |
| 38520–38720 | `d64-p24-w4-s0` | further cave wave |
| 38720–38920 | `d80-p24-w4-s0` | sole qualifying endpoint of 72 |
| 38920–39120 | `d16-p40-w8-s5` | sole qualifying endpoint of 72 |
| 39120–39220 | `d80-p24-w4-s0` | 24/72 qualifying endpoints |
| 39220–39320 | `d96-p24-w4-s5` | 4/72 qualifying endpoints |

At 39320, 0/72 100-frame fixed pulse trials met endpoint candidate-byte criteria. These filters do not establish a clear or exclude other control strategies. Earlier from 39120, 0/72 200-frame trials qualified, but 24/72 at 100 frames did, and segmenting found a way forward. A separate 37920 approach had 0/72 300-frame endpoints, while an alternative approach gave 6/72 at 200 frames. The complete matrices and branch source states are archived so further searches can be resumed without confusing the different frame-37920 states.

At frame 36520, individual pad-differential probes changed 219/219/219/219 of 220 comparable frames; at 39120 the numbers were 192/198/51/198. These measure probe sensitivity only, not uninterrupted control or survival. The repeated trace SHA for the two different 36520 routes represents the same candidate-byte sequence, not the same entire machine state.

The uninterrupted quartet no-lock clear remains unfinished; the previously completed Fin route used documented practice locks.
