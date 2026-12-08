# Early no-lock quartet route

`boot-to-boss-13220.txt` is the independently boot-replayed route. The existing `../no-lock-progress/01-boot-to-3200.txt` followed by segments 02–06 reconstructs it exactly; adding 07–08 reconstructs `boot-to-after-boss-18220.txt`. The `checkpoints/` filenames are absolute frame numbers; they are native state files, not MAME save states. The trace directories contain four interleaved candidate bytes per frame, pad 1 through 4. Their semantics remain provisional.

`waterfall-pulse/`, `forest-pulse/`, and `boss-pulse/` each contain 24 independent 1500-frame trial inputs and their summary. These are alternatives from frames 10220, 11720 and 13220 respectively, not a continuous route. `boss-magic/` contains another 48 alternatives from 13220. `boss-followups/` holds independent attempts from 13220 and 14720, and `after-boss-probes/` starts at 18220. All are unlocked; the endpoint-only summaries do not establish uninterrupted survival.

See [the report](../../../playtest-reports/quartet-early-boss-investigation.md) for exact hashes, commands, outcomes, and qualifications.
