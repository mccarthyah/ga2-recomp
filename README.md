# Golden Axe: The Revenge of Death Adder — static recompilation starter

**Resuming playtests:** start with the [playtest status and recovery handoff](PLAYTEST_STATUS.md) for tested coverage, missing artifacts, reproduction steps, and outstanding work.

**Browser prototype:** see [browser play, replay, and GitHub Pages instructions](docs/browser.md). It uses a locally supplied ROM, supports live controls and recorded Stage 5 replay legs, and remains experimental. The historical progress notes below include earlier limitations; see the [playtest report](playtest-reports/coop-scene4.md#stage-5-completion-matrix) for the latest Stage 5 matrix.

This targets the Sega System 32 arcade `ga2` set in `ga2.zip`. It is **not** a port of the Sega Genesis game *Golden Axe II*. The experimental native and browser builds support live play; the Stage 5 roster matrix has been verified with practice locks. A continuous four-player run from boot remains unverified.

## Build and run

Requirements: Python 3, GNU Make 4.3+, and a C++20 compiler (GCC or Clang). No third-party packages are needed.

```sh
make run
make test
```

To use another local copy of the same ROM revision, pass `ROM=/path/to/ga2.zip`. Other revisions are not supported yet. The generated C++ and `build/program.bin` are local build outputs; the executable reads the image for data accesses, not for opcode dispatch. Run it from the repository root. `make clean` removes the build output.

Expected output:

```text
Executed 178609 native V60 operations
Stopped at 0x130178: opcode 0xdc
SBR=0x100000 SP=0x20fef8 R25=0x208000 R10=0x1005a8
EEPROM command bits: 9; DI bits: 0x1bf; first port sample: 0x7f
Settings checksum: computed 0x1f37; saved 0x0
```

## Verify and prepare the ROM set

The Python toolkit works without a C++ compiler, including on Windows:

```sh
python tools/prep_ga2.py ga2.zip --verify-only
python tools/prep_ga2.py ga2.zip --output build/roms
```

On systems with GNU Make, `make verify` and `make prep` are shortcuts. The
manifest is pinned to the [MAME System 32 driver revision][mame-driver] and
checks the size, CRC32, and SHA-1 of all 19 chips in the World, Rev B set.
The archive is read directly and is not modified. `build/roms/report.json`
records source provenance, chip placements, ROM windows, reset bytes, and
hashes of the generated images. The images are:

| Image | Contents |
| --- | --- |
| `ga2_v60.bin` | 2 MiB V60 program region, shared with the native lifter |
| `ga2_v25.bin` | Raw 64 KiB NEC V25 protection ROM |
| `ga2_v25_data.bin` | V25 address lines unscrambled; opcode bytes still encoded |
| `ga2_z80.bin` | Raw 64 KiB Z80 program ROM |
| `ga2_sound.bin` | 4 MiB sound ROM region with program reloads and sample banks |
| `ga2_tiles.bin` | 4 MiB tile ROM region |
| `ga2_sprites.bin` | 16 MiB sprite ROM region in canonical ROM-load byte order, before host endianness conversions |

### Mapping corrections

- `ic17` and `ic8` each repeat four times, consecutively, starting at `0x000000`
  and `0x080000` respectively. They are not even/odd lanes. `ic18` and `ic9`
  are the even and odd lanes at `0x100000`; that pair repeats at `0x180000`.
- The bus window `0xf00000–0xffffff` aliases the **first** MiB of the region.
  The V60 fetches an instruction at `0xfffff0` (region offset `0x0ffff0`), not
  a pointer. Its bytes `d6 f3 06 05 10 00` decode as `JMP 0x100506`.
- MAME configures `ga2_opcode_table` on the **NEC V25**, not the V60. No
  V60 decryption is applied. The toolkit preserves the raw V25 ROM and
  separately prepares the address-unscrambled data view. The V60 side of the MB8421 dual-port RAM is at `0xa00000–0xa00fff`
  on the low byte lane, not in work RAM. The V25 side maps at
  `0x10000–0x1ffff` in its own address space.

[mame-driver]: https://github.com/mamedev/mame/blob/8cbf055b65859b7c60bc82f233dfdd0d2b3d9c06/src/mame/sega/segas32.cpp

### Reference baseline (not yet captured)

With a local MAME installation and the archive in the repository root, start
with `mame -rompath . -verifyroms ga2`, then `mame -rompath . ga2 -debug` to
capture the V60 reset and early I/O trace. Record the MAME version, ROM revision,
and input settings with any trace. The reset smoke test currently checks
expected landmarks; it is not MAME lockstep.

[arcade-decomp](https://github.com/cheviman/arcade-decomp) documents a V60
frontend and `s32ref`; it is a candidate for reference tooling, but has not
been built or adapted for `ga2` here. [Model 1 Recomps](https://github.com/svera/model1-recomps)
is a reference for a different Sega board, not a drop-in System 32 runtime.
Windows with C++/CMake and SDL3 is a candidate host target; the current native
smoke-test build still uses Make and has no graphical frontend.

## How it works

1. `tools/recompile.py` checks the four main CPU chips by size, CRC32, and SHA-1, then assembles the 2 MiB program region with the board's interleaving and mirrors.
2. The lifter starts at the V60 reset PC (`0xfffff0` on the 24-bit bus) and follows reachable fallthrough and branch targets. It emits native labels and branches, including the backward `DBR` edges in the two initialization loops. The runner has an instruction budget to bound loops.
3. The runtime models program ROM, mirrored work RAM, and the interrupt control register bytes used by this reset path. It counts and discards writes into the board's unmapped `0xe00000` window. Interrupt scheduling and delivery are not modeled.
4. The first two loops write 16 bytes to unmapped space and 12 bytes to interrupt control. `RETIS` then restores the guest PC and PSW and selects the new stack bank. The runner executes the startup delay, calls two work-RAM clearing loops, and reaches initial I/O configuration writes. Calls push real guest return addresses; returns dispatch only to statically translated continuations.
5. The runner now reads the 315-5296 service port in its idle configuration, inverts and masks the result, and stores it in work RAM. MAME 0.289 reported a low byte of zero after both instructions with controls released. Other input behavior remains unimplemented. `--check` seeds and verifies both cleared RAM ranges and checks stack banking, return state, interrupt control, and the I/O writes.

The ROM layout and instruction semantics were cross-checked against MAME's [System 32 driver](https://github.com/mamedev/mame/blob/master/src/mame/sega/segas32.cpp) and [V60 core](https://github.com/mamedev/mame/tree/master/src/devices/cpu/v60). The tests cover chip layout and validation, reset mirroring, jump following, PC-relative addressing, and cycle detection.

## Next milestone

The native path now executes the I/O control read-modify-write and the early sound shared-RAM routines, then loads all 64 words from a read-only 93C46 model seeded with the ROM's `S32A` settings template. The first port sample (`0x7f`) and first word (`0x3353`) match the Windows MAME 0.289 observations. The rest of the template has not been compared to that installation's NVRAM. The built-in seed overlays EEPROM word 2 with `0xfc9f` from the board ROM, matching the reference reading and skipping the board-word update. The game then checks the settings checksum and the built-in seed takes the mismatch branch, copying the ROM defaults into RAM and stopping at an untranslated `0xdc` at `0x130178`. A captured settings image is needed to compare the reference checksum path. EEPROM programming and persistence are not implemented. The sound RAM is modeled, but the Z80 does not run. A verified title or service menu also needs video output, input, and enough interrupt and protection-device behavior to reach the corresponding game code. This build does not show a menu or render frames.

### Capture the Windows reference trace

MAME 0.289 on Windows has been reported to verify `ga2.zip` and reach attract
mode. To capture the early boot trace, run from the project folder in PowerShell:

```powershell
.\tools\capture-mame-trace.ps1
```

The script checks project subfolders `mame` and `name` for `mame.exe`; override
with `-MameDir .\other-folder` if needed. Dismiss any MAME startup prompt,
then close MAME when the debugger stops at `001330EC`. Send
`build/mame-reference/ga2-v60-reset.log.txt` or the debugger error if it does not
stop there. No ROM upload is needed. The capture script has not yet been
run against the Windows installation.

For the EEPROM checkpoint, use `-StopPc 1301c7`. At the breakpoint, enter
`s`, then `print r0 & ff` in the MAME debugger and record the result. The
trace for this run is `build/mame-reference/ga2-v60-1301c7.log.txt`.

To capture the settings used by MAME, pause at `1300bc` with the V60 focused
and enter `save ga2-settings.bin.txt,20b300,80` in the MAME debugger. This saves
just the 128 bytes the game read into work RAM, not the ROM. The capture
script runs MAME in `build/mame-reference`, so look for the dump there.
To replay it, run `./build/ga2_boot --eeprom build/mame-reference/ga2-settings.bin.txt`
from the repository root after `make`. The native runner does not write back
settings to the dump.

A reference dump from MAME 0.289 passed the native settings checksum and
reached `0x1331c3` in both MAME and the native build. The native runner now
continues through the first video and mixer register copies. MAME 0.289
also reached `0x1307ec` and then `0x13368b`. The native runner now passes
both checkpoints and initializes sprite control and sprite-list RAM. MAME
also reached `0x130ac8`. With the captured settings, the native runner now
completes the initialization loop beginning there. MAME's Windows batch
run confirmed all five checkpoints through `0x130582`. The native run now
passes that checkpoint, reads idle controls through the 8255 mode-0 input
path. MAME also reached `0x1333cc`. The native runner now passes that checkpoint,
executes the next input-state update and interrupt timer register writes,
and reaches `0x13353b`, also confirmed by MAME. The latest native run passes
that checkpoint and `0x1335bb` (also confirmed in MAME). The captured-settings
run now reaches `0x1009e3` after 257,163 instructions, where it first reads
the V25 protection response at `0xa00100`. It now reads V25-initialized shared
RAM, passes all 48 byte comparisons, sets the interrupt-enable PSW bit,
and returns from the protection check. Native boot now takes the vblank interrupt, exits the poll, and stops at
`0x138068` after 12,580,011 lifted operations, after completing the sprite
command setup path reached via the MAME-confirmed `0x13299b`.
The native runner takes the guarded call from `0x138068` to the trace-confirmed
`0x1380b0` and completes its object setup routine. Native diagnostics
show 67 poll exits, 69 vblank-start IRQ deliveries, and an update counter of 64.
The earlier two-million-operation stop sampled an active polling loop, not a hang. The traced indirect calls are
statically dispatched: `0x100aea` to `0x100cc4`, and `0x100aec` and `0x100b0f`
to `0x100d04`. Each call checks its runtime target against the ROM table entry. The 8255 handshake modes are not modeled.
The partial renderer uses the guest video registers and RAM.
Sprite status reads and renderer-side latching are not modeled. The dump is not
tracked. The built-in seed still takes the separate checksum-mismatch path
shown above.

### Run breakpoints unattended in PowerShell

```powershell
.\tools\capture-mame-trace.ps1 -Batch -StopPc 130582
.\tools\capture-mame-trace.ps1 -Batch -Checkpoint 1331c3,1307ec,13368b,130ac8 -StopPc 130582 -Trace
```

Batch mode uses MAME's Windows debugger frontend, which may briefly open a
window but does not require interaction. It records a startup marker and a
marker when each address is reached, and quits automatically at `-StopPc`, and reports `HIT`
or `NOT HIT` for each address. `-Checkpoint` adds observations in the same
run; they are not checked for order and must occur before the final stop.
Add `-Trace` to retain the V60 instruction log. Each run writes new artifacts
under `build/mame-reference`, with the same working directory and NVRAM lookup
as the interactive capture. A missing breakpoint, MAME error, or timeout
makes the script fail. Adjust `-EmulatedSeconds` or `-TimeoutSeconds` if needed.
Without `-Batch`, the script still pauses for interactive debugger commands.

For routine checks after pulling the branch, use the same command every time:

```powershell
.\tools\capture-mame-trace.ps1 -Latest
```

`-Latest` selects the confirmed checkpoints and the current native stop PC
from `tools/boot_checkpoints.json`. It needs no native compiler on Windows.
The batch artifacts include a machine-readable `result.json`; send that file
or the console output. The candidate is not promoted to confirmed until it
has been observed in MAME. This checks reachability, not CPU lockstep.

On a machine with the native build, the same plan can verify the native side
using a local settings capture (not tracked):

```sh
make
python3 tools/check_native_checkpoint.py build/mame-reference/ga2-settings.bin.txt
```

The current latest plan also saves `v25-shared.bin.txt` at the final breakpoint:
96 bytes of the V60 bus window starting at `0xa00100`. This includes both
byte lanes; the protection device is wired to the low lane. It is a reference
snapshot for validating the V25 implementation, not a native runtime input.

### Analyze the V25 wake-up routine

```sh
python3 tools/ga2_v25.py --capture path/to/v25-shared.bin.txt
```

The analyzer checks the V25 reset far jump (`0xffff0` to `0x00400`) and
recognizes the encoded copy routine at `0x00504`: it copies 48 bytes starting
at `0x0051d` to `ES:0080`. The MAME snapshot matched all 48 expected low-lane
bytes and all 48 disconnected high-lane bytes. The uploaded instruction trace confirms a peripheral setup call, a shared-RAM
clear, two ROM-to-RAM copies, and an idle loop at `0x00422`. The native build
statically lifts the shared-RAM effects at build time from the verified V25 ROM
and runs them before the V60. It does not model the internal peripheral writes,
concurrent timing, or V25 interrupts. No reference dump is used for V25 startup.

The verified V25 startup prefix sets `SS:SP` to `1000:0800` and calls
`0x00424`. To capture the instructions actually executed between reset and
V60's shared-RAM read, run `capture-mame-trace.ps1 -Latest -TraceV25` on
Windows. This saves `ga2-v25.log.txt` in the printed batch artifacts directory;
it does not require another manual debugger session.

### Trace the boot poll exit

```powershell
.\tools\capture-mame-trace.ps1 -Batch -Checkpoint 13350b -StopPc 13350d -Trace -TraceFromPc 13350b
```

This traces the V60 from the first hit of the polling branch through its exit,
without tracing the earlier boot. The artifact is `ga2-v60.log.txt`.

The Windows reference trace confirms timer IRQ `0x44` at `0x100750`,
then IRQ `0x40` at `0x1005a8`. The latter clears bit 0 of `0x20ac08`
at `0x1005ae`, completes the handler, and resumes the poll, which exits
at `0x13350d`. The native build now schedules vblank and both timer sources, applies the
board mask and priority, and dispatches to statically lifted handlers. It
reaches the poll exit via the vblank handler, not a synthetic flag clear.
Timing uses an estimated eight V60 clocks per lifted operation and does not
reproduce the reference IRQ arrival order. It is not cycle-accurate.

Uploadable traces and snapshots end in `.txt`. Files ending in `.bin.txt`
remain raw binary; do not open and resave them in a text editor.

When using `-TraceFromPc`, the final breakpoint is ignored until the trace
starts, so an earlier visit to the same stop address cannot end the capture.

### Dump the native text plane

```sh
./build/ga2_boot --eeprom path/to/ga2-settings.bin.txt --dump-text build/ga2-text.ppm
```

The optional 416×224 PPM is drawn from the guest's live text tilemap, packed
character data in video RAM, and palette RAM at the native stop. It is a
standalone plane diagnostic, not composited video: transparent pixels are
black, and layer enables, color offsets, blending, and sprite/background
composition are not applied. The captured-settings run currently yields 322
nontransparent pixels in the earlier `0x1008ab` snapshot. This does not establish a rendered title
screen or menu.

### Play the opening of Scene 1 (native Windows)

Requires CMake 3.20+, Windows Python 3.10+, and a C++20 compiler. For MSVC,
install Visual Studio 2022 or its Build Tools with **Desktop development with
C++** (VS Code alone does not install the compiler). Keep `ga2.zip` at the repo
root and your existing EEPROM capture at `build/ga2-settings.bin.txt`.

From PowerShell in the repo root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\play-native.ps1
```

This builds `build/native/ga2_boot.exe`, prepares the ROM data and launches the
same browser frontend without WSL. The execution policy applies only to that
PowerShell process. Open **http://127.0.0.1:8765/**. Click **Boot game**, then
press **Enter** at Player Select to confirm Stern. Use **arrows** to move and
**Z/X/C** for the action buttons. Add `-Test` to the command to run CTest and
the movement replay instead. `-Eeprom` accepts a different capture path.

For LAN play add `-ListenAddress 0.0.0.0` and browse to the Windows PC IP on
port `8765`. Native Windows play does not need a WSL port forward, but Windows
Firewall may still block inbound access. Only expose it to trusted devices:
the browser frontend has no authentication and shares one session.

### Play the opening of Scene 1 (Linux / WSL)

From the repo root in Ubuntu/WSL, with `ga2.zip` and your initialized 128-byte
`ga2-settings.bin.txt` capture:

```sh
make -s && make -s prep && python3 tools/play_ga2.py build/ga2-settings.bin.txt
```

Open **http://localhost:8765** in your Windows browser. Click **Boot game**;
the launcher inserts a credit and starts P1 automatically. At **Player Select**,
press **Enter** to confirm Stern. After the *Rescue the villagers!* intro,
use the **arrow keys** to move and **Z/X/C** for the three action buttons.
**5** inserts another coin. Ctrl+C in the WSL terminal stops the launcher.
This browser frontend uses Python’s standard library and the native binary;
it does not require SDL, MAME, or GitHub CLI once built. The browser polls one
estimated guest frame per request. This is a single-session local preview.

To verify that movement comes from the guest, run the same selection twice:

```sh
python3 tools/check_native_play.py build/ga2-settings.bin.txt --dump build/ga2-scene1.ppm
```

The replay compares Stern’s rendered position at the same frame with no input
and with Right held. The tested route is the default Stern selection into the
opening of Scene 1, not a full-stage clear. Later code and other character paths
may still stop at untranslated instructions or callbacks. The build is silent
and timing and video are not hardware-accurate.

### Dump a partial video composition

```sh
make prep
./build/ga2_boot --eeprom path/to/ga2-settings.bin.txt --dump-tiles build/ga2-tiles.ppm
```

This diagnostic composites the guest backdrop, text, NBG0–3, bitmap and the live
sprite list. It implements display blanking, tile and bitmap clipping, RGB
offsets, and partial layer blending and sprite shadow drawing. It does not model
sprite buffering; grayscale offsets are approximate. Individual configurations
have been compared against an older MAME core, but this is not a generally
pixel-verified or hardware-accurate renderer.

### Exercise coin input locally

Add `--coin-test` to the captured-EEPROM run to pulse the board’s active-low
P1 coin and start lines on delivered vblanks 310–311 and 315–316, respectively.
The coin pulse produces the guest-rendered `PRESS START BUTTON` and `Credit 1`.
The scripted Start reaches Player Select and runs 861 guest updates before
reaching the 40,000,000-operation diagnostic budget at `0x132ca4`. It does not
confirm the character; use `check_native_play.py` for that end-to-end path.
To check the coin-only path, run
`python3 tools/check_native_checkpoint.py path/to/ga2-settings.bin.txt --coin-test`.

### Automated Scene 1 playtesting

After building and preparing ROMs, run this from PowerShell (no browser needed):

```powershell
py -3 tools/stress_native_play.py build/ga2-settings.bin.txt --runs 8 --frames 4000
```

On Linux or WSL use `python3` instead of `py -3`. Each seed selects Stern and
tries different movement, attacks, jumps, and magic. On a guest stop it saves
`replay.txt` (inputs, failing frame and diagnostic) and `last-frame.png` (the
last successfully rendered frame) under `build/playtest/`. It continues with
subsequent seeds and returns exit code 1 if any run stopped. Upload the
`replay.txt` to report a stop; keep the PNG to inspect locally.

To reproduce a report, pass `--replay path/to/replay.txt` and use the same
EEPROM and build. With a newer build, rerunning that report checks whether the
previous failure is gone. This is a bounded input explorer, not a bot that
understands the stage; it may get stuck or die. There is no invincibility mode
or automatic detection of a guest that stops progressing but still emits frames.

For a batch, upload only `build/playtest/ga2-debug.txt`: it collects one
replay per distinct stop, including callback targets, and counts duplicates.
`--replay` accepts this bundle as well as individual reports. Save or upload
it before starting another batch, which replaces the bundle.

For manual browser play, click **Download debug report** if the guest stops,
then upload the downloaded `ga2-debug.txt`. It records the input sequence
since **Boot game**, including the input that hit the stop. Download it before
restarting. Neither report includes ROM or EEPROM bytes.

To share an automated batch through Git instead of uploading an attachment,
add `--publish`:

```powershell
py -3 tools/stress_native_play.py build/ga2-settings.bin.txt --publish
```

This explicitly publishes input sequences and stop diagnostics to the project
branch. It commits only `playtest-reports/ga2-debug.txt` (never ROMs, EEPROM,
screenshots, or other staged paths) and pushes the active GA2 branch. It refuses
to publish from another branch or overwrite uncommitted changes to that report.
A batch with no stops leaves any previously published report alone. Private
local testing remains the default. After a successful push, send the commit
hash or just say the report was pushed.

For a fixed combat route instead of random inputs, use
`--forward-combat --frames 4200 --snapshots 1400 2200 3000 4199`.
Snapshots replay the exact inputs to the requested frames and save PNGs under
`build/playtest/` (or `--output`). This route reaches combat but later returns
to character selection; a successful process exit does not mean a stage clear.

### Audit indexed V60 dispatch

The optional, read-only audit uses the independent V60 disassembler in
[arcade-decomp](https://github.com/cheviman/arcade-decomp). Tested with its
commit `0eeade922c0bbc0272ab96de46c55ad37549189a`. No external code is needed
for the native build.

```sh
python tools/audit_v60_tables.py ga2.zip --arcade-decomp /path/to/arcade-decomp
```

It scans for PC-indexed JMP/JSR encodings followed at their computed base by
runs of BR16 entries, decodes the destinations, and compares the entries
with GA2's existing static lift. It is a candidate finder, not a reachability
analysis: a pattern can occur in data or a ROM mirror, and adjacent branch
runs need not belong to the same table. Negative indices are included only
where the existing lift establishes them. Register-indirect object callbacks
(such as `0x132945`) and tables of absolute pointers are not covered. Review
candidates against execution traces or static references before lifting them.

Add `--handler-stores` to look for instructions that write a literal address
or a PC-relative `MOVEA` address to displacement `+2`. The audit first decodes
`JSR [2[R20]]` at `0x132945` to confirm the dispatcher field. The report flags
stores that use `R20` and destinations already in the lift. A store using the
same displacement is not proof that the destination object reaches this
particular dispatcher. This pass does not follow values through registers or
prove that the store itself is reachable; it never adds targets automatically.

To focus the audit on new object handlers written by code already discovered
by the GA2 lifter:

```sh
python tools/audit_v60_tables.py ga2.zip --arcade-decomp /path/to/arcade-decomp \
  --handler-stores --generated build/cmake-linux/generated/reset.cpp --new-object-handlers
```

Use `reset.cpp` from a current build. This filters for writes to `R20 + 2`
at sites in the generated C++ that the lifter can decode. It does not prove
those writes execute during play or that their targets return through the
object dispatcher. No candidate is added to the native build automatically.

For a diagnostic replay, set `GA2_TRACE_HANDLER_WRITES=1` in the environment
before starting the native executable or playtester. On an object dispatcher
stop, a `Matching object handler store` line identifies the last observed
32-bit write through `R20 + 2` to the same slot, if its value still matches.
This is a provenance hint, not a full memory trace: it can miss writes made
through a different register, partial writes, or writes through a RAM mirror.
The trace is off by default.

### Practice checkpoints

In the browser, boot and play normally. Click **Mark practice checkpoint**
before an encounter, then **Retry checkpoint** after a failed attempt or guest
stop. The launcher remembers one checkpoint until it exits (marking again
replaces it). Retry starts a fresh guest and replays the saved inputs without
rendering intermediate frames, so late checkpoints can take a few seconds.
Inputs after the checkpoint are discarded from the new attempt's replay.
This does not change health, magic, enemy behavior, or the original ROM.

Enable **Lock magic** to keep a spell from consuming potions. You still need
at least the normal cost of one cast; the lock does not refill an empty meter.
The setting is recorded per input frame so practice retries and debug replays
preserve it. It is off by default. This feature requires a native rebuild.

Enable **Lock health** to prevent normal hit damage for the four playable
characters. Hits still trigger their usual reactions, and enemies can still
take damage. This is not a blanket immunity to scripted deaths or hazards.
Like magic lock, it is off by default and recorded in replays.

### Scene 1 clear check

`python tools/check_scene1_clear.py build/ga2-settings.bin.txt` replays
Stern's locked route through the orange boss and checks the cave entrance
at frame 59,500. Add `--checkpoint campfire` to check the interlude with the
two bag carriers at frame 56,600 instead. These are exact RGB regression
checks against visually inspected native frames, not MAME parity tests.
On a guest stop, the checker saves the replay and last successful frame
under `build/scene1-clear/`. On completion it saves the final frame and
verification result. Use the same initialized EEPROM for an exact match.

Use `--slot 0` for Stern, `--slot 1` for Trix, `--slot 2` for Dora, or
`--slot 3` for Goah. All four have verified cave checkpoints; only Stern
has a verified campfire checkpoint. Pass `--exe` to select your freshly
built native executable if the default points to an older build.

### Watch scripted play live

Run `python tools/watch_ga2.py build/ga2-settings.bin.txt --exe build/native/ga2_boot` (use `ga2_boot.exe` on Windows), then open <http://127.0.0.1:8766/>. Choose the four-player opening or Stern’s full practice clear and click **Play from start**. Frames are generated by the native executable as you watch; this does not require MP4 files.

In the playable browser (port 8765), click **Boot game**, then **Record inputs** and play. Click **Finish & download** to save `ga2-run.json`. The export includes the exact inputs from boot (even if you start recording later) so a short segment can be replayed in context. Retrying a checkpoint replaces the abandoned inputs after it. Replay with `python tools/stress_native_play.py build/ga2-settings.bin.txt --replay ga2-run.json --exe build/native/ga2_boot` (use `.exe` on Windows).

The playable browser supports one standard-mapped gamepad for P1. Press any controller button while the game tab is focused. Use D-pad/left stick to move, X/Square to attack, A/Cross to jump, Y/Triangle for magic, Start/Options to start, and Back/Share for coin. Gamepad inputs are included in exported replays. Physical controllers for P2–P4 are not yet assigned by the browser.


### Integrated experimental Claude additions

The imported changes extend guarded static dispatch for mode, stage, player,
and spawn callbacks and add V60 operand forms needed by those paths. The
random register at `0xd80000-0xdfffff` uses deterministic xorshift bytes;
this is not MAME's random sequence or a claim of MAME parity.

`GA2_STATE_STREAM=1` enables per-frame state diagnostics in `--play-stream`.
With it, `GA2_STATE_ALL_OBJECTS=1` includes populated object slots 48–254
that the default stream omits, useful when enemies spawn into higher slots.
`GA2_RAM_DUMP=first:last` with `GA2_RAM_DUMP_PATH=path` writes raw work RAM
for an inclusive range of zero-based frames. Both are opt-in debug features.

`python tools/autopilot.py 6000` runs the experimental Stern autopilot using
`build/native/ga2_boot.exe` on Windows and `build/ga2-settings.bin.txt`.
`python tools/hybrid_route.py build/hybrid-fast.masks` regenerates the fast
route. These routes use the health and magic practice locks. The imported
recording is `tools/replays/hybrid-fast.masks`; reaching a new section does
not establish a complete game clear.

Use **Game speed** on the playable page to switch between 1×, 2×, and 3× while playing. Faster modes advance multiple native frames per browser update and draw the last frame. Actual throughput depends on the machine and connection. Recordings retain every native frame and replay independently of the speed setting.

To locate visible **GO** arrows in the player-assisted run, use `python tools/find_go_prompt.py build/ga2-settings.bin.txt --exe build/native/ga2_boot`. It logs sampled frame numbers and directions and saves matching screenshots under `build/go-prompts/`. The detector matches the native renderer’s arrow sprites; it does not steer the replay yet.

Pass `--auto` to `find_go_prompt.py` to verify the no-human-input Stern run against its inside-the-cave checkpoint. The live viewer offers the same route as **Stern · scripted opening, automatic GO Up**.

The GO scanner supports `--route roster --slot 1` (Trix), `--slot 2` (Dora), `--slot 3` (Goah), `--route four-player`, and `--route scene2`. Add `--follow-up` to a solo route to steer after a visible GO Up cue. Use distinct `--output` directories for parallel runs. A sighting is not a clear.

### Fast Scene 2 probes

Run `python3 tools/probe_scene2.py build/ga2-settings.bin.txt --exe build/native/ga2_boot` to capture the second dark passage and compare 240 resumed state lines and 20 rendered frames against the uninterrupted replay. Add `--reuse` for short position/scroll-guided probes without replaying the opening. The local checkpoint is for the same World ROM and compatible native build; regenerate after changing machine state or timing. The probe records endpoints and screenshots, not a Scene 2 clear.

### Indirect dispatch coverage

Generate a static inventory with `python3 tools/recompile.py ga2.zip build/dispatch-audit.cpp --partitioned --dispatch-report build/dispatch-report.json`. For a play-stream run, set `GA2_TRACE_DISPATCH=1` and capture stderr to a file; pass it as `--dispatch-trace build/dispatch.log` when generating the report. Each observed pair is logged once per process. The inventory covers sites reached by static discovery, not all possible game code. Observed targets are accepted transfers, not a proof of complete coverage; native stop diagnostics remain separate.

To reproduce the boulder route from the verified dark-passage state: `GA2_SAVE_STATE=build/scene2-boulder.state GA2_SAVE_AFTER=75001 python3 tools/probe_scene2.py build/ga2-settings.bin.txt --exe build/native/ga2_boot --reuse --dark-go --dark-combat --frames 10000`. Then run `python3 tools/probe_scene2.py build/ga2-settings.bin.txt --exe build/native/ga2_boot --boulder-up --frames 6000` to sample the onward route. The green rendering after the boulder is not a verified scene transition or clear.

The late cavern route uses the `--cavern-bridge`, `--cavern-gap`, `--cavern-right-magic`, `--cavern-right-jump`, and `--cavern-right-attack` variants of `--stalagmites STATE`. Version 2 snapshots use 64-bit execution budgets; pre-overflow version 1 snapshots still load, but snapshots taken after the old budget wrapped must be regenerated from an earlier one. To take the Right branch at the fork, run `find_go_prompt.py --route scene2` without `--follow-up`; the `--village STATE` probe continues from an entry checkpoint.

## Jump and fall investigations

The [first native jump matrix](playtest-reports/jump-matrix.md) records 750
controlled checkpoint-based trials, selected replay inputs, and native versus
browser checks. It is not an exhaustive sweep and has not yet been compared
with a matched MAME state. The [reference and quartet report](playtest-reports/reference-and-quartet.md)
documents the older MAME-derived core bring-up and a reproducible four-player
boot-to-settlement run; neither establishes a complete-game quartet clear.
