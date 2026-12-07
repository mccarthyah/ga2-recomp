# Combat dispatch regression probes

Two practice-locked solo checkpoint continuations previously stopped on
untranslated indirect jumps during varied movement and combat. These are
native checkpoint-based stress probes, not boot-to-clear replays or a claim of
hardware accuracy. The two starting checkpoints and the exact shared input
stream are tracked; the regression test also checks that the formerly missing
dispatches really execute, not just that a stream happens to finish.

| Probe | Start | Original stop | Fixed continuation |
| --- | ---: | --- | --- |
| Dora courtyard | 210631 | Attempted frame 211430, `0x065054` (`JMP [R16]`, target `0x064ead`) | 4,000 inputs completed to 214631 |
| Goah upper deck | 237256 | Attempted frame 240960, `0x10b891` (`JMP [R10]`, target `0x1187b0`) | 4,000 inputs completed to 241256 |

The `0x065054` dispatcher retries either `0x064ead` or `0x064f31`: the ROM
loads those addresses into R16 at `0x064ea6` and `0x064f2a`, respectively.
Only the former was reached by this probe. For Goah, the ROM table at
`0x10759c` supplies `0x1187b0`; that entry sets R12 to its `0x1187c4`
continuation, which the shared code stores as the object's callback at
`0x1117d6`. Once those dispatches were enabled, the same frame exposed a
further stop at the `0x11884c` state jump. Its ROM table contains 44
consecutive three-byte branch stubs beginning at `0x119075`; this replay
used the entry at `0x1190c6`. The lift checks the instruction and table
shape and still rejects targets outside the bounded list.

The stored input stream has 4,000 P1 masks, with both practice locks and the
native stream's no-render bit set. It was generated from seed 17 with
30–100-frame movement/action segments and six-frame action pulses every 22
frames. Initial stress sampling used seeds 17 and 83 for 26 solo checkpoints
across several stages: 50 of 52 runs completed, and the two failures above
were reproduced and retested. The other 50 runs were not repeated after the
fix. Both fixed end states retain a nonzero P1 handler, but that alone does not
prove survival, progression, or an arcade-equivalent playthrough.

Run `make test` (which prepares the local graphics regions) or, after preparing
`build/roms`, run `python3 tools/check_gameplay_regressions.py`. The native
check verifies input and starting checkpoint hashes, all 4,000 acknowledgements,
the observed indirect dispatches, and the resulting state hashes in
`tests/gameplay_regressions.json`. CTest runs the same check with a graphics
preparation fixture. `node tools/check_web.cjs` additionally runs both input
streams in the actual built WebAssembly runtime and compares its end states
to those native hashes. These native/WASM comparisons do not compare the
continuations against MAME or physical hardware. As a separate regression
control, the existing naturally aligned Scene 1 fight and jump comparisons
were rerun after the lift: the 60 sampled pairs per route retained the previous
32,930 and 61,057 RGB555 pixel mismatches, respectively. Those are different
routes, not reference validation of the two new combat continuations.
