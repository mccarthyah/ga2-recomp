# Quartet guard-wave and boss search

`boot-to-30120.txt` is `../prison-search/boot-to-27220.txt` followed by the numbered `segments/` files. All checkpoints use the native state format and absolute frame numbers. The selected route, individually audited checkpoints, candidate-damage/counter trace and RGB samples are described in the [investigation](../../../playtest-reports/quartet-boss-wave-search.md). These signals do not independently establish survival or a game clear.

`boot-to-27420-failed-branch.txt` and its named state form a **different branch** from 27220; 72 tested follow-up endpoints from it failed to retain all four positive candidate damage bytes and counters of 2. It is not part of the 30120 route, and its checkpoint alone is not a failure.

`matrices/` contains nineteen independent search summaries and ZIP archives of their exact input logs, with SHA-256 values in each summary. These start from several distinct states, not a single continuous route. Read a member with `unzip -p path/to/inputs.zip trial-name.txt`; endpoints may be regenerated using `tools/quartet_pulse_sweep.py`. The full candidate trace at 30120 is in `traces/30120/` with four interleaved player bytes per frame.

`targeted-30120/` contains sixteen additional independent targeted-combat inputs and endpoint summaries, all starting at 30120. None retained all candidate counters at 2 at its 600-frame endpoint.
