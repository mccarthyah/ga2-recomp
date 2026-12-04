# No-lock quartet prison-area search

`boot-to-26220.txt` begins with `../tent-search/boot-to-21720-jump.txt`, followed in order by segments 11–16; adding segments 17–21 yields `boot-to-27220.txt`. Checkpoints are native runtime states, named by absolute frame. `traces/26220/` and `traces/27220/` hold the interleaved four-byte candidate damage and counter values for every frame; addresses and meanings remain provisional.

`boot-to-25720.txt` is a **different** branch from 23220 that loses candidate counters for P1 and P3; its state, complete traces and 23220–25720 input are included as a diagnostic comparison, not part of the 26220 route. `followups/` are separate alternatives, not one concatenated route.

The fifteen `matrices/` folders contain exact trial inputs in ZIP archives and JSON summaries with hashes and parameters. Each ZIP member is named for one trial; use `unzip -p path/to/inputs.zip trial-name.txt` to read an input. Archives omit endpoints, but the reusable `tools/quartet_pulse_sweep.py` generates them and the summaries include hashes. No matrix endpoint is on its own proof of survival or progress. See the [investigation and replay commands](../../../playtest-reports/quartet-prison-search.md).
