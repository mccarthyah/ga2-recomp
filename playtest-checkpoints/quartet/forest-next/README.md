# No-lock quartet forest continuations

The earlier `staggered-300/checkpoint.state` is frame 25480; its boot reconstruction is in the [prior report](../../../playtest-reports/continued-jump-and-reference-troubleshooting.md). From that point:

* `aim-no-magic-29480/inputs.txt` is the 4000-frame no-lock `aim-live --native-lane --no-magic --aim-attack 1` continuation; its endpoint is `checkpoint.state`, frame 29480, SHA-256 `8563c78a3bf540ec1232c8db836cb2dcf27c2c31bd1833f76738c0e6114b4c66`.
* `up-combat-31980/inputs.txt` is the next 2500-frame no-lock `up` continuation; its endpoint is `checkpoint.state`, frame 31980, SHA-256 `23b34c7db4ecde64b82e4ceedb1f2f4f6f4886c14038d07f3ce0ee260ec2d6bf`.
* `boss-probes/{aim,forward,jump}-inputs.txt` are three **failed** separate 5000-frame continuations from 31980, not a single route and not recovery points.
* `up-jump-35480/inputs.txt` is a **different branch from 29480**, 6000 frames of `up --action 3`; its endpoint SHA-256 is `57c9fd243a6633745f676982a6d19f212dcecca22b0848fc68726bc3a4e06dea`. `alternate-probes/` holds three separate 5000-frame follow-ups from 35480; none retained four HUDs to its endpoint. It also contains the two named 6000-frame failed `up` alternatives starting from 29480.

* `forward-jump-35180/` is another branch from 31980 (3200 frames), with independently replayed checkpoint and compact 35180-frame candidate damage-byte and player-counter traces. Native instrumented code executed one counter decrement per player; its meaning is not independently validated. `forest-sweep-31980/` contains all 26 fixed-policy input logs; `forward-followups/` contains four failed 4000-frame continuations from 35180.
* `action-controls-29480/` contains four quiet-scene 900-frame paired controls, their per-frame damage-byte traces and endpoint states. `regroup-probes/` contains four failed split-pad attempts from 31980.

The recorded points were independently replayed from boot with exact bytes, no practice locks and no late Start. HUDs, player slots and damage-store candidate bytes are not validated proof of uninterrupted individual survival. See the [new observations and reproduction commands](../../../playtest-reports/continued-jump-and-reference-troubleshooting.md#further-no-lock-quartet-forest-trials) and [forest sweep and trace report](../../../playtest-reports/quartet-forest-search-and-damage-trace.md).
