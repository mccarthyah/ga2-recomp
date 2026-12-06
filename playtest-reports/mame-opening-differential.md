# Native/MAME opening differential: align the game timer first

## Result

The first apparent player divergence in a new opening combat comparison was **not established as a native bug**. It followed an earlier enemy decision made using different values of a game-internal timer. Adjusting only the reference Coin and Start inputs by 576 frames aligned that timer and eliminated the observed player and enemy mismatches in the tested window. This is a concrete improvement to the comparison setup, not a production-runtime fix.

With the adjusted reference inputs, the P1 object and the first encountered enemy's slot 8 and associated slot 9 matched at every one of 401 samples in each of five tests (neutral, right, up, jump, and attack). Two longer, continuously moving attack/jump tests matched the P1 object for **4501** samples each; however, the P1 handler became zero at offsets 2645 and 2495 respectively, so much of the later equality is not evidence of active gameplay or survival. In the sampled RAM region from `0x2000a0` through `0x209fff`, divided into the 255 slot-sized blocks used by the native diagnostic, only block 118 ever differed in those aligned tests; it already differed at baseline. Some blocks can overlap non-object data and equality does not establish that any slot is active.

**This is not full machine-state equality or hardware validation.** Native frame 1519 and reference frame 4019 have matching P1 bytes and the same selected timer after adjustment, but still differ in 58 of 65,536 work-RAM bytes at baseline. The implementations boot differently, use an empirical one-frame frontend input shift, and have other unmeasured CPU/device state. The reference is pinned MAME 2003-Plus, not hardware; its historical `ga2j` label differs from the supported modern set, though all 19 chip hashes were checked. It has known imperfect graphics and experimental telemetry. There is still no matched Stage 4 comparison.

## The divergence and the control experiment

The [earlier opening alignment](mame-opening-alignment.md) compared 82 frames of P1 jump behavior. Extending its same boot inputs to 401 samples and holding Right gives this sequence:

| Comparison | First mismatch | Observation |
| --- | ---: | --- |
| Enemy slot 8 | offset 88: native 1607 / MAME 4107 | Enemy action byte changes differently. |
| P1 object | offset 108: native 1627 / MAME 4127 | Native is hit while reference is not; the first changed P1 bytes include `0x2000de` and `0x200110`. |

The P1 and enemy slot 8 bytes agree before those respective offsets. Instruction traces around the first enemy mismatch show the same code path through `0x0732b1` and `0x09aa48`, but `0x09aa50` adds the 16-bit game value at `0x20ad00`: native reads `0x03b3`, MAME reads `0x0173`. Both read the same `0x08` from `0x20ad0b` at that instruction. The resulting ROM-table indices differ (`0x0bb3` and `0x0973`), and the code selects different branches at `0x0732c1`: native `0x074ad5`, MAME `0x074ade`. These are observed guest instructions and values, not a claim about hardware RNG.

As a **diagnostic intervention only**, a separate native binary substitutes `0x0173` for that one operand at `0x09aa50`, for the selected object at native frame 1607. It changes neither the production runtime nor saved checkpoints. Enemy slot 8 then matches reference until offset 101 rather than 88, and the first P1 mismatch moves from offset 108 to 306. That supports the timer-dependent branch as the cause of the *initial* player divergence; it does not explain all subsequent differences. Both instruction-traced builds produced byte-identical sampled RAM to their respective uninstrumented runs over the 401-frame window, which checks that these finite traces did not change that output.

A non-invasive timing adjustment is stronger for further comparisons: move the reference Coin from frames 1801–1810 to 1225–1234 and Start from 1901–1910 to 1325–1334. At the paired baseline, `0x20ad00` is then `0x035c` on both sides. The rest of the experimental inputs retain the prior one-frame phase adjustment: a native action beginning on frame 1521 is supplied to the reference starting at frame 4020. This is a measured alignment for these runs, **not** a justified global timing change.

| Reference Coin/Start shift | Baseline differing work-RAM bytes | First P1 mismatch, 401-sample Right test | First slot-8 mismatch |
| ---: | ---: | ---: | ---: |
| 0 | 128 | 108 | 88 |
| -576 | 58 | none | none |

The unmodified pinned MAME core and telemetry-patched core also produced identical RGB captures at all 21 sampled frames 4000–4400 for the shifted Right input. This finite video control does not prove the telemetry build is behavior-neutral in all situations or that MAME's rendering matches native.

## Reproduce and artifacts

Prepare the pinned clean and telemetry builds, local reference ROM, and native build as described in [opening alignment](mame-opening-alignment.md#reproduce-the-opening-alignment). Then run:

```sh
python3 tools/mame_opening_differential.py --source build/mame2003-plus \
  --experimental-source build/mame2003-telemetry --rom build/mame-rom/ga2j.zip \
  --exe build/ga2_boot --output build/diff-original --cases right --frames 401
python3 tools/mame_opening_differential.py --source build/mame2003-plus \
  --experimental-source build/mame2003-telemetry --rom build/mame-rom/ga2j.zip \
  --exe build/ga2_boot --output build/diff-aligned --reference-start-shift -576 \
  --cases neutral right up jump attack --frames 401
python3 tools/mame_opening_differential.py --source build/mame2003-plus \
  --experimental-source build/mame2003-telemetry --rom build/mame-rom/ga2j.zip \
  --exe build/ga2_boot --output build/diff-combat --reference-start-shift -576 \
  --cases advance-fight advance-jump --frames 4501
```

All outputs must be new directories. The tool verifies the pinned source, exact telemetry patch, ROM chip hashes and seed, uses separate fresh reference NVRAM per case, and records core/executable/host/ROM/seed/input hashes. It compares P1 and the 255 slot-sized RAM blocks post-frame. Uncompressed full 64 KiB RAM traces remain in ignored `build/`; compressed slot-region traces, exact inputs, baseline RAM, compact P1 and slot 8/9 traces, and summaries are in [opening-differential](../playtest-checkpoints/reference/mame2003-plus/opening-differential/). This is about 61 MiB of recorded evidence. The [diagnostics](../playtest-checkpoints/reference/mame2003-plus/opening-differential/diagnostics/) include compressed instruction traces, intervention object samples, clean-core images, hashes, and explicitly experimental patches. The reference trace patch is applied only on top of the telemetry checkout; the native trace patch is applied to a disposable source copy.

To reproduce the one-read intervention after `make prep test` (it modifies only a disposable generated file):

```sh
mkdir -p build/timer-intervention
cp build/reset.cpp build/timer-intervention/reset.cpp
patch -p1 -d build/timer-intervention < tools/reference-patches/native-one-read-timer-intervention-experiment.patch
c++ -O0 -std=c++20 -Isrc -Ibuild -c build/timer-intervention/reset.cpp -o build/timer-intervention/reset.o
c++ -O2 -std=c++20 -Isrc -Ibuild src/main.cpp build/timer-intervention/reset.o -o build/timer-intervention/ga2_boot
D=playtest-checkpoints/reference/mame2003-plus/opening-differential/unaligned/right
GA2_RAM_DUMP=1518:1918 GA2_RAM_DUMP_PATH="$PWD/build/timer-intervention/ram.bin" \
  build/timer-intervention/ga2_boot --play-stream --eeprom ga2-settings.bin.txt < "$D/native-input.txt" > /dev/null
```

The resulting 401 post-frame work-RAM samples contain the archived intervention P1/slot 8/slot 9 bytes. The one-read patch is a diagnostic, **never a runtime fix**.

## A remaining mismatch traced to a shared counter

One of the remaining baseline differences is `0x20ac30`: native bytes `05 00 00 00`, reference `16 00 00 00`. The translated instruction at `0x1015fc` copies four bytes from `0x701f10` into that work-RAM location. Separate instrumented runs of the aligned Right input observed that instruction reading `05 00 00 00` in native at work counter 316 and `16 00 00 00` in MAME at work counter 1317. The sampled baseline retains those respective values. Native's baseline checkpoint has `1e 00 00 00` at `0x701f10`: the shared bytes have continued changing since the copy, so comparing their baseline value directly to the older work-RAM copy would be wrong.

Reference maps `0x700000`–`0x701fff` to RAM shared with the Z80; native models this RAM but does not run the Z80. That missing CPU remains a known implementation gap. However, for this particular mismatch, the reference trace observed the **V60** updating the watched counter at `0x100775`, including `15→16` before the copy, and observed **no Z80 writes to offsets `0x1f10`–`0x1f17`** over the recorded boot and 401-frame comparison. The trace does not cover Z80 reads or other addresses. Instrumented and uninstrumented runs produced identical sampled work RAM over the comparison window, but that is not a complete state or hardware check. The evidence points to an earlier boot/counter phase difference, not a demonstrated sound-CPU defect; we have not changed the runtime to force the values to match. Exact [access traces and diagnostic patches](../playtest-checkpoints/reference/mame2003-plus/opening-differential/diagnostics/) are retained.

Next, account for the other baseline bytes and CPU/device state, then seek the first difference under comparable active gameplay. Longer matching runs alone, especially after the player object vanishes, do not establish correctness. Do not globally alter the native random register, timer, or frame timing to force this one comparison to match.
