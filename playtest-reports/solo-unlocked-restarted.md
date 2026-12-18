# Restarted unlocked solo playtests

These are newly recorded, independent of the later streams lost in the prior
restore. No ending or uninterrupted identity/control is claimed. The
`tools/continue_unlocked_solo.py` generator attempts coin/Start pulses in
candidate states 26/65 and neutral selection intervals, but those are not
validated death or continue detectors. Its `--hero` is an intended selection,
not an identity assertion. A HUD or screenshot is only a sample.

Each stream below was independently replayed from boot against the native
branch source at `25d153e`, with every acknowledgment and an identical native
v2 checkpoint. Each audit reports zero health- and magic-lock frames. Inputs,
states, and generator summaries live at
`playtest-checkpoints/solo/<hero>/unlocked-opening/`.

| Hero | Frame | Input SHA-256 | State SHA-256 | Sample / audit |
| --- | ---: | --- | --- | --- |
| Stern | 62,248 | `f41e774af9e24e00261a491eb8e36ea6161ebf05e9d85bd41b679badf4aac28b` | `cf1dada2e436c8ceab11e054e8730bce5e64d37ba62ebf957f6c663b221eb4ca` | [Sample](evidence/solo-unlocked-stern/062248.png), [audit](solo-unlocked-stern-62248-audit.json) |
| Trix | 6,000 | `c20647834d319a9a3441ccc89238deb5f0f4d4556f06891d481ac490351f366e` | `a8ce6ca44838b4f7d9a7b6f330dfac7867ef7d81a3088d53eb6906410fd14d77` | [1,200](evidence/solo-unlocked-trix/001200.png), [6,000](evidence/solo-unlocked-trix/006000.png), [audit](solo-unlocked-trix-6000-audit.json) |
| Dora | 6,000 | `52f505204ccee78b706e832e2b1ac8707b727a42c65663fea14683b62ab1a915` | `2c84819b166b0c200790ec78900725f4d1e0fd8c949db5be1a8214bfc00a6237` | [1,200](evidence/solo-unlocked-dora/001200.png), [6,000](evidence/solo-unlocked-dora/006000.png), [audit](solo-unlocked-dora-6000-audit.json) |
| Goah | 6,000 | `dcd241a7cede62f83a943d2640335c1aa406ab7ffbc2a9a623681d81665016f3` | `c24b472a65bc75ea5f6590e5a74be78afc8e74c6c8c2ad87a81044ec3a06f163` | [1,200](evidence/solo-unlocked-goah/001200.png), [6,000](evidence/solo-unlocked-goah/006000.png), [audit](solo-unlocked-goah-6000-audit.json) |

The Trix, Dora, and Goah samples show their intended HUDs at 1,200 and 6,000;
that is not identity proof between samples. Trix's policy attempted a continue
at frame 2,705; the screenshots do not establish a successful continue. Stern
reaches a left-pointing GO prompt but was stalled at the right boundary in the
sampled frame. His stream extends the previously audited 50,248-frame prefix.

Reproduce one boot audit after `make -j4 all prep`:

```sh
python3 tools/audit_solo_unlocked.py --timeout 1800 \
  --inputs playtest-checkpoints/solo/stern/unlocked-opening/inputs-to-62248.txt \
  --expected playtest-checkpoints/solo/stern/unlocked-opening/frame-62248.state
```

The input SHA, EEPROM and program hashes are included in each audit JSON. A
reproduced final state does not establish identity, actual control or a clear.
