# Early no-lock quartet route

`boot-to-boss-13220.txt` is the independently boot-replayed route. The existing `../no-lock-progress/01-boot-to-3200.txt` followed by the five numbered files in `segments/` reconstructs it exactly. The `checkpoints/` filenames are absolute frame numbers; they are native state files, not MAME save states. The trace directories contain four interleaved candidate bytes per frame, pad 1 through 4. Their semantics remain provisional.

`waterfall-pulse/`, `forest-pulse/`, and `boss-pulse/` each contain 24 independent 1500-frame trial inputs and their summary. These are alternatives from frames 10220, 11720 and 13220 respectively, not a continuous route. `boss-followups/` holds three additional independent 3500-frame attempts from 13220. All are unlocked; the endpoint-only summaries do not establish uninterrupted survival.

See [the report](../../../playtest-reports/quartet-early-boss-investigation.md) for exact hashes, commands, outcomes, and qualifications.
