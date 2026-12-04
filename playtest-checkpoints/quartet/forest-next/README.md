# No-lock quartet forest continuations

The earlier `staggered-300/checkpoint.state` is frame 25480; its boot reconstruction is in the [prior report](../../../playtest-reports/continued-jump-and-reference-troubleshooting.md). From that point:

* `aim-no-magic-29480/inputs.txt` is the 4000-frame no-lock `aim-live --native-lane --no-magic --aim-attack 1` continuation; its endpoint is `checkpoint.state`, frame 29480, SHA-256 `8563c78a3bf540ec1232c8db836cb2dcf27c2c31bd1833f76738c0e6114b4c66`.
* `up-combat-31980/inputs.txt` is the next 2500-frame no-lock `up` continuation; its endpoint is `checkpoint.state`, frame 31980, SHA-256 `23b34c7db4ecde64b82e4ceedb1f2f4f6f4886c14038d07f3ce0ee260ec2d6bf`.
* `boss-probes/{aim,forward,jump}-inputs.txt` are three **failed** separate 5000-frame continuations from 31980, not a single route and not recovery points.

Both endpoints were independently replayed from boot with exact bytes, no practice locks and no late Start. HUDs and player slots are not proof of uninterrupted individual survival. See the [new observations and reproduction commands](../../../playtest-reports/continued-jump-and-reference-troubleshooting.md#further-no-lock-quartet-forest-trials).
