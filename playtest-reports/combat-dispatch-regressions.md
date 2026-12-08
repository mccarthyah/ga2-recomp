# Combat dispatch regression probes

Three practice-locked solo checkpoint continuations previously stopped on
untranslated indirect jumps during varied movement and combat. These are
native checkpoint-based stress probes, not boot-to-clear replays or a claim of
hardware accuracy. The starting checkpoints and exact input streams are
tracked; the regression test also checks that the formerly missing dispatches
really execute, not just that a stream happens to finish.

| Probe | Start | Original stop | Fixed continuation |
| --- | ---: | --- | --- |
| Dora courtyard | 210631 | Attempted frame 211430, `0x065054` (`JMP [R16]`, target `0x064ead`) | 4,000 inputs completed to 214631 |
| Goah upper deck, seed 17 | 237256 | Attempted frame 240960, `0x10b891` (`JMP [R10]`, target `0x1187b0`) | 4,000 inputs completed to 241256 |
| Goah upper deck, seed 5 | 237256 | Attempted frame 239647, `0x118e4d` (`JMP [R0]`, target `0x10b7dc`) | 4,000 inputs completed to 241256 |

The `0x065054` dispatcher retries either `0x064ead` or `0x064f31`: the ROM
loads those addresses into R16 at `0x064ea6` and `0x064f2a`, respectively.
Only the former was reached by this probe. For Goah, the ROM table at
`0x10759c` supplies `0x1187b0`; that entry sets R12 to its `0x1187c4`
continuation, which the shared code stores as the object's callback at
`0x1117d6`. Once those dispatches were enabled, the same frame exposed a
further stop at the `0x11884c` state jump. Its ROM table contains 44
consecutive three-byte branch stubs beginning at `0x119075`; this replay
used the entry at `0x1190c6`. The lift checks the instruction and table
shape and still rejects targets outside the bounded list. The alternate Goah
probe reached a further character tail jump at `0x118e4d`. The immediately
preceding instruction selects from the four-pointer table at `0x1123a4`,
including the observed `0x10b7dc`. Two sibling tail jumps use the same ROM table
pattern and have also been lifted with instruction-layout checks. A sibling
signed state-table dispatch was lifted from the already verified 44 branch
stubs, but was not reached by this replay.

Each stored input stream has 4,000 P1 masks, with both practice locks and the
native stream's no-render bit set. The streams were generated with 30–100-frame
movement/action segments and six-frame action pulses every 22 frames. Initial
stress sampling used seeds 17 and 83 for 26 solo checkpoints across several
stages: 50 of 52 runs completed, and the two failures above were reproduced and
retested. After that fix, seeds 5 and 37 yielded 51 of 52 completions; the third
failure above was reproduced and retested. The unaffected probes were not
repeated after the respective fixes. All three fixed end states retain a
nonzero P1 handler, but that alone does not prove survival, progression, or an
arcade-equivalent playthrough.

A separate four-pad sweep of 13 quartet checkpoints with seeds 23 and 71
completed 26 of 26 runs of 4,000 frames with practice locks. Each pad received
independently varied input. A second sweep from the same starts with both
practice locks disabled during the continuation also completed 26 of 26;
most starts were produced with practice locks. Neither sweep checked that all
four actors remained active or progressed, and neither is a four-player clear.
To reproduce
or extend these kinds of probes, build and prepare the native game, then pass
one or more checkpoints and repeated seeds to `tools/stress_checkpoint_inputs.py`.
For example:

```sh
python3 tools/stress_checkpoint_inputs.py \
  playtest-checkpoints/solo/goah/stage4-upper-deck.state \
  --seed 5 --seed 17 --output build/goah-combat-stress
python3 tools/stress_checkpoint_inputs.py \
  playtest-checkpoints/quartet/continuous-courtyard.state \
  --players 4 --seed 23 --seed 71 --output build/quartet-combat-stress
```

The output directory must be new. Each summary records input, checkpoint,
program and settings hashes; stopped cases retain the complete input stream and
diagnostic output. The script reports a nonzero exit on a stop or timeout.
`--locks-off` disables both practice locks for the continuation, but does not
change how its starting checkpoint was obtained.

Run `make test` (which prepares the local graphics regions) or, after preparing
`build/roms`, run `python3 tools/check_gameplay_regressions.py`. The native
check verifies input and starting checkpoint hashes, all 4,000 acknowledgements,
the observed indirect dispatches, and the resulting state hashes in
`tests/gameplay_regressions.json`. CTest runs the same check with a graphics
preparation fixture. `node tools/check_web.cjs` additionally runs all three
cases in the actual built WebAssembly runtime and compares their end states
to those native hashes. These native/WASM comparisons do not compare the
continuations against MAME or physical hardware. As a separate regression
control, the existing naturally aligned Scene 1 fight and jump comparisons
were rerun after the lift: the 60 sampled pairs per route retained the previous
32,930 and 61,057 RGB555 pixel mismatches, respectively. Those are different
routes, not reference validation of the three combat continuations.
