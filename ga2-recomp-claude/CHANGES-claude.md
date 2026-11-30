# Changes made in this working copy (not yet committed)

Line endings: files under src/, tools/ and tests/ were normalized from CRLF to LF.

## Lifter / runtime (tools/recompile.py, src/machine.h)
- Mode-table indirect calls at 0x100aea/0x100aec/0x100b0f (6-state table at 0x1024ec).
- Stream call site 0x136c92: counted pointer lists at 0x137c48/52/7c/8e/b4.
- New instruction forms: ADD.H/SUB.H absolute source, 0x1d absolute + double-indirect source,
  0x0a reg-reg and [Rn]+ byte->half store, 0x93 reg-reg, 0x43 reg<->mem, 0x39 imm5,
  0x84 imm32 to memory, 0x87 (TEST1) imm bit vs register, 0xb0 (XOR.B) [Rn]+ form.
- Jump tables (0xd7) and indexed calls (0xe9) at newly reached sites.
- Object / stage / player callback whitelists extended (observed vs static-only noted in comments).
- src/machine.h: reads of 0xd80000-0xdfffff return a deterministic PRNG byte; writes ignored.
  (MAME maps this range to a random-number register; the sequence here is NOT MAME's.)

## Debug / automation (src/main.cpp)
- GA2_STATE_STREAM=1: one state line per frame (P1 x/y/lane/state, four layer scrolls, object slots).
- GA2_RAM_DUMP=first:last with GA2_RAM_DUMP_PATH=file: raw work RAM per frame.
- Extra stop diagnostics (stream callback target, player object).

## New tools
- tools/autopilot.py: closed-loop driver using the state stream.
- tools/hybrid_route.py: builds the fast route; tools/replays/hybrid-fast.masks is its recorded input
  (reaches the third section at frame 8257 vs ~17200 for practice_clear_route).
  Replay: build/ga2_boot --play-stream --eeprom ga2-settings.bin.txt < tools/replays/hybrid-fast.masks > /dev/null

## Not verified
No comparison against MAME; `make test` and unit tests not run after these changes.
