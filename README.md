# Golden Axe: The Revenge of Death Adder — static recompilation starter

This targets the Sega System 32 arcade `ga2` set in `ga2.zip`. It is **not** a port of the Sega Genesis game *Golden Axe II*. The current milestone is a headless native reset-path smoke test, not a playable build.

## Build and run

Requirements: Python 3, GNU Make 4.3+, and a C++20 compiler (GCC or Clang). No third-party packages are needed.

```sh
make run
make test
```

To use another local copy of the same ROM revision, pass `ROM=/path/to/ga2.zip`. Other revisions are not supported yet. The generated C++ and `build/program.bin` are local build outputs; the executable reads the image for data accesses, not for opcode dispatch. Run it from the repository root. `make clean` removes the build output.

Expected output:

```text
Executed 150353 native V60 operations
Stopped at 0x1330ec: opcode 0x38
SBR=0x100000 SP=0x20fefc R25=0x208000 R10=0x1005a8
```

## How it works

1. `tools/recompile.py` checks the four main CPU chips by size and SHA-1, then assembles the 2 MiB program region with the board's interleaving and mirrors.
2. The lifter starts at the V60 reset PC (`0xfffff0` on the 24-bit bus) and follows reachable fallthrough and branch targets. It emits native labels and branches, including the backward `DBR` edges in the two initialization loops. The runner has an instruction budget to bound loops.
3. The runtime models program ROM, mirrored work RAM, and the interrupt control register bytes used by this reset path. It counts and discards writes into the board's unmapped `0xe00000` window. Interrupt scheduling and delivery are not modeled.
4. The first two loops write 16 bytes to unmapped space and 12 bytes to interrupt control. `RETIS` then restores the guest PC and PSW and selects the new stack bank. The runner executes the startup delay, calls two work-RAM clearing loops, and reaches initial I/O configuration writes. Calls push real guest return addresses; returns dispatch only to statically translated continuations.
5. The next instruction is a `NOTB` that reads the service-input port. The runtime records the initial 315-5296 and 8255 register writes but does not implement either device's input or output behavior. `--check` seeds and verifies both cleared RAM ranges and checks stack banking, return state, interrupt control, and the I/O writes.

The ROM layout and instruction semantics were cross-checked against MAME's [System 32 driver](https://github.com/mamedev/mame/blob/master/src/mame/sega/segas32.cpp) and [V60 core](https://github.com/mamedev/mame/tree/master/src/devices/cpu/v60). The tests cover chip layout and validation, reset mirroring, jump following, PC-relative addressing, and cycle detection.

## Next milestone

Implement the 315-5296 service-input behavior and translate the service-test branch, then continue through the remaining board initialization. A verified title or service menu also needs video output, input, and enough interrupt and protection-device behavior to reach the corresponding game code. This build does not show a menu or render frames.
