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

## Follow-up: identity-changing rejoin trials

A jump-up-right trial was run from each hero's audited frame-6,000 checkpoint
with a 300-frame neutral interval after each candidate continue attempt. The
resulting streams are retained under each hero's `rejected-jump-12000/` as
segments from frame 6,000, with checkpoints, summaries and screenshots. These
are **rejected** as fixed-identity continuations:

* Trix's HUD was visible at 6,000, but [Stern appears by 7,200](evidence/solo-unlocked-trix/rejected-jump-12000/007200.png).
* Dora's HUD was visible at 6,000; a [Continue screen](evidence/solo-unlocked-dora/rejected-jump-12000/008400.png) and later [Stern HUD](evidence/solo-unlocked-dora/rejected-jump-12000/012000.png) appeared.
* Goah's HUD was visible at 6,000 and 7,200, but [Dora appears at 8,400](evidence/solo-unlocked-goah/rejected-jump-12000/008400.png) before Goah reappears later.

A separate 600-frame neutral-interval experiment did not solve the issue:
Trix's branch shows [Goah at 7,200](evidence/solo-unlocked-trix/rejected-neutral-12000/007200.png)
and [Dora at 12,000](evidence/solo-unlocked-trix/rejected-neutral-12000/012000.png);
Dora's shows [Stern at 12,000](evidence/solo-unlocked-dora/rejected-neutral-12000/012000.png).
These segments are preserved as `rejected-neutral-12000/`. `--neutral-frames`
and `--cooldown` allow controlled follow-up experiments, but longer neutral
intervals do not themselves establish a safe selection state or correct hero.
The exact mechanism of these changes has not yet been established.

## Further Stern and Goah candidates

Stern's leftward trial stalled at frame 65,848; its checkpoint independently
replayed from boot with both locks off ([audit](solo-unlocked-stern-65848-audit.json)).
Subsequent upward input reached [71,848](evidence/solo-unlocked-stern/071848.png),
and aimed combat reached [83,848](evidence/solo-unlocked-stern/083848.png).
Goah's 600-neutral trial has Goah HUDs in samples at 7,200, 8,400, 9,600,
10,800 and 12,000, and further aimed combat reached
[22,000](evidence/solo-unlocked-goah/022000.png). These are sampled HUDs, not
continuous identity or control evidence.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Boot replay |
| --- | ---: | --- | --- | --- |
| Stern | 71,848 | `2590ef692be33da13a243afe642f0949c2b385efc614644a50c14a4f9619fd50` | `4ef29d5158b170a9ea5b5f2b9b0d6dad049a147bacc97534f75301135fd8e9e0` | [Passed](solo-unlocked-stern-71848-audit.json) |
| Stern | 83,848 | `d46eb222444fd6c9953e962ed3bf5abcdf34f30c05c91f6486b50b5a6f02474f` | `8240e2877f834daffe4f4794776eeaabd7ec59a620173d89effed0a8dba97ad3` | [Passed](solo-unlocked-stern-83848-audit.json) |
| Stern | 95,848 | `f640c4c472dd4b08fc63044abd53963f495685cba44f122a9a58539e7883581f` | `759f776d4edbb0a5c3cac2d42ef8fd850fad82453cec7047493179e250ba3974` | [Passed](solo-unlocked-stern-95848-audit.json) |
| Goah | 12,000 | `6b215885b1da70efd2687196d408f5df369ea1afa5735fd8b37ce0808fd497d8` | `f4bcdc2e2fe730aa220cb37c8c58ebf9f53331ce9950b355f6d01a549f0f9cc4` | [Passed](solo-unlocked-goah-12000-audit.json) |
| Goah | 22,000 | `2c065562a62363e79bce668e6d910831b830e7637d74b42222970ea0ef6d6d47` | `3e45704ae2e3313c87a7dcda0fad4d23af14095cf732bca482c43c8310bcf58a` | [Passed](solo-unlocked-goah-22000-audit.json) |
| Goah | 34,000 | `5dea6f40b9900ab46f94bef545f7b78be7af025cf878ded710e5f687b17348e2` | `3b1ba4bdd3c2e9d2065971201c9b40cb3b087d6eba4e8a95cf50f98b41da1d09` | [Passed](solo-unlocked-goah-34000-audit.json) |

Stern's further wall trial reached [104,848](evidence/solo-unlocked-stern/104848.png)
with a Stern HUD but a visible tombstone. Its input SHA-256 is
`17d41ec2895da6ade8959ac8bacadb0b6a20094235b3dfab8ac07ee066706bdf` and
state SHA-256 is `f085885ee792b81cbd475f5e4240499f7a27a035be531d909680d2c18e08df06`.
It has not been independently boot-audited and is not evidence of life or control.

A Goah exit trial from frame 34,000 is rejected for fixed identity: the
[35,200 sample](evidence/solo-unlocked-goah/rejected-exit-40000/035200.png)
shows Goah, while [37,600](evidence/solo-unlocked-goah/rejected-exit-40000/037600.png)
shows Dora. The segment, checkpoint and summary are under
`playtest-checkpoints/solo/goah/unlocked-opening/rejected-exit-40000/`. This was
also a 600-neutral-frame experiment; the precise switch mechanism is unproven.

## Candidate-field investigation of switches

`tools/trace_solo_player_fields.py` replayed each rejected 300-neutral segment
from its frame-6,000 checkpoint, recorded two P1 candidate RAM bytes every
frame through a FIFO, and matched each saved frame-12,000 checkpoint. The
[Trix trace](evidence/solo-unlocked-trix/rejected-jump-12000/player-fields/summary.json),
[Dora trace](evidence/solo-unlocked-dora/rejected-jump-12000/player-fields/summary.json),
and [Goah trace](evidence/solo-unlocked-goah/rejected-jump-12000/player-fields/summary.json)
include the raw byte streams, transition frames and hashes. This is a
checkpoint-loaded replay, not a boot audit; neither field is a validated
identity or life oracle.

In these three segments both candidate fields changed together. Following a
continue attempt, the first changes occurred at Trix frame 6,833 (3→2), Dora
frame 8,622 (1→0), and Goah frame 8,012 (2→1). All are 323 frames after their
respective recorded attempt, and the recorded input on each transition was
Up+Right with no Start held. Earlier/later HUD samples independently show that
these branches changed character. This localizes a reproducible weakness in
the heuristic: directional input resumed after its 300-frame neutral period
while character selection could still be active. It does **not** prove that a
specific game state caused the changes, that 600 neutral frames is sufficient,
or that the fields establish identity or control every frame.

To reconstruct and replay the Trix segment after `make -j4 all prep`:

```sh
cat playtest-checkpoints/solo/trix/unlocked-opening/inputs-to-6000.txt \
  playtest-checkpoints/solo/trix/unlocked-opening/rejected-jump-12000/segment-from-6000.txt > build/trix-rejected-full.txt
python3 tools/trace_solo_player_fields.py --inputs build/trix-rejected-full.txt \
  --load playtest-checkpoints/solo/trix/unlocked-opening/frame-6000.state \
  --expected playtest-checkpoints/solo/trix/unlocked-opening/rejected-jump-12000/frame-12000.state \
  --output build/trix-rejected-trace
```

## Candidate-state hold experiment

To inspect the Trix transition more closely, a checkpoint-loaded replay
captured [6,832](evidence/solo-unlocked-trix/rejected-jump-12000/selection-transitions/006832.png)
and [6,833](evidence/solo-unlocked-trix/rejected-jump-12000/selection-transitions/006833.png),
then [6,857](evidence/solo-unlocked-trix/rejected-jump-12000/selection-transitions/006857.png)
and [6,881](evidence/solo-unlocked-trix/rejected-jump-12000/selection-transitions/006881.png).
The HUD changed from Trix through Goah and Dora to Stern, while the avatar was
a tombstone. The P1 state-stream value was 26 throughout this interval; the
recorded Up+Right began at 6,810 while state 26 remained active. The segment
replay matched its saved endpoint, and `tools/sample_solo_segment.py` reproduced
all five saved transition PNGs byte-for-byte. This observation motivates a
conservative heuristic, not a proven definition of state 26.

The experimental `--hold-candidate-states` option keeps directions neutral
while state 26 or 65 persists outside a retry pulse, rather than resuming
directions solely on a timer. This may stall or miss a continue and is **not a
validated selection/death detector**. From the same saved checkpoints, the
resulting samples show the intended HUD at 12,000 for
[Trix](evidence/solo-unlocked-trix/hold-12000/012000.png) and
[Dora](evidence/solo-unlocked-dora/hold-12000/012000.png), and at 40,000 for
[Goah](evidence/solo-unlocked-goah/hold-40000/040000.png). All three full
streams independently replayed from boot with matching checkpoints and zero
lock frames:

| Hero | Frame | Full input SHA-256 | State SHA-256 | Audit |
| --- | ---: | --- | --- | --- |
| Trix | 12,000 | `22e417831c8e18babff7594c010efc1b6770d6d93f46e1423aa7ca6049813adc` | `991bd14e3195c199b5210e454c2752c3dd3fcdff86162502ac63db53c7155ae6` | [Passed](solo-unlocked-trix-12000-audit.json) |
| Dora | 12,000 | `088a4290fee6a19a13b4370e571f6932ee182c768391d60722882fd3659cb74f` | `9dc84f94e1fb5979172e175e7d8ecc0507840ad02a2abc47b152b0b2dadae5c3` | [Passed](solo-unlocked-dora-12000-audit.json) |
| Goah | 40,000 | `a4fc3d4b8b69d0c10e24e195989df137de884a17b1c9c5b0fdb2f183886534b9` | `ad6214d5008bc31b92e07aa22c7404272f94ec5169f1656ba66ca75079fecc9d` | [Passed](solo-unlocked-goah-40000-audit.json) |

Separate checkpoint-loaded candidate-field traces match these final states.
Both bytes remained 3 throughout Trix frames 6,001–12,000, 1 throughout Dora
frames 6,001–12,000, and 2 throughout Goah frames 34,001–40,000; raw traces
and summaries are in each `hold-<frame>/player-fields/` evidence folder. These
fields correlated with sampled HUDs here but remain unvalidated: constant
values do not prove identity, successful continues, life, or control. Earlier
parts of the full streams were not covered by these three segment traces.

To reproduce the Trix transition screenshots, first reconstruct
`build/trix-rejected-full.txt` as above, then:

```sh
python3 tools/sample_solo_segment.py --inputs build/trix-rejected-full.txt \
  --load playtest-checkpoints/solo/trix/unlocked-opening/frame-6000.state \
  --expected playtest-checkpoints/solo/trix/unlocked-opening/rejected-jump-12000/frame-12000.state \
  --frames 6832,6833,6857,6881,6929 --output build/trix-selection-reproduced
```

## Further saved and boot-audited candidates

Further checkpoint-loaded `aim --hold-candidate-states` trials produced the
following full streams. Each independently replayed from boot to a matching
checkpoint, with zero health- and magic-lock frames. Each listed image is one
sample; no uninterrupted identity, life, or ending is established.

| Hero | Frame | Input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 116,848 | `c1a6837da0d00f8aabe1c2ef32aac86843bd59ea1d317b027b4ba823ff84ab0d` | `e77c080d4e2fda8620986c1d6da00eabb4da0d7a4d9ba4f535d3f61f28f1a6d1` | [Stern](evidence/solo-unlocked-stern/hold-116848/116848.png) |
| Trix | 24,000 | `9a551792c80c9654a51b40a72b443c49b78645d89dbaa75131c0a7a530fed4f9` | `b9ae8a010be96d72eab2a69c9458ec59c6acba5b5cf43a3b2491f6d5659bb4a2` | [Trix](evidence/solo-unlocked-trix/hold-24000/024000.png) |
| Dora | 24,000 | `5c8c560c7f7b125ae27f473bc1e6a89132518f2624b8b6c761441be0d2eb1223` | `2d723ded24c26e5235a4b182877af055cbf7eca01ffe113602a1a101dbb82cb5` | [Dora](evidence/solo-unlocked-dora/hold-24000/024000.png) |
| Goah | 52,000 | `5d29d735d58c0ee0c1cd29fe11bc7b43062a854610b6f21a1d598e3dd64cded7` | `d4cbe75cec21dfb2be1d9482cdc7ffc5cc5b0208e801b7519d37e8bfe6d258a4` | [Goah](evidence/solo-unlocked-goah/hold-52000/052000.png) |

Full boot audit results: [Stern](solo-unlocked-stern-116848-audit.json),
[Trix](solo-unlocked-trix-24000-audit.json), [Dora](solo-unlocked-dora-24000-audit.json),
[Goah](solo-unlocked-goah-52000-audit.json). Separate checkpoint-loaded traces
also matched the later checkpoints. Both candidate fields remained 3 for Trix
frames 12,001–24,000, 1 for Dora frames 12,001–24,000, and 2 for Goah frames
40,001–52,000. The raw traces and summaries are in each `hold-<frame>/player-fields/`
evidence folder. These fields have not been validated as identity or life
oracles; neither trace covers each whole boot stream.

## Following boot-audited candidates

The following checkpoint-loaded trials used the candidate-state hold. Each
full boot replay matched its saved checkpoint with zero health- and magic-lock
frames. The named HUDs below are sampled, not identity or life proof.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 128,848 | `a367294a716f2db95656765a4db46fd5a3b65c689f1a1d4862e65a7139e4ac5d` | `23f3a2f411eaec7f5b27f95c66f59e2e42451de4e3b728cceeeddfd8dbc05b3c` | [Stern](evidence/solo-unlocked-stern/hold-128848/128848.png) |
| Trix | 36,000 | `52434e6a525de6df581cb96162a9dd7602047b71da5c541b645f027555ad5ffb` | `e2bd0e4aabbc56280ac1b0925d2c0248a8c20fc66a25ba54e29703d00fe43f61` | [Trix](evidence/solo-unlocked-trix/hold-36000/036000.png) |
| Dora | 36,000 | `f54e969f4745163db05eda494a4ba99f24ad4f54ce4c596b597bf67a4522f400` | `5a26c6f4c7dbaa53c2c76fec1a76a6fe60e3d090eef79855b7f6bb0859b803cc` | [Dora](evidence/solo-unlocked-dora/hold-36000/036000.png) |
| Goah | 64,000 | `cd71e45ef8712c4d0a749b36a792cb6937f19ad131335865bca5fe2cbd0db37f` | `4eb2677e892a9ce7ce2353e44e714036b9c1e0864cb51e064b4a6f97c26a0ea3` | [Goah](evidence/solo-unlocked-goah/hold-64000/064000.png) |

The independent boot audits are [Stern](solo-unlocked-stern-128848-audit.json),
[Trix](solo-unlocked-trix-36000-audit.json), [Dora](solo-unlocked-dora-36000-audit.json),
and [Goah](solo-unlocked-goah-64000-audit.json). Checkpoint-loaded candidate-field
traces separately matched the end states and remained constant at 3 for Trix
frames 24,001–36,000, 1 for Dora frames 24,001–36,000, and 2 for Goah frames
52,001–64,000. Raw bytes and summaries are in each `hold-<frame>/player-fields/`
evidence folder. These fields are investigative only and are not validated
identity, liveness, or active-control oracles; Stern was not traced in this batch.

## Latest boot-audited continuations

Additional 18,000-frame checkpoint-loaded aim trials with candidate-state hold
are saved below. The pictured HUDs are only samples. All four independent boot
audits and three candidate-field traces completed as described below. These are
not endings or identity proofs.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 146,848 | `7e68f930d97ddaec96a156d3c1383078e58a80cb67b4f21ffb11460f54570732` | `3c1f25c7814d1b81de7b5b31525e9acbf9e189b05f558e4f3f5e70e5dfe7a712` | [Stern](evidence/solo-unlocked-stern/hold-146848/146848.png) |
| Trix | 54,000 | `024db45fbbbba6de0fd9b85e4d0187bb6118893d3e371be2e49d2a580d184c39` | `142b4f06f103624e2e64c352a477227f0fbc7d147f51eee9a23cfa4158c730f9` | [Trix](evidence/solo-unlocked-trix/hold-54000/054000.png) |
| Dora | 54,000 | `9f47b89f6a23265d5524949e4cd10b3017922843d5f43f3eabd35d82ec6a36b6` | `4b34a47809a0814a83ec5a75d79fab5598f2a0cf8a05e17a65bf8bfcd2a30dc0` | [Dora](evidence/solo-unlocked-dora/hold-54000/054000.png) |
| Goah | 82,000 | `cd7b5f179b337a18b42e7a7660486cefec5e1658923f4b907f969c63a62157c1` | `10bee0fadf801d20b537abc52125a5c73de0eb667ac75b7e38df7b09d8d732e7` | [Goah](evidence/solo-unlocked-goah/hold-82000/082000.png) |

The independent boot audits have completed for [Trix](solo-unlocked-trix-54000-audit.json),
[Dora](solo-unlocked-dora-54000-audit.json), and [Goah](solo-unlocked-goah-82000-audit.json):
each matched its checkpoint with zero health- and magic-lock frames. The
[Stern 146,848 audit](solo-unlocked-stern-146848-audit.json) also matched with
both locks off. Separate checkpoint-loaded
candidate-field traces matched the three end states; both bytes stayed 3 for
Trix frames 36,001–54,000, 1 for Dora frames 36,001–54,000, and 2 for Goah
frames 64,001–82,000. These raw field traces are in the corresponding
`hold-<frame>/player-fields/` folders. They are not validated identity/life
oracles, and the observed HUD samples do not prove continuous control.

## Next checkpoint candidates (awaiting independent audit)

From the previously audited checkpoints, checkpoint-loaded trials with
`--hold-candidate-states` ran for 18,000 frames each. Stern and Goah used
`jump-up-right`, Trix used `up`, and Dora used `aim`. Inputs, states, summaries,
and sampled screenshots are saved. Independent boot audits and field traces
must be run; the samples do not prove continuous identity or control.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 164,848 | `025989d36a14f3f70711730050813e2e9c2d14103cc1f09ec467d37c5743f585` | `633530b407705d64a731ce8506f1a8be371c4972094c62e6d9437f3be5dbcdb4` | [Stern](evidence/solo-unlocked-stern/hold-164848/164848.png) |
| Trix | 72,000 | `60974f37757a39939796de1e2a586389c24fab49f7134a8e393708a7d5822d86` | `6b64c627a04829275ce93ff58a46c5b8e1962c78fc161f6fc00068a3f2a96974` | [Trix](evidence/solo-unlocked-trix/hold-72000/072000.png) |
| Dora | 72,000 | `69eb2cc261573465ee008dd80bd71045b9f52d6bbcc4a76e9607d73ab59fc1a7` | `251cd365199bc81888346bc69300d501ce0c8e6890959dabc5bd40396c446d03` | [Dora](evidence/solo-unlocked-dora/hold-72000/072000.png) |
| Goah | 100,000 | `72f15d5f56bd7a04d794ce10a69c53c884a0c1d45828145dded7fa10cfd13c88` | `cbdc5ee3db7d2d8157942863b1b72dc34af5ea6398c24986aa6bd60500650626` | [Goah](evidence/solo-unlocked-goah/hold-100000/100000.png) |

Checkpoint-loaded field traces separately reproduced these end states. Both
candidate P1 bytes remained 0 for Stern frames 146,849–164,848, 3 for Trix
frames 54,001–72,000, 1 for Dora frames 54,001–72,000, and 2 for Goah frames
82,001–100,000. The raw traces and summaries are in each `hold-<frame>/player-fields/`
evidence folder. These are not boot audits, and the bytes remain unvalidated
as identity, survival, or control oracles.

Independent boot audits of the preceding Trix, Dora and Goah endpoints passed
with both practice locks off: [Trix 72,000](solo-unlocked-trix-72000-audit.json),
[Dora 72,000](solo-unlocked-dora-72000-audit.json), and
[Goah 100,000](solo-unlocked-goah-100000-audit.json). The Stern 164,848 boot
audit remains pending at this update.

## Further continuation checkpoints (boot-audited)

Each of the prior candidates was extended by 18,000 frames with
`--hold-candidate-states`: Dora used `jump-up-right`, while Stern, Trix and
Goah used `aim`. These inputs and states were saved before their independent
boot audits. Images are samples, not evidence of continuous identity, liveness
or control.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 182,848 | `4bf4b77407b1e1fc5fb77dd817fa2a1ba10e596ae41d2a5b16f1db61f5dda1b8` | `7c6d1b4f9159b42e7d271d8435a876d5c85865560bf4d908f0930a478c84d541` | [Stern](evidence/solo-unlocked-stern/hold-182848/182848.png) |
| Trix | 90,000 | `792a93a358333899cacef602af892b52120bbb4ae019e0d50ed156585c303de6` | `b7a3156eb315a8eda450f9fce9ab4772fb81d538e36f4d213b9b9ee0a83e7119` | [Trix](evidence/solo-unlocked-trix/hold-90000/090000.png) |
| Dora | 90,000 | `3f6a6450f17a85482aba9fbd35153ff906638d165ed4713932817f8b7c2fea7d` | `b7ca634488c968e9f453592de5003466c0d5625dcafa6f96f233bfc8353117c1` | [Dora](evidence/solo-unlocked-dora/hold-90000/090000.png) |
| Goah | 118,000 | `ca3b5f20c9308077c850aa11a2ff6d12b4f924a8925dc3ff9c94acc2704db59e` | `c60c2dd7d1dd6207b465e798128c15af25193741a99f5f70fc5a0d57edf0197b` | [Goah](evidence/solo-unlocked-goah/hold-118000/118000.png) |

## Subsequent saved checkpoints (boot audit pending)

Another 12,000-frame checkpoint-loaded continuation for each hero used the
candidate-state hold: Stern, Trix and Dora used `aim`, and Goah used
`jump-up-right`. The full input streams, checkpoints, summaries and
sampled images are saved. These endpoints have **not** been independently
boot-audited. The final Trix sample shows a Continue screen, not a living
Trix; Dora's shows a prone avatar. None establishes uninterrupted identity,
control or survival.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 194,848 | `ee03529dfc14b60fe164dc87bc34e3fd02b05b12eea1293ec75df252d042b7eb` | `07ac8c696db4d866d999b5d5496e0a021f28a2cb6161451f57f2d12b99ddd6a9` | [Stern](evidence/solo-unlocked-stern/hold-194848/194848.png) |
| Trix | 102,000 | `e64485d28ca800c8e34ff95fac89c689415dfd64e0d6cfd11ac37337c433185c` | `24d70fa38820ed329f34457692564f50264b05894a5aba3adf67400d2eaad6ba` | [Continue](evidence/solo-unlocked-trix/hold-102000/102000.png) |
| Dora | 102,000 | `f87e4499fc6741e4980f69426c3b6d2ed712804dd0118d0938b2cd2c51208750` | `d347b35afa8f6f3fc9d34fb73257940935d3b8f56ede8c31e1d20269499be7e8` | [Dora](evidence/solo-unlocked-dora/hold-102000/102000.png) |
| Goah | 130,000 | `84b962992b2be1ed3cc6edd750f49ebd2d138221113c047b891cc8c8499d985a` | `bd78bbecf7d85c33753f72b146f9f0707916daf7f17667b9672e2b28162b21b6` | [Goah](evidence/solo-unlocked-goah/hold-130000/130000.png) |

The [Stern 164,848 boot audit](solo-unlocked-stern-164848-audit.json) later
passed with both locks off. Separately, checkpoint-loaded field traces matched
the next saved checkpoints and both candidate bytes stayed 0 for Stern frames
164,849–182,848, 3 for Trix frames 72,001–90,000, 1 for Dora frames
72,001–90,000, and 2 for Goah frames 100,001–118,000. Raw traces and summaries
are under the corresponding `hold-<frame>/player-fields/` folders. This is
not evidence of uninterrupted identity, active control or survival.

On resuming from a checkpoint, the continuation generator now sends a neutral
first frame before observing the loaded state, rather than sending a direction
while the state is unknown. This is a conservative input-policy change, not a
validated rejoin fix; earlier input streams remain unchanged. The updated
policy has a focused unit test.

## Neutral-first loaded continuations (audit status updated below)

Each candidate was extended 12,000 frames with a neutral first loaded frame and
candidate-state hold. Stern, Trix and Goah used `aim`; Dora used
`jump-up-right`. Full streams, checkpoints, summaries and ten sampled images
per segment are saved. Trix's [103,200 sample](evidence/solo-unlocked-trix/hold-114000/103200.png)
shows Trix after the previous Continue screen, but this does not establish
continuous identity or a validated rejoin policy. The 114,000 sample shows a
prone figure with a Trix HUD. Other final samples show Stern at a castle, Dora
at the forest wall and Goah in combat. None establishes an ending or continuous
control; these new endpoints have not been independently boot-audited.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 206,848 | `bbbb65cdcb36175e971a2eea9720d0e59372ead0511442882b6c473338b34954` | `c7e223e0b0a385226335e2e8fdd2fa58525eab9ae803ead532077c84e1c821d5` | [Stern](evidence/solo-unlocked-stern/hold-206848/206848.png) |
| Trix | 114,000 | `098e85a6a3b8f7267765391c26af348b2657b73518c5c7511e0a7d8608774020` | `92351a8fb689f486fd8682b7e2173be8464884ddafe6ea1cafec9ca83e687ceb` | [Trix](evidence/solo-unlocked-trix/hold-114000/114000.png) |
| Dora | 114,000 | `09a08ca93dff3e00b18bc78c21f1ee5a02d02bee241ee1164e43e8ce448212aa` | `b19cb2713b5b6a5807399db898c80ccfbadcdd4d3b0f85cd02b79cac79ee50d2` | [Dora](evidence/solo-unlocked-dora/hold-114000/114000.png) |
| Goah | 142,000 | `57aac9881be04d490de304aad0cd3f7e8a98868de5bdb9d3a1c9c91938070c33` | `16545ae761a582d4ea0b9a47873c1f890268d77c9345ce419eacd1bb7b8c7453` | [Goah](evidence/solo-unlocked-goah/hold-142000/142000.png) |


The independent boot audits to [Trix 90,000](solo-unlocked-trix-90000-audit.json)
and [Dora 90,000](solo-unlocked-dora-90000-audit.json) matched the saved
states with zero health and magic lock frames. Their later endpoints remain
unaudited. Checkpoint-loaded traces of the neutral-first 12,000-frame
segments also matched the saved states: both candidate bytes remained 0 for
Stern (194,849–206,848), 3 for Trix and 1 for Dora (102,001–114,000), and
2 for Goah (130,001–142,000). Raw traces and summaries are saved in each
`hold-<frame>/player-fields/` evidence folder. These fields remain unvalidated
as identity or liveness oracles and the traces are not boot audits.


The independent boot audits to [Stern 182,848](solo-unlocked-stern-182848-audit.json)
and [Goah 118,000](solo-unlocked-goah-118000-audit.json) matched the checkpoints
with zero health and magic lock frames.

## Next saved candidates (audit status updated below)

Each neutral-first, candidate-state-hold continuation used `aim` for 18,000
frames. Stern's ten samples all show identical x/lane/state/scroll, indicating
a likely stall. Dora ends on a Continue screen. Trix appears at a forest
barricade and Goah at a village. None establishes continuous identity, active
control or an ending.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 224,848 | `5377d46566e55dad39b8870232d9d998a4699b0c72cbfa13bafc1270f12b4e42` | `3fb2844ddddd6addcdd5663c8f709596f801ac5812e1bac636bfadf04ec89cd2` | [Stern](evidence/solo-unlocked-stern/hold-224848/224848.png) |
| Trix | 132,000 | `b9f55daecbe47242392bede9b982e62a2686bfb8054167456d92d664df8d47f6` | `065b682c7c6161a129d9180986c910d51c834550323d2039e7ad64d93e4666f8` | [Trix](evidence/solo-unlocked-trix/hold-132000/132000.png) |
| Dora | 132,000 | `32e87be945845621e7160f45fd72eb373d17f76ac7fb6f555ba808551b6e0924` | `e334373c0c9ba6ff0707cfa6dd67b46845f8f39ba2be96285ba540dc4b7693e0` | [Continue](evidence/solo-unlocked-dora/hold-132000/132000.png) |
| Goah | 160,000 | `3bbc78916e0973e6cbef99c2639e6ba3918df853fafa0b663c4e102f9d56738d` | `2ad7ef9f69cb176307b43ac413f4cd026354850970b5a55879f778f98734b77d` | [Goah](evidence/solo-unlocked-goah/hold-160000/160000.png) |

## Stern castle route experiments

From the earlier 206,848 checkpoint, three 6,000-frame, neutral-first trials
used `up`, `jump-up-right` and `left`, respectively, all with candidate-state
hold. Complete segment inputs, end states, summaries and sampled images for
all three are under [castle-route-trials](evidence/solo-unlocked-stern/castle-route-trials/).
The left trial remained at the castle edge; both up and jump samples reached a
different castle/exterior view. The jump trial appears farther along and is the
next exploratory branch, not a demonstrated clear or validated identity. Its
full boot-prefix input is `inputs-to-212848.txt` (SHA-256
`09ad92571537aac6dbc8ecc5cb376c3ebb9e21e22da86a7c2cb35343ecee6dd9`),
and its checkpoint SHA-256 is
`c0f46e9ed7ea9477dda70b2f7685ee23b3fdd79b7c92e4e0f39cde82b90482c5`.
This branch does not include the stalled 206,848–224,848 `aim` segment and has
not been independently boot-audited.

## Latest saved candidates (boot audits pending)

Another 18,000 frames were generated with the neutral-first, candidate-state
hold policy. Stern's castle-jump branch and Goah used `aim`; Trix and Dora used
`jump-up-right`. Sampled Stern reaches a ship, Trix and Dora are in the forest,
and Goah is by a village wall. Dora appears in the last sample after the prior
Continue screen, but identity, rejoin success and control are not established
continuously. No ending is established.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 230,848 | `d0b692b4bd194620aa6e822c7df5e8bda962fc3de54104542912604d6de43128` | `eaaa234e32528974e43943090222a7df88d769b1dc205f2dbad45197b940d29a` | [Stern](evidence/solo-unlocked-stern/hold-230848/230848.png) |
| Trix | 150,000 | `460a1a2b6983f55962bf2fb7f0455b3e0719f4003122d8b6e2ed8b814c778d05` | `d97a839bc8a38d064fa04891f0802992f10a2bfb58ab35191b9b92b320b89122` | [Trix](evidence/solo-unlocked-trix/hold-150000/150000.png) |
| Dora | 150,000 | `07fd8b8d2ae3fcd5c310e4430ae2a185b5fe28232e45e50bc6dc3f3189a23f0b` | `3418d7045179d0ed92c469b99b26053adf37f8567e0c60983d2a6527a87f2c9a` | [Dora](evidence/solo-unlocked-dora/hold-150000/150000.png) |
| Goah | 178,000 | `f64378cb67815e49a97cd20dcaac1c63751f1d087b00303ad7ba713fdbd89144` | `24594c91ef9560615a2730c324eaf0317952322c31fc86ddc02da6a6a92ff952` | [Goah](evidence/solo-unlocked-goah/hold-178000/178000.png) |

Checkpoint-loaded traces of the preceding 18,000-frame segments matched the
saved endpoints. Both bytes stayed 3 for Trix, 1 for Dora and 2 for Goah. For
Stern the first byte stayed 0, while the second was 0 for 17,997 frames and
255 for one frame each at 213,404, 217,233 and 227,665. Their meanings remain
unvalidated; do not treat these counts as identity or liveness proof. Raw
files and summaries are under the corresponding `hold-<frame>/player-fields/`.

## Further saved candidates (boot audits pending)

Stern and Goah used `jump-up-right`, Trix and Dora used `aim`, all for 18,000
frames with neutral-first candidate-state hold. Stern is on a ship, Trix and
Dora remain in a forest scene, and the Goah endpoint shows a tombstone; these
samples do not establish survival, continuous control or an ending.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 248,848 | `03a9ac9766d6e47bc7cd6d9b73fea2e22bae605aa0b3f366ed67b10002e78c98` | `4b42724acca3ce88fb6fc48673a6880c905bfc4f2a6123447f6ce7cf250d903b` | [Stern](evidence/solo-unlocked-stern/hold-248848/248848.png) |
| Trix | 168,000 | `490e5a553a6be5e14124007073971f867e57966d8c126ed1bc9b22fda87d81c5` | `98efd79dbc77066919a3785b1e2a69ca517e916dcebfa0bdf8aa657a41fadef7` | [Trix](evidence/solo-unlocked-trix/hold-168000/168000.png) |
| Dora | 168,000 | `f65c54df9fcafcc35e909f2636e1af5a0cc1a13c121bad1c6f5498aebe02f45d` | `23114186aa88dee36a75d8dbe79eaaa2f592fbaecb5ad43c819248fc9346efe5` | [Dora](evidence/solo-unlocked-dora/hold-168000/168000.png) |
| Goah | 196,000 | `63d120083ab7195225f4a13d211f7edc71bae99407809b83543f7fea77a55fca` | `faa67ce5dfa42ab4c0ae77270ea5067312f2eebaa4d84297bb328eee9d4e38a1` | [Tombstone](evidence/solo-unlocked-goah/hold-196000/196000.png) |

Independent boot audits to [Trix 132,000](solo-unlocked-trix-132000-audit.json)
and [Dora 132,000](solo-unlocked-dora-132000-audit.json) matched their states,
with zero health and magic lock frames. No life, identity or ending inference
follows from checkpoint equality.

## Latest continuation candidates (boot audits pending)

The next 18,000-frame segments used `up` for Stern and Dora, `jump-up-right`
for Trix, and `aim` for Goah, with neutral-first and candidate-state hold.
Sampled Stern is on a ship, Trix and Dora at a forest ledge, and Goah's endpoint
shows Continue. None establishes continuous identity, survival or an ending.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 266,848 | `194dfe2cd5d500014f17e24c7e489a85a85e52fca7162f08292b1044d9f25053` | `5a0db3f9b1e5b193c49f481ccd20ae2190062fb0e25bb4e60fa46d30cc7140db` | [Stern](evidence/solo-unlocked-stern/hold-266848/266848.png) |
| Trix | 186,000 | `c1c77ab3f5521114ba82012e9f3af5178ec409682fd85347c33efaccd6d3dcca` | `adc79ebb86028ec18a0f115c1e53c24072514c903ae5bf8cf179ba5922a5420f` | [Trix](evidence/solo-unlocked-trix/hold-186000/186000.png) |
| Dora | 186,000 | `cdff4b692706eca70504a884ad1f441db0c7bcca489990ae281eeaa062e9af69` | `4b13fd972cc6922f9a80d1741642e9a49145504cefe6197041b52de7fa7c6b0a` | [Dora](evidence/solo-unlocked-dora/hold-186000/186000.png) |
| Goah | 214,000 | `36dc8dac8b8f8974308bdbabf6326c7a827dd92bc4312dd75b3903485e1845f4` | `2ad3d112998b308ca32ecf500e5fdc86b7c2b9532755e176a655776b5ee77bf4` | [Continue](evidence/solo-unlocked-goah/hold-214000/214000.png) |

Independent boot audits to [Stern 206,848](solo-unlocked-stern-206848-audit.json)
and [Goah 160,000](solo-unlocked-goah-160000-audit.json) also matched their
checkpoints with zero health and magic lock frames. Later endpoints remain
unaudited and no continuous identity, control or ending follows from this.

## Subsequent checkpoints (boot audits pending)

A further 18,000-frame continuation used `aim` for Stern, Trix and Goah and
`jump-up-right` for Dora, with neutral-first and candidate-state hold. The last
samples show Stern on the ship, Trix and Dora at a forest ledge and Goah at a
village wall after an earlier Continue screen. These are sampled exploratory
states, not evidence of continuous identity, successful rejoin or an ending.
The apparent obstacles need route-specific investigation.

| Hero | Frame | Full input SHA-256 | State SHA-256 | Sample |
| --- | ---: | --- | --- | --- |
| Stern | 284,848 | `1b42e1f3cc5366e83a6fc9287bcac1211d0db5d798458660aeb68c8cab699aea` | `d046627087653fcca0c06294489f9ae9bfa5ac77cf6c370f5060881ed82caca1` | [Stern](evidence/solo-unlocked-stern/hold-284848/284848.png) |
| Trix | 204,000 | `89711d7af401660a8b562688c6937d309899a707c04f096da278017b2dd18478` | `2001763b8770893a8cc7339bacb75e1aac7453dbe11bdb8d133bb23464e863fc` | [Trix](evidence/solo-unlocked-trix/hold-204000/204000.png) |
| Dora | 204,000 | `f83596205b0ddc370b6969d44e3cc585393275b5fd836bca32def88e4410617f` | `bf72058e62c938fd3eae4b777d33801c9e9fa160c9e859760508f46bc32c21d3` | [Dora](evidence/solo-unlocked-dora/hold-204000/204000.png) |
| Goah | 232,000 | `563279ee17ba1b14a3e0c2bf184ed54f6c71b5225c37d259adb485c0bb8b40d7` | `b16ed5eaf7b7f2b3e58db936bbf7048801f9add690de43553e5834c5d042b34f` | [Goah](evidence/solo-unlocked-goah/hold-232000/232000.png) |

## Route-specific experiments in progress

`--mode ledge-jump` is an experimental one-shot navigation policy: it tries to
line up at a configurable screen x (default 160) and native lane depth at most
208, commits eight frames of Right+Jump followed by 85 frames Right, then
returns to combat steering. The defaults are borrowed from an earlier practice
probe and are not validated for these forest scenes. Candidate-state hold and
Coin/Start retries retain their existing limitations. Its configured coordinates
and actual launch frame, if any, are recorded in the segment summary.

The first route-specific 6,000-frame trials have been saved under each hero's
`route-trials-dec` evidence folder (segment input, native state, summary and ten
images). Each starts from the latest previously saved checkpoint. None has
been independently boot-audited. The ledge-alignment trials never launched:
Trix's sampled lane reached 264 and Dora's 256, not the guessed maximum 208;
Trix ended at Continue. Stern's `right` trial reached scroll 415, versus the
starting 383, while `up` and `jump-up-right` ended at 383 and 391 respectively.
Goah's three trials (`up`, `right`, `jump-up-right`) ended at scroll 431 with
the village wall still visible. Scroll and screenshots are only observations,
not proof of progress, identity, survival or control; further route-specific
trials are needed.

Stern's `right` trial was retained as an exploratory branch at frame 290,848.
Its full input SHA-256 is `5b4169412bb759f695a4b54f2e52b97f4c524023de4fcb4694df7df3a5538eb8`;
its state SHA-256 is `b33245219a3aa5d6127fcee29f759cb0c3a6d1c0f545a537e72c4e9a99aa468d`.
The final sample shows Stern and enemies on the ship, not a clear. The branch is
not independently boot-audited. New trials use a 264 lane launch threshold on
prior Trix/Dora checkpoints and lower-lane controls for Goah.

### Follow-up branches

The Trix and Dora 264-lane tests launched their one-shot jumps at frames
186,002 and 168,002, respectively, but their ending images still show the
forest ledge; Trix showed Continue in a later sample. Both are saved as
exploratory branches from earlier checkpoints, not replacements for the longer
streams. Goah's `down-right` trial from 232,000 visibly entered the marketplace,
while the `down` trial remained near the wall. Both trials are saved with full
segment evidence. Stern's ship `aim` continuation ended at 308,848 on the same
sampled ship scene. No new branch below has been boot-audited or proves a
continuous hero, control or ending.

| Branch | Frame | Full input SHA-256 | State SHA-256 | Evidence |
| --- | ---: | --- | --- | --- |
| Trix aligned launch | 192,000 | `b114200614a27b5f668afcbc8d217c6ee42bafc337c9e7b5040c81e4d2156522` | `8b88195ed0a76073209a0303ca06675177633b11ab3beaba5b3f334e255ebb1c` | [samples](evidence/solo-unlocked-trix/route-trials-dec/ledge-lane264/) |
| Dora aligned launch | 174,000 | `86c2bcd80c9f8c5e59583eb8fa0ea68bbc1d48eb332defb6958f1b6643b26998` | `82e522e4fb6bd1115f13337fa127a860b7888b7518571602e8fa40c72c057117` | [samples](evidence/solo-unlocked-dora/route-trials-dec/ledge-lane264/) |
| Goah down-right | 238,000 | `86e6acdbb7204c42b144cfba50edb2d308e0d911c7ca04b574c73f7cbe96b06e` | `b85460a8a2b66cddbec716a216199e995ed2dbf098f9802c033a0475479eb857` | [marketplace](evidence/solo-unlocked-goah/route-trials-dec/down-right/232600.png) |
| Stern ship | 308,848 | `a906498ac1c487cb3100db5c347492139bfa8ad4f3f812c294ece1628e0c6fba` | `e3aeeb7a98b100e4dc4169a786936e512702d86a38a1431a3c12681665ff8166` | [ship](evidence/solo-unlocked-stern/hold-308848/308848.png) |

The 264-lane Trix and Dora jump segments were separately replayed from their
loaded checkpoints while sampling twelve frames each; both end states matched.
The frames are saved under `route-trials-dec/jump-frames/`. Trix is visible over
the gap at 186,102 and absent from the view at 186,142; a later Continue was
sampled. Dora is visible near the ledge at 168,102. These images do not prove
an exact cause or a successful crossing. Two more Stern 6,000-frame trials
from 308,848, `down-right` and `jump-up-right`, both ended on the ship at scroll
415; full evidence is saved under `ship-next-*`.

Goah's next 18,000-frame `aim` continuation is saved at 256,000; its last sample
shows Goah near a marketplace doorway. Input SHA-256
`9398c4d88339eb369f8045e2dadc0476782fe4efb02fe83441f9e36eb067c096`, state
SHA-256 `5ae3a54b50ad9e8d4eabddd4732b3a0ccd7d166aae5d69d37a3ffc089d9737ef`.
See [sample](evidence/solo-unlocked-goah/hold-256000/256000.png). It has not
been independently boot-audited and does not establish continuous identity or an
ending.

Five further 2,400-frame launch-position tests are saved in the Trix/Dora
`route-trials-dec/launch-x*` folders. Trix's 185, 210 and 230 targets all
launched and later showed candidate state 26, with samples returning to the
forest ledge. Dora's 185 and 210 targets also launched after retry attempts;
the ending samples remain at the forest. These results do not establish a
crossing or uninterrupted identity.

Goah's 18,000-frame `down-right` branch is saved through 274,000. The last
sample shows Goah and a large enemy with a health bar in a castle courtyard;
it does not establish an ending or continuous control. Input SHA-256
`ac4903ba199ca154af82edbd503cbb4405ebeff1d24cebadcaa5b9ddc74b1355`, state
SHA-256 `0440ffc9b484c887118c53f8fa177b00fe3bfc4385b945813e6678fc31f6116e`.
See [sample](evidence/solo-unlocked-goah/hold-274000/274000.png). The branch
has not been independently boot-audited.

The experimental ledge policy also accepts `--jump-direction` (64 Right, 80
Down+Right, or 96 Up+Right), recorded in new summaries; default remains Right
and earlier input streams are unchanged. This only changes a trial policy and
is not a validated game-mechanics claim. Diagonal tests were launched from the
same earlier Trix/Dora checkpoints.

Five 3,600-frame diagonal ledge tests are preserved under the corresponding
`route-trials-dec/launch-x*-up` and `launch-x*-down` folders. Trix reached
candidate state 26 in all three and later appeared back at the ledge. Dora's
Up+Right trial reached sampled scroll 335 from 303 but remained at the ledge;
the Down+Right trial ended at scroll 303. None establishes a crossing.

Goah's 18,000-frame `aim` continuation is saved at 292,000, input SHA-256
`c67e0e68021388d62992ebba4043b259dfac7e582f4c1b3f42836cc47d3f1182` and state
SHA-256 `6c526eab9366e6bd37826d1dc95ad61a961d02fd8a5069cf96653888cefeaae7`.
The [last sample](evidence/solo-unlocked-goah/hold-292000/292000.png) shows Goah
in a courtyard; the final nine samples have identical position/scroll and
indicate a likely stall. It is not boot-audited and proves no ending.

## Later boot audits and running-jump trials

Independent full-boot replays matched [Stern 284,848](solo-unlocked-stern-284848-audit.json),
[Trix 204,000](solo-unlocked-trix-204000-audit.json),
[Dora 204,000](solo-unlocked-dora-204000-audit.json), and
[Goah 232,000](solo-unlocked-goah-232000-audit.json), all with zero health and
magic lock frames. Endpoint equality is not proof of identity, control,
survival or an ending; Goah's 298,000 and Stern's 308,848 branches extend
beyond these audits.

The documented running-jump input sequences from the earlier practice-lock
[forest investigation](roster-scene2.md#verified-running-jump) were added as
an experimental unlocked continuation mode. These checkpoints are not known to
match the earlier starting states; the policy begins at the first observed
candidate active state and a Coin/Start retry can interrupt a script. Four
600-frame trials from Trix 186,000/204,000 and Dora 168,000/204,000 are saved
with inputs, checkpoint states and 30-frame samples under `route-trials-dec`.
The Trix 186,000 run was interrupted by a retry before the script ended. The
Dora 168,000 sample at 168,210 shows an empty gap view and later candidate
state 26; none demonstrates a far-side landing. These are not clean crossings.

Goah's 6,000-frame courtyard `up`, `jump-up-right`, and `right` trials are also
saved. The jump sample shows combat beyond the courtyard, so it is retained as
a candidate 298,000 branch. Full input SHA-256
`5433681fc28aca00a17abc0330716506ef86ca61fbfedfba4a4f7c27aeceabbb`, state
SHA-256 `5cafc27d7b5970f9fc77a97e38cf7e9c9247d0e01984e5fb34532fd7d88d2226`.
The Up endpoint shows a tombstone, and Right stayed at the courtyard edge.
The chosen branch has not been boot-audited and proves no clear.

Goah's 18,000-frame `aim` continuation from 298,000 is saved at 316,000. The
last sample shows Goah in a tavern; sampled retries occurred and this does not
prove continuous identity, survival or an ending. Full input SHA-256
`c891bb99da9b9290d7c54dac7373d4074afe81e9a209f5ed5e40ef65734760ad`, state
SHA-256 `e603e68ce4c771a98f38162e6ebca6c813e2b950bce1d6e5a7afdbe5a547ce6c`;
[sample](evidence/solo-unlocked-goah/hold-316000/316000.png). It is not
boot-audited. Stern's alternate 18,000-frame `jump-up-right` trial from 290,848
also ended on the ship; segment evidence is in `ship-jump-18000`.

The continuation tool now exposes the existing `courtyard_boss_input` steering
as an experimental mode without practice-lock bits, to test the documented
rope/exit behavior from this unlocked branch. It is a policy, not evidence
that the trial succeeds or that old practice checkpoints match this one.

Eight 600-frame `running-jump` tests vary only the first Right duration after
an initial short jump: Trix 20/35/50/60 (from 186,000) and Dora 21/31/41/61
(from 168,000). They are saved under `route-trials-dec/running-lead*`. The
Trix tests and Dora 31/41/61 end in candidate state 26; Dora 21 ends visibly at
the ledge without an observed retry, not across it. The Dora 21 endpoint is
saved as an exploratory 168,600 checkpoint and full prefix (input SHA-256
`7a45e85d888c91ab5185fc872136e0c709178cfa967b91a6a605df5a5e120c35`, state
SHA-256 `5fb6c0594838de257ef340440c105ed18b199f7c29e2c415e8ba5d8db627afec`)
for further trials. None is an independently boot-audited crossing.

Goah's 18,000-frame `courtyard-boss` continuation is saved at 334,000; the
last sample shows Goah in a desert combat scene, not an ending. The input
SHA-256 is `caf4fab229403e1a7bdef2011b25577724d82a4132c0611632ea9647dc4ef4f9`
and the state SHA-256 is
`cfc9c8b302d8828e8771888446c0f0fdbe86c1c4a4be0fc3b803b40abd04e46a`.
This later branch remains unaudited, and the screenshots and retries do not
prove continuous identity or control.

Four 600-frame running-jump tests from the exploratory Dora 168,600 state used
leads of 21/31/41/51 and are saved in `upper-running-lead*`. All ended in
candidate state 26 after a retry; leads 41 and 51 sampled actor state 25 during
the attempt, but a far-side landing was not established. These are exploratory
checkpoint-loaded trials, not boot audits.

Goah's next 18,000-frame `aim` segment is saved at 352,000. The last sample
shows Goah in a gold-walled interior and the final four samples share position
and scroll, indicating another likely stall. Input SHA-256
`83d67cb2e26bb66737b36e95496239fc045711d3a92a92cd60d4578e8bd37cd2`, state
SHA-256 `cbcbaa09d314701a65815d1127252c6c163b21ab5bc974c940ae29e8d26ba628`.
See [sample](evidence/solo-unlocked-goah/hold-352000/352000.png). This is not
a boot-audited ending or continuous-identity claim.

Three 6,000-frame Goah trials from 352,000 are saved in `pyramid-up`,
`pyramid-jump`, and `pyramid-down`. Up and Jump+Up+Right stayed in the sampled
interior; Down+Right reached an outdoor battle by 352,600. The Down+Right
endpoint at 358,000 is retained as an exploratory branch; its final sample
shows a Goah HUD but does not clearly show Goah, so neither active control nor
survival is established. The full input SHA-256 is
`165e705fd977cc85637905e0d8806471d3a4c452e64d0e662f28d19d2da054d3`, state
SHA-256 `13ab41e3d222fd5cfdcf3bf9a78be7ce8bb06e561bce9d3568e53b8f13f4ff49`.
It is not independently boot-audited.

A checkpoint-loaded trace of Goah's 352,000–358,000 exit segment matched its
endpoint; both unvalidated candidate bytes remained 2 for all 6,000 frames.
The raw trace and summary are saved in `pyramid-down/player-fields/`; this is
not a boot audit or identity/liveness proof. Goah's next 18,000-frame `aim`
segment is saved at 376,000, with Goah visible fighting in the final sample.
Input SHA-256 `a79feda104998871d5f3160e1fdd2cd3c97e44ae7f0ae527b9303b48a70409d0`,
state SHA-256 `97984290bc54523c42582a542939e218eceef5b44f445133d554b4156c88dfba`;
[sample](evidence/solo-unlocked-goah/hold-376000/376000.png). This endpoint is
not independently boot-audited and does not establish an ending.

Further 18,000-frame continuations are saved for Goah (from 376,000 using
`aim`) and Stern (from 308,848 using `courtyard-boss`). Their final samples
remain in the rooftop battle and ship, respectively; no ending is shown.
Goah's 394,000 input SHA-256 is
`2fd4afccaef424dc100bce759fd545c435f80974a1304d9c9ea5fb3d30cd7662`, state
SHA-256 `55c5264ceadcd57936bb096a20a9176ed290d63078204aa4855b2a3594a078bc`.
Stern's 326,848 input SHA-256 is
`0b51f23e16eb44333088ace496f236f69baaf598ee6428c3236f338436b9404d`, state
SHA-256 `d558959ca74b8f1b65549a5d93c90ff5978bd8b3aaa8a837102f9b514f396ce3`.
These newer endpoints are not independently boot-audited; sampled HUDs do not
establish uninterrupted identity, survival or control.

Four further 6,000-frame route trials are saved in `bridge-up`, `bridge-jump`,
`ship-late-right`, and `ship-late-down`. Goah Up reaches a view on the bridge;
the 400,000 branch input/state hashes are
`6683e27ee3cddc6aba36f491274443b7a88c4bccbc609c995bf706b1bf8af9c4` /
`f5852e5c2e471e7524fdaa6375f2b5f9285a6650401b3e4e14fa0f7904ca6339`.
Stern Down+Right reaches the other side of the ship ramp in the sampled image;
the 332,848 branch hashes are
`145f20329520800ddb9658009e0e9572d13c1ac65211eea387ec58ccc7ea5f62` /
`e6152625f9a0a0353a5289ccf6f67c095b42848bd99b7f9706ef3d3e708913b5`.
Neither new branch is boot-audited or establishes an ending or continuous
identity/control. Both are being continued.

The next 18,000-frame continuations are saved. Goah used `right` from 400,000
and ends at candidate state 26 in a cliff-side battle; the final HUD alone does
not establish a living or controlled Goah. Full input/state SHA-256 at 418,000:
`f1f37499d29264f31504a34f5e4523edf98726c0e9b2c697c74df5ba1aafcbfd` /
`bd82bdb059084685312f6b1ea7857f975ff9a633af8052ae13682b3743aebcad`.
Stern used `aim` from 332,848 and the last sample shows the ship interior and
Stern HUD, but no clearly visible Stern. Full input/state SHA-256 at 350,848:
`9bce21a297f85abcc2dba922070da9e77176c8f8f86be043ed718f8cf906c443` /
`70655bb70e56b15de87bf2148970dd513c3eaaab284b7b0b61aba7fe566796bd`.
Neither endpoint is boot-audited, and neither establishes survival, identity,
control, or an ending.

The independent full-boot audits for [Stern 308,848](solo-unlocked-stern-308848-audit.json)
and [Goah 358,000](solo-unlocked-goah-358000-audit.json) matched their expected
states and reported zero health and magic lock frames. They do not prove
uninterrupted identity, life or control.

Further `aim` segments are saved at Goah 436,000 and Stern 368,848. Neither
last sample clearly shows the hero: Goah is in candidate state 26 at a gap and
Stern is in candidate state 65 inside the ship; repeated retry attempts appear
in their summaries. They need careful recovery and independent boot audit; no
ending is established. Full input/state SHA-256:

- Goah: `8864f608dd1507255df4c7cc9a2f6a33d032c7a274a45f4107a62f36b3c39bce` /
  `a9c9bf68095afc21a8a272ca0ee0410049b81afb7c2f8601a7cef4967fb8b938`.
- Stern: `d52e4976354d4f6dcbccb51070cfe02d47129d7c77cc641fc96b43648339665d` /
  `919c87da21dc9ad87d426daad0eba6d782ad0fb06450e76f9638dd17a36f66b2`.

Recovery and alternate trials are saved. Stern's 6,000-frame continuation from
368,848 shows Stern again at 374,848 after the previous candidate state 65;
that image does not prove continuous identity or a validated rejoin. Goah's
6,000-frame continuation to 442,000 ends at candidate state 26 with no clearly
visible hero. A 12,000-frame alternate `aim` branch from Goah 400,000 ends at
412,000 with Goah visible on the left of a gap, after retry attempts. It does
not establish uninterrupted survival or control. These endpoints are not
boot-audited. Full input/state SHA-256:

- Stern 374,848: `a1af0bec77d820f1d007ae6800425bfa0662d7b3f04c8d657ae7dda9f2c5714b` /
  `1a6bb018b4f87f926a0c4db308a477f057bd0e0669145ac01faf392d7abe7cda`.
- Goah 442,000: `fa327e45a51fea384f9d89300fe223c63db79f8363176bd06d22623012854b79` /
  `cc26b85af5c222b2d1c660e24f5f0ca4522d7efa708f2b11b3de8803909b1f76`.
- Goah alternate 412,000: `fa6201e1ed447c0bbb8f0c7463ae5b3e741be25f4b553901cf8dddea389c4c08` /
  `70fc975b9a6e1823bad3921734d70661056ff4b1284042c323ecd12989d326e6`.

The no-lock continuation generator now supports optional explicit hexadecimal
target handlers, target-only aiming, configurable attack/jump pulses, and aim
reach. Defaults preserve previous behavior. These are experimental targeting
controls, not validated semantic labels for handlers. The Stern ship state has
visible tentacles and native objects at handler `0x70f90`; targeted and mixed
combat trials have been started, alongside two Goah gap approaches.

The 6,000-frame Stern `0x70f90` target-only and mixed-target trials are saved in
`tentacle-only` and `tentacle-mixed`. Their inputs and end states differ, but
both final samples remain in the tentacle encounter. The target-only endpoint
is retained at 380,848 for exploration (input/state SHA-256
`c2515c6c4b9cea72ef12c05b03d0571bf185255131a061aba8301ff3278aab65` /
`c962ab704630df3d51f7df6097c7f39d79481c3b482b736ff311c32f1b8bc525`).

Goah's alternate 412,000 gap approach was tested with `jump-up-right` and
`down-right`; complete trials are saved as `gap-jump` and `gap-down`. The jump
trial's final sample shows Goah fighting on terrain beyond the gap after several
retries. This is not evidence of a clean crossing or continuous identity. Its
418,000 full input and checkpoint are kept separately under
`unlocked-opening/gap-jump-branch/`, because another branch has the same frame
number. Input/state SHA-256
`cac15de43484a6410bb0b1d5e002fa283be1e4f262900d7999458f7196e19890` /
`e5c51e86aa24f4b5e6bae7ca03eba466561895be22d603b7f54ba9f8bcd1cb1c`.
Neither new branch is independently boot-audited; both are being continued.

Stern's 18,000-frame target-only continuation reaches a sampled GO Right prompt
inside the ship at 398,848, with Stern visible. The input/state hashes are
`db2d9d3bcf2be299bfe879e199f5ef9c00114ed8d8293c6dec48acef9827051b` /
`80e14e2e9a34386431f78645ea14358be9089bcaf227e6e4a60c6d1a8b2f03c4`.
Goah's alternate gap-jump branch is saved at 436,000, ending in candidate state
26 with no clearly visible Goah; input/state hashes are
`9ebcb1b81af75830c1fb97136d4969872aafa95d966ecc95dd669fc3cb18f8ef` /
`a90649face09263340c8fecfb194e37f2180e5c3db87119ccbc5d689837d048c`.
The Goah files are under `gap-jump-branch/`, not the separate 436,000 branch.
Neither endpoint has been boot-audited or establishes an ending or continuous
identity/control.

Stern's 18,000-frame `right` continuation to 416,848 remained in the ship and
its summary records candidate state 65 at the end, with retries every 600
frames throughout the segment. The final sample shows a prone figure amid
ship enemies. This suggests the candidate-state hold may be stalling, but does
not identify state 65 or prove the cause. Input/state hashes:
`a3526bd2f9336b2adf6c247cf6f0e0f5a8b5ec807ba84fd52f7cf558f43ca059` /
`90baa91162639c462a48381b798fafd5befcf0ecb5a203e44a761d04b169d2dd`.

Goah's alternate gap branch continued 12,000 frames to 448,000 and shows Goah
at a skull-shaped scene in the last sample, after several retry attempts.
Input/state hashes:
`ac210f6aaefdeac66cc8639daa5bf5da84aec9e3a637a97b737ddb71283b72d7` /
`a59eb0fd19ea0743bbc909799d48564295740dab7ebac4d536d43b100eb6cc72`.
These branches are not boot-audited and do not establish an ending or
continuous identity. New Stern trials branch from 398,848 with candidate-state
hold **disabled**; direction during selection can change identity and must be
checked, so these trials are not accepted as fixed-hero runs.

Both Stern no-hold 6,000-frame trials from 398,848 are saved under
`nohold-right` and `nohold-combat`. Both ended at candidate state 65 in the
ship scene; disabling hold did not establish escape in these trials. Input
during selection can change identity and neither is accepted as a fixed-hero
run. Goah's alternate gap-jump branch continued to 466,000: Goah is visible
in the final sample at the cliff after numerous retries. Its input/state hashes
are `b064395a92bf6d20f13a630a81ab04c881cc24a01bd68713196874d48c57030c` /
`222c1feed89826c6643c79f28d4495d06fdfaa87750e1047cd323781c426bd97`.
This branch remains unaudited and its samples do not establish an ending,
continuous identity, control or survival.

The Goah gap-jump branch continued under `aim` to 484,000. Samples remain at
the same cliff scroll and repeated retries occur; the final sample has no
clearly visible hero and candidate state 26. This is a likely stall, not an
ending or evidence of continuous identity. The saved full input/state hashes
are `a2afb97f29a295334d442af266009512872fdbf1dce0885e37e1f86578e2d32d` /
`ea9667fcd0af5e3b359e59d323012244610f54df112eb71c64f012bf3624bc58`.
The independent full-boot audit to this branch's 418,000 checkpoint subsequently
matched with zero health and magic lock frames; later endpoints remain unaudited.

The continuation tool now allows experimental `--candidate-states 26` rather
than the default `26,65`, and adds `mash` / `mash-right` action pulses. This
allows testing whether repeatedly suppressing input in candidate state 65 is
stalling Stern's tentacle encounter. **State 65 is not validated**: excluding
it from holds/retries can send action or directional input during character
selection and potentially change identity. These are explicitly speculative
trials, not an accepted rejoin or fixed-hero policy. Defaults remain unchanged.

From Goah gap-branch 466,000, a 6,000-frame `jump-up-right` trial reached a
later cliff doorway at 472,000, with Goah visible in the final screenshot and
no retry attempts recorded within this segment. This is a branch from 466,000,
not a continuation of the separate 484,000 endpoint. The full input/state
hashes are `d2428214ef96d42083f4382c76ad636db52d54becaac896c4a34bd98026f60fa`
and `dfe85cee35c854e2d58dd1ffa6e86af7b3cb8044d41d410cb8873a6c5a2efdfa`.
The right and down-right comparison trials made multiple retry attempts.
These checkpoint-loaded samples do not establish continuous identity, control,
survival, a clean gap crossing, or an ending. Four doorway trials are running.

Stern 398,848 trials excluding 65: stationary mashing ended with Stern visible
among the tentacles; mash-right ended at a visible continue prompt; targeted
combat ended at an attract-like screen. None demonstrates reliable escape or
fixed identity. Dora 168,600 running-jump lead 1, 6, 11, and 16 trials all
ended in candidate state 26; no crossing is established. Segment inputs,
end states, summaries and representative images for these and the Goah cliff
comparisons are under each hero's `route-trials-dec/` evidence directory.

From the Goah 472,000 doorway checkpoint, rightward and down-right trials
reached an interior skeleton room by 478,000; both recorded multiple retry
attempts. The jump-up-right and aim comparisons stayed outside. The rightward
branch's full input/state hashes are
`a3516ab506837fb47007fa08b6787b1e0c7ee23d0ef537be90d1c2b74a7da314` /
`59e0be00a49ee14689605c96c486a0b6ad98fa8d0614a626e8804c20c3bbe3e5`.
Goah is visible in the endpoint sample, but that does not prove continuous
identity, survival, control, or a clear; the branch has not been boot-audited.
Interior combat and rightward continuations are running.

The 478,000 interior `aim` continuation reached 496,000 with Goah visible near
an interior ledge in the final sample; the summary records 20 retry attempts.
The rightward comparison to 484,000 remained amid skeleton combat with nine
retry attempts. Their segment inputs, states, summaries and selected captures
are saved under `interior-496000` and `interior-right`. The selected branch's
496,000 full input/state hashes are
`31eda41ea0ccc17944bc9bb4a6ec04dbc4a6e1a40f3d67c6b162eccf8fc499af` /
`c4108d1b087347ee66dbe4e64ed121fbc42782d0c354316193f806e9e1fce270`.
It is not independently boot-audited and does not establish identity
continuity, survival, control, or an ending.

Independent full-boot replay of the Goah gap-jump branch to 418,000 matched
the saved endpoint, with zero health-lock and zero magic-lock frames. Audit
JSON: `playtest-reports/solo-unlocked-goah-gap-branch-418000-audit.json`.
This does not prove survival, continuous identity/control, progression or a
clear, and does not audit the later 472,000–496,000 branches.

Goah 496,000→502,000 ledge trials compared `right`, `jump-up-right`,
`down-right`, and `aim`. The jumping trial ended with Goah visible at the
right-side doorway after three recorded retry attempts; it was selected for
further exploration. That observation does not prove an uninterrupted or
clean jump. Full input/state SHA-256:
`8fe7b07132645d419b2830ab0b6cdd29527e90663d483b998e7e385dd535f140` /
`25c8410121ae69b295b564ac61bfd1e3514d879bfca772a746490d28fda79c05`.
All four segment inputs, states, summaries and representative screenshots are
saved under Goah `route-trials-dec/interior-ledge-*`. The later 502,000
endpoint has not yet been independently boot-audited.

A checkpoint-loaded 478,000→496,000 player-field trace matched the saved end
state. Candidate byte `0x20b412` was 2 for all 18,000 frames, while `0x2049fd`
was 2 for 17,993 and 255 for seven isolated frames. Raw bytes and transitions
are saved under `fields-478000-496000`. These fields are **not validated** as
identity, survival or control indicators and the trace is not a full-boot audit.

From Goah 502,000, the three doorway routes reached a treasure-lined interior.
The down-right trial reached a boss encounter at 508,000, with Goah visible
and a boss health bar, after five recorded retries in the segment. Its full
input/state hashes are
`863852195c03b9b832c41c894c68be357c6dd3cee6e0ae5d663248a8392c016b` /
`2d7cce18cfc8aaf93154b5919185be7040089c28167e5f26a3794703da73fd32`.
All three trial segments and representative screenshots are under
`route-trials-dec/next-door-*`. The 508,000 checkpoint is unaudited and the
samples do not demonstrate a boss defeat, a clear, or continuous identity or
control. Boss continuations are running.

The Goah 508,000→526,000 `aim` continuation produced a near-empty boss bar at
515,200 and showed Goah on an outdoor stone area at 520,000; the final 526,000
sample shows clouds and a Goah HUD. Twelve retry attempts were recorded during
the segment. These sampled frames suggest scene progression but do not by
themselves prove the defeat event, identity continuity, control or an ending.
Full stream/state hashes:
`1e7b09ddcbc0a0a138657c8a1d420a8ce57e13e2e0425a9db7034e548b56b552` /
`bf139d20743b63086749c375de478e63feeb0025cc5a83b6aa6c2c072377ed1e`.
The boss segment and its two 6,000-frame comparison trials are saved with all
sampled images under `route-trials-dec/boss-*`. The selected later branch is
not boot-audited; a post-boss continuation is running.

Goah 526,000→544,000 `aim` samples include a Continue prompt, a skull boss bar,
and later a different interior encounter; Goah appears in the final image.
There were eleven recorded retry attempts in the segment. These sparse samples
are not proof of boss defeat, continuous identity/control, or an ending. Its
full input/state SHA-256 values are
`a65669d8adc4b432cfbb17ef9b3229ba216264e421d37d374b082ae403f2ad8d` /
`5a919d269945e34e1466ca511539b0f5febfc4b04eab8b77803ed7fa26e75ba4`.
Full segment evidence is under `route-trials-dec/postboss-544000`; this endpoint
is not boot-audited and two continuations are running.

Goah's 544,000→562,000 `aim` segment shows another boss bar, followed in later
samples by Goah in a barrel-filled room. Twelve retries were recorded. The
rightward comparison remained in the boss encounter at 550,000 and recorded
seven retries. Full segment evidence is under `route-trials-dec/later-*`. The
selected 562,000 input/state hashes are
`789de626380efb9cdcccd5a2a7bc01049dc9f20bb852a850c8037629c4bb5b06` /
`6c604ed55688c927c175f7f381316e1b2993eabade3efbc549b49ed35b8accfa`.
The selected endpoint is not boot-audited; the sampled sequence does not prove
boss defeat, continuous identity/control, survival or an ending.

The independent full-boot replay of Goah's gap-jump branch to 496,000 matched
its saved checkpoint with zero health-lock and magic-lock frames. The audit is
`playtest-reports/solo-unlocked-goah-gap-branch-496000-audit.json`. This is
endpoint reproducibility, not evidence of uninterrupted identity, survival or
control. Endpoints after 496,000 have not been boot-audited.

Goah 562,000→574,000 `aim` shows another boss health bar in the barrel room;
the last image has Goah visible and a partly depleted bar. The segment records
six retry attempts. Comparison right/down-right segments and their captures
are under `route-trials-dec/barrels-*`. Full input/state hashes are
`29d2fd941795134b296afd06db221f31ac0708b8cec38ce1f7eb585ca5c78b2b` /
`3e11b52bbd07557c77af19df05a45fb83baeaeabcb722f5ad9c913f03963dfae`.
The endpoint is exploratory and no ending, boss defeat, identity continuity or
control is established. A continuation is running.

Goah 574,000→592,000 `aim` samples show a later dark-room boss, with a near
empty boss bar and a tombstone at the endpoint. Nineteen retries were recorded.
Full inputs/state SHA-256:
`0a667b9d3c14f3e3a2a55aa3427e921e56af84bc91aff501af71e35ed1748a4a` /
`79d3599ca06a1af880f38ac2bf460b5b5baa882cf3835dad9747bcc85f902c4c`.
Full sampled evidence is under `route-trials-dec/barrelboss-592000`. This
checkpoint is not yet boot-audited and does not show a boss defeat, ending,
continuous identity or control. The 592,000 full-boot audit and a continuation
were started; outcomes must be checked before use.

Goah 592,000→610,000 `aim` samples show a later boss encounter followed by a
group cutscene at 610,000. Twelve retries were recorded. The endpoint is not
yet boot-audited; the sampled cutscene is not itself an ending, nor proof of
continuous identity/control or survival. Segment samples and inputs are under
`route-trials-dec/laterboss-610000`. Full input/state hashes:
`e8eab1f68a2275ac588d12e8ccd89ab736b5a43554973c0c5e4f1296a2642c6b` /
`3602d79509ae21c769d4050a586e7b532655143df40c020ac5a7e48698da1623`.
A 12,000-frame continuation is running to inspect the subsequent sequence.

**Goah Fin candidate:** the 610,000 continuation shows `Fin` at frame
610,300. A separately rerun 300-frame checkpoint-loaded segment reproduced
the same 300 inputs and image; the exact Fin checkpoint, stream and image are
saved under `gap-jump-branch/` and `route-trials-dec/fin-610300`. Full
input/state/image SHA-256 values:
`07ef0baa605f57dc9d8fb8378a7d9a4ef6a329edbf841301a9e79aaad7f44402` /
`ff21d18b65c5de5470a279162aec24e499413f5a50da1331666892542283a2b6` /
`41a1aaa052ec2b53c6ed9d070123bcf2c24ebad888d4303b9bcd96962e3a3f41`.
A separate continuation through 622,000 shows attract sequences afterward; its
segment inputs, endpoint and selected images are stored under
`route-trials-dec/after-fin-622000`. A checkpoint-loaded replay of that segment
and independent full-boot audits to 592,000 and 610,300 were started; results
are not yet known. The 496,000 boot audit passed, not the Fin endpoint yet.

The path contains repeated continue attempts and tombstones, and the sampled
Goah HUD/avatar do **not** establish fixed identity, survival, or active control
across the run. Do not describe this as a verified fixed-character clear.

The checkpoint-loaded replay from 610,000 through 622,000 matched its saved
end state and reproduced the 610,300 Fin image and the 610,600, 611,500, and
613,000 images byte-for-byte. The full combined stream and final state SHA-256
are `7277fdceaa36ef7317adbf5d0367e82c522a591736d10e79ca135336ff1ead99` and
`17a8bf4743f0e911c2b3c052ec1f2863600c00f6a21ac0371e46bce3bae6e1de`;
reconstruct the stream from `inputs-to-610000.txt` and the saved
`after-fin-622000/inputs.txt`. This is not an independent boot replay.
The redundant 592,000 boot audit was stopped to prioritize the 610,300 Fin
audit; it has no result. The Fin boot audit is still running.

## Further Stern, Trix and Dora trials

Continuous `jump-up-right` forest trials were tested from Trix 186,000 and
204,000 and Dora 168,600 and 204,000. The Trix trials ended at the same gap
area with nine or ten retry attempts. Dora 204,000 ended near the original
forest gap after six retries. Dora 168,600→174,600 shows Dora in a later forest
area on the other side of the gap in the final sample, after eight recorded
retry attempts. This is not evidence of a clean crossing, uninterrupted
identity, active control or survival. Segment inputs, states, summaries and
representative screenshots for all four trials are in the heroes'
`route-trials-dec/continuous-jump-*` folders. The selected alternate Dora
full input/state hashes are
`391e099414c933c3bd218c3a6796d5b00e58701a8eba9bd20f1645d320df7589` /
`b48d06945c98b9fb4d6defa6b52e5699fde767d9f45fd0e7e47388d8496f7cc9`.
These 174,600 files are under `continuous-jump-branch/`, not older branches.

From Stern 398,848, `up` for 6,000 frames ended with Stern visible behind the
tentacles and no retry attempts recorded in that segment; `jump-up-right` and
`down-right` both repeatedly attempted retries and ended in candidate state 65.
None establishes a clear or validated state meaning. Evidence is under
`route-trials-dec/ship-*-from398848`. The retained `ship-upper-branch/` full
input/state hashes are
`2652f319d4ffd9c4ac9ca3ef848a9eb57f4ee78927db40464f9370bacadf7f94` /
`246ae6a40c218df2a0c22504ccb7aee8bcd3540ed1367b47630d6d8bf6d1256a`.
Both retained endpoints remain unaudited; follow-up route trials are running.

Dora's selected far-forest `aim` continuation reached 192,600, with Dora
visible fighting in a banner field after six retry attempts in the segment;
the down-right comparison ended prone near the forest gap after seven retries.
Full input/state hashes for the `continuous-jump-branch` 192,600 endpoint:
`e777711ca84ffc0977a3336739de44ababd823b0370b7fc136d6542d0412ceda` /
`241349d0143702d86e3e3e3865d3c10a87a6b5aa55f6f5be3623e1801ebc9487`.
The later branch has not been boot-audited and does not prove identity or
control continuity. Segment evidence is in `farforest-*` and two more field
trials are running.

Stern's 404,848→422,848 `aim` upper-branch continuation remains in the ship
and recorded fifteen retries; a sample shows Stern and a GO prompt. `right`
and `jump-up-right` comparisons both ended in sampled Continue screens with ten
retry attempts. Inputs/states/screenshots are in `upper-*`; the exploratory
422,848 full input/state hashes are
`9f8e37a0db05b7c8e8a38d7502b2376c3c440aa284e5933d23463793a97e6b0c` /
`ce61e34db5c10a64423d8d88eac1d8cf2e078667b87ac38a277c3ee114413e2b`.
The branch is not boot-audited and shows no clear or identity continuity.

Dora 192,600→210,600 `aim` samples show the banner field, then marketplace
and courtyard; Dora is visible at the final sample. The summary records nine
retry attempts. The alternate down-right comparison stayed in the field after
six retries. Exact segment evidence is saved under `field-*`; the full selected
input/state hashes are
`f7460026bea1bbc1fbf244838a0e934daf9fa4a94f59f4a9da7e64cd28d111b8` /
`4522a8a4bbcb13f6231bcd8a2de0c2d0e12a8bae00de0994e3086976824dfb19`.
The route has not been independently boot-audited past its branch point;
identity, active control and survival continuity remain unproven.

Stern's 406,048 checkpoint was separately reconstructed from 404,848; its
1,200 inputs and image matched the corresponding prefix of the longer aim
trial. Full input/state hashes:
`7fc26bb39af8325a3069a823317ad38fb0b80e0baec2db744c395e3bf0769db8` /
`61ed263710f3951086cfe0d29d266c0ba2ac14e5948f31825f830636aebaa7f8`.
From this GO-prompt sample, `right`, `down-right` and `jump-up-right` each
ended on a Continue screen with ten retries; see `prompt-412048-*`. None
established escape or proves continuous identity/control. Three Dora courtyard
trials are running.

Dora's 210,600 courtyard trials show `aim` (18,000 frames) and `down-right`
(6,000 frames) remaining at the same wall with no retries recorded in those
segments. The 6,000-frame `courtyard-boss` trial entered a later outdoor scene
and recorded five retry attempts; the 216,600 endpoint has a Dora HUD but no
clearly visible Dora. These observations do not establish fixed identity,
active control, survival or a clear. Evidence is saved under `courtyard-*`.
The selected 216,600 full input/state hashes are
`32c7e9b4b7accc94bf2d499e89c2234c88eb1789f4620d6409f70f52d55041f8` /
`31a0dc2774d946525484302e8298a2b032c12fd497157d938e1f86dad1c4d5c5`.
It is not boot-audited and a further `aim` continuation is running.

Dora's 216,600→234,600 `aim` continuation recorded seven retry attempts;
samples include Dora in later combat, the `SCENE 4` title at 232,200, and Dora
visible at a dock at 234,600. Segment inputs, end state, and all samples are
under `outdoor-234600`. The full input/state hashes are
`b1082e1d1534b5c3fd4f88efd3d5dc2027c0bbe9d70fc86438094c6db0bdd139` /
`437a7ff29939b90f32712d3eba74a2d170492b81b967da86f082fbfcb9ae55bc`.
This branch has not been boot-audited and the samples do not establish fixed
identity/control, survival, a scene clear or an ending. Follow-ups are running.

**Independent Goah Fin audit passed:** boot replay of the exact 610,300-frame
stream matched the Fin checkpoint with zero health-lock and magic-lock frames.
The saved result is
`playtest-reports/solo-unlocked-goah-gap-branch-610300-fin-audit.json`.
The Fin image was separately reproduced in the checkpoint-loaded segment
replay; the full-boot auditor checks state equality and inputs, not video or
identity. Repeated retries and tombstones mean this is **not** evidence of
continuous fixed-character survival or active control.

Dora 234,600→240,600 `down-right` recorded six retries and ended with Dora in
ship combat; the 18,000-frame `aim` comparison ended prone at 252,600 after
nine retries. Evidence is in `scene4-*`. The selected 240,600 branch's full
input/state hashes are
`480cc8b4bd614ba213f9033d4782ca3ec9e3a8289a1a6646d038afd3a003b67f` /
`19ceca0b3a63dfef94d7bbb154e8a3c95b36eb815239f0b168ee76ca2caefc22`.
It has not been independently boot-audited and does not prove continuous
identity/control. Three ship-ramp trials are running.

Dora 240,600→246,600 ship-ramp trials: `aim` ended with Dora visible and a GO
prompt after four retries; `down-right` and `jump-up-right` ended at tombstone
samples after eight and four retries, respectively. All three segments and
representative images are in `ramp-246600-*`. The selected `aim` branch's full
input/state hashes are
`03a4079db16a1432a9a78d77b61d32d97d611402692f92b266ceda6af28f88d5` /
`cefb817b55c3ec0493003b6c705098ee675dfa855387e278893ce511801d2806`.
An independent boot audit to 246,600 and three prompt-point trials are running;
no identity/control or clean-crossing claim is established.

From Dora 246,600, the down-right 6,000-frame trial ended with Dora visible at
the right edge of the ship ramp, after five recorded retries. Right and
jump-up-right comparisons remained at the ramp with six and five retries.
Inputs, states and selected captures are under `ship-prompt-252600-*`. The
selected full input/state hashes are
`7a753502198e022779f69dc707abc3d8495e48d562849281344dfbb235afb67e` /
`97b147c3c9da4e99d47aff61a1db377728593127fd4db36e1f7d35908b1e0778`.
It is not boot-audited and does not prove a clean ramp crossing, fixed identity,
continuous control, survival or an ending. An aim continuation is running.

The Dora 252,600→270,600 `aim` trial recorded six retries and ended back at
the ramp with Dora visible; it did not establish entry to the interior.
Segment inputs, state and representative images are under
`ship-interior-270600-aim`. The 252,600 image showed Dora near the right edge
of the ramp, not a proven crossing. Further route trials from 252,600 are running.

Dora's independent full-boot audit to the alternate 246,600 checkpoint
matched, with zero health and magic lock frames. JSON:
`playtest-reports/solo-unlocked-dora-jump-branch-246600-audit.json`.
This verifies checkpoint reproduction, not identity, survival, active control or
an ending. The 252,600→258,600 `right` and `down-right` trials both show a ship
interior; the selected down-right endpoint shows Dora and records four retries.
The jump comparison stayed on the ramp with six retries. Segment evidence is in
`elevated-258600-*`. The selected full input/state hashes are
`3fa8d52e6071da6e3aee237a5329776d78bac3addd282b079b981002e4d96e5e` /
`80a9d5c6a034962a4aec77393de3c2baf37bcec92e117e8831f9b08a784c7d5b`.
The later endpoint is not boot-audited; an interior continuation is running.

Dora 258,600→276,600 `aim` samples show ship combat followed by the tentacle
encounter, with fourteen retry attempts. The final image has no clearly visible
Dora; the preceding samples show a Dora HUD and avatar after earlier retries.
Full segment evidence is under `interior-276600`. Full input/state hashes:
`e0b5e9251ea8a8feced9b6a3ff0b8d24f586ce037a6433413cc9261a98034bbf` /
`ac8654b7b266870668894722dfbaf6294f8743bb21e929301433187472cae235`.
This later endpoint has not been boot-audited and does not establish identity,
control, survival or an ending. Two tentacle trials are running.

Dora tentacle trials from 276,600: `aim` remained in the encounter at 294,600
with twenty retry attempts; `up` ended at 282,600 with Dora visible above the
tentacles and two retries. The latter is retained as an alternate branch for
further trials. Inputs, states, and representative screenshots are under
`tentacle-294600-aim` and `tentacle-282600-up`. The selected full input/state
hashes are `f0291e0da3f1e624ed28b0ba51f44e89738b1efa7798f45b88e8afd9803968c3`
and `c81a6e13e3046dcbe0b3f0e08bbe887f78fc52e68b7a7412810d42e616d5a07c`.
This checkpoint is not boot-audited, and neither trial establishes encounter
completion, identity, active control, survival or an ending. Four follow-ups
are running.

From Dora 282,600, `jump-up-right` reached a later position in the ship by
288,600 with Dora visible in combat after seven retries. The right, down-right
and aim comparisons remained by the tentacles, with ten retries each.
Full trial evidence is under `tentacle-288600-*`. The selected full input/state
hashes are `fb59f03fa6ef0a1ff76125c5b80299a3495cac14f5d7d9b222d726df25494ec6`
and `76c0e861c679107f2a48d5a7119a5c084ef134e95df11e7194974e8030b7eb9e`.
This branch is unaudited and does not establish fixed identity, continuous
control, survival or an ending. An aim continuation is running.

Dora 288,600→306,600 `aim` remains inside the ship, with seven segment retries
and Dora visible in the final sample. Full segment inputs, state and sampled
images are under `latership-306600`. The full input/state hashes are
`75df790d9274384b7b86e1df30f90cf3bb5787205fa99686b93cdcf64a507211` /
`fba8c415dbcbffda4f2c7c84f35f26b2b5f34c47b0449791299851b1f865b7f1`.
It is exploratory, not boot-audited and does not establish a clear, identity
or control continuity. Next investigate routing forward from this checkpoint.

## Further route and candidate-field investigations

Dora 306,600→312,600 ship trials compared `right`, `down-right`,
`jump-up-right`, and `aim`. The `aim` endpoint shows Dora and a GO prompt,
with one recorded retry; right and down-right each ended on a tombstone sample
after five retries, while jump showed Dora after four retries. Full segment
inputs/states and representative images are in `latership-312600-*`. The
selected `aim` input/state hashes are
`910576a5436dda07f1e2be989987cdf963408c1ac7df719c1a2dd16a2419b9a5` /
`9f905b713286cad57296fec2d7813c5219f14d8e15305b175c167b0244e26923`.
It is not boot-audited; prompt-point follow-ups are running.

Trix's four 6,000-frame trials from the saved running-lead20 frame-186,600
checkpoint remained at the forest gap. The retained `aim` endpoint shows Trix
near the ledge, with one recorded retry; the trial's full stream comprises the
boot prefix to 186,000, `running-lead20/inputs.txt`, then
`retry-192600-aim/inputs.txt`. Its full input/state hashes are
`86f20896a2ed71ac5d1efa0afc022238e4d82f708ce221a03e7a0e3eaae9057a` /
`f8f0c81afd1939f885896cec0ef6e8cc941bb56edf9f7720d0ef78f0055c130e`, saved
in `lead20-retry-branch/`. All four comparison segments are saved under
`retry-192600-*`; this branch is not boot-audited or a proven crossing.
Repositioned jump follow-ups are running.

Four checkpoint-loaded Goah Fin-route RAM traces were started for intervals
178,000–298,000, 298,000–418,000, 418,000–478,000, and 496,000–610,300.
Each compares its end checkpoint and records the two experimental fields;
results are pending. They are not independent boot replays and the fields are
not validated identity, survival or active-control oracles. The 478,000–496,000
interval was traced previously. Do not assume `build/` outputs or running
processes survive an interruption; preserve successful results under evidence.

Goah's checkpoint-loaded 418,000→478,000 candidate-field trace completed and
matched the endpoint. Both candidate bytes `0x20b412` and `0x2049fd` remained
2 for all 60,000 post-frames. Raw trace and transitions are saved under
`fields-418000-478000`. This trace is not an independent boot replay; these
bytes are not validated identity, liveness or control oracles and their
stability cannot establish fixed-character control. The other three requested
long traces remain pending.

Trix repositioned jump tests from the alternate 192,600 checkpoint: the
continuous jump reached scroll 455 and a GO-prompt ledge at 198,600 with Trix
visible, after nine recorded retries. Running-jump and ledge-jump comparisons
remained near the gap; none establishes a far-side landing or fixed identity.
The selected `lead20-retry-branch/` full input/state hashes are
`b5e459ccbcfe0d2eef30b6f558d11f762cef84e1d4390f22a386c77675412a2f` /
`06c3e130c9f22e16cc9a11f16ca4a7eac867726d1779e6fb939f76a3bf431f23`.
Segment evidence is under `reposition-198600-*`; it is unaudited.

Dora 312,600→318,600 GO-prompt trials: `down-right` reached the far right side
of the ship room after five retries but Dora is partly obscured in the final
sample; `jump-up-right` and `courtyard-boss` remain in the room after four and
three retries. Segment evidence is under `prompt-318600-*`. The selected
`continuous-jump-branch/` full input/state hashes are
`365288567baa777436e29a16b0b1ff563b4cb7c951692dab8ae743a7abdfa534` /
`27be44f8bf406a59e9393e14f3ad96d8c7a4eed5a5e91ef4a49049147fcd47a7`.
Neither endpoint proves survival, identity, active control or an ending; both
are unaudited and further continuations are running.

All four newly requested Goah candidate-field segment replays completed and
matched their end states: 178,000→298,000, 298,000→418,000,
418,000→478,000, and 496,000→610,300. The previously saved 478,000→496,000
trace fills the interval, so checkpoint-loaded traces now cover every frame
from 178,001 through 610,300. Candidate `0x20b412` was 2 throughout those
432,300 post-frames. Candidate `0x2049fd` was 255 on 17 isolated frames and 2
on the remaining 432,283. Raw streams, transition summaries, input/checkpoint
hashes, and qualifications are under the Goah `fields-START-END/` evidence
folders. The earlier boot prefix before 178,001 is not fully covered by these
new traces. Neither field is a validated identity, life, rejoin or control
oracle; no continuity conclusion follows from these values. These are
checkpoint-loaded replays, not an independent full-boot field trace.

Trix's follow-up 198,600→204,600 jump and →216,600 aim trials remained at the
forest gap with nine and seven retry attempts, respectively; the latter ended
on a Continue sample. Dora's 318,600→324,600 down and jump trials stayed at the
ship's right side, with seven and six retries. Segment evidence is saved under
Trix `upper-*` and Dora `exit-*`; neither set establishes a clean passage,
identity continuity or control. Further upper-ledge and ship-exit trials are
running.

Four Trix upper-ledge running-jump lead variants (40/55/70/85) launched a
script at 198,602 but each had two retry attempts and the final sample did not
show Trix across the gap. Their input and end-state hashes differ; the same
sampled positions do not imply identical trajectories. Inputs, states and
representative images are under `upper-lead*-199800`.

Dora's 318,600→324,600 specialized courtyard-boss policy reached a later green
ship deck with Dora visible, after six recorded retries; the `right` comparison
remained in the previous room after seven. Evidence is under
`exit-324600-special` and `exit-324600-right`. The selected full input/state
hashes are `f2520b9f5b0f5b91cfba6addd5779c3f32db31b38edbf56aa7e80385cd486d66`
and `5dbf7325fbececc7c05520bf3088f606a49603469c2c1931294498e98d4b9e86`.
This later checkpoint has not been boot-audited and does not establish a clean
exit, identity continuity, survival or active control. Two continuations run.

Dora 324,600→342,600 `aim` samples show a ship boss bar and then a stone
walkway with Dora visible; thirteen retry attempts were recorded in the
segment. The `right` comparison ended with a tombstone after seven retries.
Evidence is under `deck-342600-aim` and `deck-330600-right`. Selected full
input/state hashes:
`bdfe96112aef5d2f7fb8cf3d2699f2ee1ef4dbb0fc07817bdad305073571401a` /
`6d381aa1a1fefdb48834057270f5aaece6645f2b3687c18dbb01b66cc3cf0a27`.
The endpoint remains unaudited; samples do not prove boss defeat, fixed
identity, survival, active control, or an ending. A continuation is running.

Dora 342,600→360,600 `aim` stayed in a stone combat area, with Dora visible
and a boss bar in the last sample; ten retry attempts were recorded. The full
input/state hashes are `debd816ee0e5084442e18cad1f3785202e709e6ff97e72ac4cd3bb9c3b7deeae` /
`cdeeffd7c54527a2f3e19a08aa8bb8683d21274e884a0f33587db6e3bf4fd233`.
A full-boot audit of this checkpoint was started. Segment evidence is under
`stone-360600-aim`.

The 360,600→378,600 `aim` continuation recorded ten retry attempts; samples
show a different combat room followed by a barrel-filled room and GO prompt.
The full input/state hashes are `8cbb76e955d20944feed6fb2afc1df50cc05e1f1729d5cd805f0068de3069ed2` /
`675629af4dd2149198f29e9f1643a0bdcf6da56d84de91cabdbd81adde617b00`;
evidence is under `stone-378600-aim`. Neither later-room sample demonstrates
continuous identity, active control or a clear.

From 378,600, `jump-up-right` reached a further view of the barrel room with
enemies by 384,600, with six recorded retry attempts; `up` and `down` remained
near the left side, with zero and three attempts respectively. These comparison
segments are saved under `barrels-384600-*`. The retained jump branch has full
input/state hashes `db1eb04d5b68c77899332a572bdcb0026ce1a5d2adf2d3a7372ef9dcec1880e3` /
`794a007287d92f61901bba6fe4975908d64198d58ef088559fd737e3be42d20f`.
It is not boot-audited; a further aim continuation was started. None of these
observations establishes survival, fixed character identity, control, or an
ending.

Dora 384,600→402,600 `aim` recorded fifteen retry attempts. Samples show the
barrel area, another room with a boss bar, and then a different outdoor boss
encounter; the final image does not clearly show Dora. Evidence is under
`barrels-402600-aim`. The full input/state hashes are
`e75ca0d3a43f894fffd6fd7be4a81776496db4a21b4e095b2147dde3981b1daa` /
`825084f4672835fdfc4c3de1185bad37327fdb779ceba1650784374d0a4637ee`.
The branch is not boot-audited and these samples do not prove any boss defeat,
identity continuity, survival, active control or an ending. An aim
continuation was started.

The independent full-boot audit of Dora frame 360,600 matched the recorded
checkpoint with zero health and magic lock frames. Results and hashes are in
`solo-unlocked-dora-jump-branch-360600-audit.json`; equality does not prove
identity, survival, active control, or an ending.

The 402,600→420,600 `aim` segment records eleven retry attempts. It samples a
boss fight, then a group scene with Dora visible and the text “See you next
game” at 419,400, followed by a fire image. Its full input/state SHA-256 is
`cc23274e07615d4b0871e2d53af664067988e87c614c51db35f77b13afbd5fa7` /
`27761022b4f4f2bf1efbd6709aed8c2223fef525ac85c0751bb7661560189b85`.
A checkpoint-loaded replay from 402,600 reproduced the final state and all
seven selected PNGs, including 419,400; hashes and comparisons are in
`boss-420600-aim/checkpoint-replay.json`. These are sampled ending-sequence
images, not evidence that Dora was continuously alive, selected, or actively
controlled. A full-boot audit of the 420,600 endpoint was started; it does not
itself validate the intermediate images or identity continuity.

Stern 422,848→440,848 `aim` remained in the ship room, with Stern visible and
eight retry attempts; `courtyard-boss` ended on a Continue sample after ten
attempts. Evidence is under `upper-440848-aim` and `upper-428848-special`.
The retained aim full input/state hashes are
`d92d419df1eeb2ac9ff8085464c27ac2eaf8ab76f84fafd677b49a71f4ba68b7` /
`f821a0f0a935d1ad3e4545ec2cd415ea3c1802e2a52388f086c6699fcc845db0`.

From 440,848, jump and down-right ended on Continue samples after ten retries
each; `up` produced a Stern sample higher in the same ship room and a GO
prompt after one retry. Evidence is under `upper-446848-*`; retained `up` full
input/state hashes are `1f94196da6119bab8bca05feb86a34f321becd8a98d520545aaf1501cfd54f9f` /
`59523e49c3377f65b951b12ad14be72a9c9617bbe6001e21c387006eb5692bee`.
These checkpoints are not boot-audited and neither proves an exit, fixed
identity or active control. Three upper-lane follow-ups were started.

The independent full-boot audit of Dora 420,600 now matches the saved endpoint
with zero health/magic lock frames. See
`solo-unlocked-dora-jump-branch-420600-audit.json`. The boot audit establishes
endpoint reproducibility; the separately matched intermediate ending-sequence
PNGs were captured in the checkpoint-loaded replay, not directly in that audit.
Neither proves continuous fixed-character play, survival or active control.

Stern 446,848→452,848 `jump-up-right` sampled Stern beyond the crate at scroll
352 after four retry attempts. The right comparison ended on Continue after ten;
the 18,000-frame aim comparison remained in the earlier ship room after
fourteen. Evidence is in `upper-452848-*` and `upper-464848-aim`. Retained
jump full input/state hashes are
`eb1497de10b40179df8f120204725fff895fc55ff7d5ad323a28fa6c2de9c7c4` /
`a650b2c05eb50e509055728b1d69cf6ceaed708adeea76f0a5568016d60b202a`.

Stern 452,848→470,848 `aim` reached the ship stairway after two retries;
`jump-up-right` 458,848 showed Stern at a GO prompt after two. The retained
`aim` full input/state hashes are
`cb5aacf5095cac5e333c853d6803301d172f21476e2eb8eb85043d07264abebf` /
`447134a4a0b8c253ef82959995e6357c465a418f802485bfbe62ece99fe785f2`.
A further 18,000-frame aim segment remained at the stairway after one retry;
frame-488,848 full input/state hashes are
`f547f17936985589870732734e14f11f4d9d6e0707731984a1e52b5d61f1b921` /
`626e6c9accf98090a983e84db6485fe49c3be9ef75d510fc40f91378c9e11bfe`.
Evidence is in `later-*` and `stairs-488848-aim`.

Stern 488,848→494,848 `down-right` sampled Stern on a green deck after two
retries; jump and up stayed by the stairway after two and zero, respectively.
The selected down-right full input/state hashes are
`1c4622bf6ced0e6351fcf061f03b57035f4a0e05509fbbfd2274838b55e86fa4` /
`04cdd08510d3b7b37ad7a874b870b6048f795f3e8f7850372b304e387d4a7945`.
An 18,000-frame aim continuation recorded five retries and sampled a later
stone combat area with Stern and a boss bar at 512,848. Full input/state
hashes are `33119730027cef80d5cb6476447dd0eda4fd0ca4db91fa4d4fe65582d8e19d95` /
`9b796ea81c684d866ae6ea4f4587c1a225a4b744d45d31bc946b21b75a481859`.
Evidence is under `stairs-494848-*` and `deck-512848-aim`. A full-boot audit
and continuation were started. These observations do not prove a boss defeat,
uninterrupted identity, survival, or active control.

Stern 512,848→530,848 `aim` sampled a new combat room and then Stern at a
barrel obstacle after three retry attempts. Full input/state hashes are
`4274e4e2a832433ac2387d3e7214d2b29c3c59936d35dba8d13499cdfe67f4b9` /
`caf7d8dd40752bb5283ee9e7b45ef05af547504d17d9b44651b27035c33de698`.
Segment evidence is in `stone-530848-aim`. It is not boot-audited and does not
establish fixed-character survival or active control; the 512,848 boot audit
was still running when last checked.

A paired Trix ledge sweep loaded the 198,600 alternate checkpoint and ran 120
320-frame scripts (60 jump and 60 matched no-jump controls), all without coin,
Start or practice locks and without native stops. Results, per-case four-pad
inputs and endpoint images are under `paired-ledge-198920`; the matrix stores
all sampled positions and end-state hashes, but only the selected pair's end
states are retained. To rerun, use `tools/quartet_ledge_sweep.py` with the
198,600 checkpoint, `--frame-start 198600 --pad 1 --approaches 0,10,20,30,40`.

The selected `up16-run20-dir64-jump1` sample shows Trix across the gap at
198,720 and standing beyond it at 198,920; its paired `jump0` control fell and
was back on the near side at the endpoint. The jump sample's native scroll
wrapped from 455 to 40 and its recorded state at 198,920 was 0; control stayed
at scroll 455. A separate checkpoint-loaded replay from 198,600 matched the
198,920 state and endpoint image, and captured frames 198,660, 198,700 and
198,720. Comparisons and hashes are in `checkpoint-replay.json`. This supports
the observed crossing for that segment, not continuity of identity, survival,
or control before it. The matrix input is four-pad CSV; the selected P1 column
is saved as `p1-inputs.txt` and appended to the full solo prefix. The resulting
full input/state hashes are
`94f2b6e4b39d0d0e901434a45a202d49fd3cac76b43cd00dd6ead5faa1688135` /
`81b1f4e5340b5329d442e9de751a1ddbfe02203383890ff4b38addbfad796352`.
A full-boot 198,920 audit was started.

Trix 198,920→216,920 `aim` sampled a later forest combat room after fifteen
retry attempts; the last image does not clearly show Trix. Input/state hashes
are `77febb014576bf2893831c8879ab2d3d2f5fd36159c0db0b91d5d4709a07d31d` /
`af8349f14bc91ed62a72ed802bb34f80cac8224ab3420e0e7fcba46f37911d15`.
Evidence is in `farside-216920-aim`. This endpoint has not been boot-audited
and neither segment establishes fixed identity or active control throughout;
a continuation was started.

Stern 530,848→536,848 `jump-up-right` sampled Stern on the barrel area after
two retry attempts; down-right stayed near the left after one, and a longer aim
comparison remained at the obstacle after two. Evidence is under
`barrels-536848-*` and `barrels-548848-aim`. The selected jump's full
input/state hashes are `2b61acd76b451c35a9dfbf9aa95925ab66d58c849e0dc2a7bb226c79801f9564` /
`c108e3a75a9d1d78cb6751c5897c549fcaddb9373f07129c3ed3d0ebfce75f62`.
From there, aim reached a later outdoor boss scene by 554,848 after six retries;
the last sample shows a tombstone and boss. Full input/state hashes are
`f475a9d6c5802577d161ee747f9baa05a1a79f959d235e786333811c3170d264` /
`8f36eceb92eb3a5044ca818c52643aa5e892e4ffd00a8220dbd4487990c07f62`;
evidence is `barrels-554848-aim`. It is unaudited and proves neither boss
defeat nor continuous identity or control. A continuation was started.

Trix's independent full-boot audit to the far-side frame 198,920 matched its
checkpoint, with zero health/magic lock frames; results are saved in
`solo-unlocked-trix-ledge-198920-audit.json`. The crossing screenshots were
independently reproduced in the checkpoint-loaded replay, not the full-boot
audit. Earlier retries still preclude a fixed-identity or uninterrupted-play
claim.

Trix 216,920→234,920 `aim` sampled a castle-wall approach after eleven retry
attempts. The 234,920→252,920 aim follow-up sampled Trix at a courtyard after
three retries; the shorter specialized comparison remained at the wall after
seven. Evidence is `forest-234920-aim` and `castle-252920-aim` /
`castle-240920-special`. Full input/state hashes at 234,920 are
`53759494e0dbbd21061cb70dd3840a5828ef19fe75f01b8c7c7ed77f6b78b6ab` /
`61434f064c626f80917ea8432d62db7dbfc78635ce0b199aee1dabd7c1135ccf`, and at
252,920 `f024f74e5395c6f3f722f2f814ec219b52fd3fce922f4ff17d996c133394c9bc` /
`8d2759b8aeb7e5bd773fd5738e65da86b957f4109942f30dd9dbcc8910c1b405`.
A further 18,000 aim frames recorded no retries but stayed by the right wall;
270,920 input/state hashes are
`34abea85710143f8ff91c5c249a5c053d396b8cf1d73817766ed3c28065ff17d` /
`fccfd85d61acb77c7189155f9a05bbbc25b58cd655b1f9dfd6eba01a5ad94af3`.
These later endpoints are not boot-audited and samples do not prove continuous
identity/control. Repositioning trials were started.

Stern 554,848→572,848 `aim` recorded one retry attempt, sampled Stern in a
later boss scene at 557,848 and a `Fin` image at 560,848, then title/attract
images. Full 572,848 input/state hashes are
`17a61fb0dfa7902cf365be73210721997a3b44b93f2199f0ee4b6351c4f84470` /
`c5ef473bf12881343628b334442f3b1788400da72c9922ef84968778671b68e1`.
A checkpoint at exactly 560,848 was reconstructed by replaying the first
6,000 segment inputs from frame 554,848 with rendering suppressed; its full
input/state hashes are `79e09722869faaf355173b3009219fba881b7d59f1fb15d6ff23a7a4ebf75c5d` /
`99c7fb87e112ebc822174b5f86a13b585a7609e578cb0cd858b410608d7dba8e`.
A separate checkpoint-loaded replay reproduced that state and both original
557,848/560,848 PNGs; comparisons are in `boss-572848-aim/fin-checkpoint-replay.json`.
A full-boot 560,848 audit was started. These observations do not prove
uninterrupted identity, survival, or active control, and the Fin image itself
was reproduced from the loaded checkpoint rather than from boot.

Stern's independent full-boot 512,848 audit matched, with zero health and magic
lock frames; see `solo-unlocked-stern-upper-512848-audit.json`. The Fin endpoint
560,848 audit was still running when last checked. Neither result establishes
uninterrupted identity or active control.

Trix 270,920→276,920 repositioning: `courtyard-boss` sampled a later exterior
path with Trix at the right edge after four retry attempts; `jump-up-right`
also sampled this exterior after four. `up` ended on a prone sample after three,
while down-right stayed at the courtyard wall with no retries. Evidence is in
`courtyard-276920-*`. The selected specialized full input/state hashes are
`50ea914a872f150fb133e251176e39086718ef56c8183274f5e5d502b34bf2c7` /
`e501003ad21f4f8708207404cf71f72c542503e021b01d1dd8ca74f39a78a86a`.
This later checkpoint is unaudited, does not establish identity/control, and
an aim continuation was started.

Trix 276,920→294,920 `aim` sampled exterior combat followed by an interior
wall after twelve retry attempts. Full input/state hashes are
`43699569dcd8d6b85b0632c6fe3c8e8a89b309dfb19ca21ab83a1ee36e55366d` /
`addb5ab4b4a9d8e126d5769b05ae835b757a8bb8a5354208f174898056126233`;
evidence is `exterior-294920-aim`. From that checkpoint, `aim` through
312,920 and `up` through 300,920 remained at the wall without recorded retries;
`courtyard-boss` instead sampled a dark boss room at 300,920 after six. Its
full input/state hashes are `a1718ff146822dbdb22dae5c7519ab2f48dc9855377997985a21c5447e03d7a0` /
`0132e6fc5a8a71843bb173fc0762eed2f746467d52fbd9e3532b9111de6525e8`;
comparisons are under `interior-*`. These checkpoints are unaudited and do not
prove a boss defeat or uninterrupted identity/control. A continuation started.

Stern's independent full-boot 560,848 audit matched the reconstructed Fin
checkpoint with zero health and magic lock frames; see
`solo-unlocked-stern-upper-560848-fin-audit.json`. The Fin PNG was separately
reproduced from the 554,848 checkpoint. Equality and the sampled Fin image do
not prove continuous Stern identity, survival, or active control.

Trix 300,920→318,920 `aim` sampled a Scene 4 title and a ship ramp with Trix
after eight retry attempts. Its full input/state hashes are
`49547f2238f0187ee9a2d28c61c7117ec1b5d93b7f4cc8ae9ebee007e163333f` /
`4ab3ba8ed2b10a2008b534c911edaa6c36c6b490e1cfd907c9b0b09b28f56ccb`.
From there 324,920 `down-right` showed Trix near the ramp's right side after
seven retries, while `jump-up-right` ended on a tombstone after five and the
specialized policy stayed at the ramp after six. Down-right full input/state
hashes are `d8e7d5f34f8280259f3337511962d73913d7e1203e47fe751e749fcec5550ce2` /
`2556987524681190cf92201d12eba9d5b2d0228a3ed2f98828ac58586badc7b1`.
Another down-right 6,000-frame segment ended on a tombstone after seven retries;
18,000 frames of aim remained at the ramp after three. Retained aim 342,920
full input/state hashes are
`6de07a3a491cf30e1cc5ecb33904d03901102d92f73c3697deadeaea547588c5` /
`a057b0752b2fc11f2f94eaa48ebe229195a261c2883b73a7272925da4c38d7b7`.
Evidence is under `boss-318920-aim` and `ship-324920-*`, `ship-330920-down`,
`ship-342920-aim`. These checkpoints remain unaudited; ship passage,
continuous identity and active control are unestablished. Alternate trials
were started from 324,920.

Trix's alternate 324,920→330,920 ship trials: `up` sampled the ramp after three
retry attempts, `right` sampled Trix standing on the ramp after six, and the
specialized policy remained there after five. Evidence is in
`ship-alt-330920-*`. The right variant is an alternate to the previously
retained 342,920 aim route; its full input/state hashes are
`cf64d9e94d60f7c6050bcc8df569cdaac95adf73b46ad96f4042215348fedfc5` /
`365f32bc2327401fd204c89d10e4dd999370211260696c33d2dbbd6d68b5c386`.
From this alternate 330,920, down-right ended on a tombstone after six retries;
jump sampled combat near the ramp after six; aim reached scroll 383 at 348,920
with the interior visible at the right after five retries, but the last sample
still shows combat on the ramp. Evidence is in `ship-reposition-*`; retained
aim full input/state hashes are
`ee68e01a913c900b3064b6dc645f7fd5d617f1e0482f758d43173e369cfcb8f2` /
`13d273123ec0f49f68d4a997a9f444886c642317829135485ef4fd7f7f688e46`.
None establishes passage, fixed identity, survival, or active control; these
branches are unaudited. A full-boot audit of the earlier 318,920 ship sample
was started separately.

Trix 318,920 now independently full-boot replays to the exact checkpoint with
zero health/magic lock frames; see
`solo-unlocked-trix-ledge-318920-audit.json`. Endpoint equality does not prove
uninterrupted identity, survival or control.

Trix 348,920→354,920 `up` remained on the ship ramp with no retry attempts;
`jump-up-right` and `courtyard-boss` remained near it with five and four
attempts, and an 18,000-frame aim comparison ended on a tombstone after five.
Evidence is `deck-354920-*` and `deck-366920-aim`. The `up` checkpoint's full
input/state hashes are `d6991a74172b192c0433aee78c93d1cc46fb2aea3c9f6f4f9f65a7920b1c7b57` /
`bd469114dff3e4fe2bf47b99e4b2d9f031703c6d6b864531da41fe24d332b716`.
Three further trials from there (`right`, `jump-up-right`, and 18,000-frame
`aim`) also remained on the ramp. Their evidence is `upper-360920-*` and
`upper-372920-aim`.

From 354,920, 18,000-frame aggressive `mash-right`, combined attack/jump aim,
and aim with 48-pixel reach all remained on the ramp, recording one, seven,
and nine retry attempts; evidence is `combat-372920-*`. The selected combined
aim full input/state hashes are
`d053b33ccf3f74a3bb46804aca1b2cf31c45fb9420f433062f981dfae80ae6a2` /
`4923f31192a2d3e440a5e6a108b65e3231f1d1eca34eadfabf64e64543f8f6f2`.

From that 372,920 state, 6,000-frame jump and right variants stayed at the
ramp; 18,000-frame combined aim sampled a farther view of the ship and doorway
at 390,920 after six retries, but Trix remained to the left of the doorway.
Evidence is `ship-edge-378920-*` and `ship-edge-390920-aim3`. The retained
390,920 full input/state hashes are
`dc79c0b64c3cba4c5969885c0a92b41cf74528aa0b8b09c4b3c5fae18b372b37` /
`8ebe481e9d1735bbf1ba75fd214446908ab501115628689a0a6a4136fde1ecdf`.
Later states are unaudited; none shows passage into the doorway or establishes
uninterrupted identity/control. Follow-ups were started.

Trix 390,920 follow-ups: 6,000-frame jump and down-right and 18,000-frame
combined aim all remained left of the ship doorway; each recorded six retry
attempts. The jump endpoint was a tombstone. Evidence is `door-396920-*` and
`door-408920-aim3`. A paired short-jump matrix from 390,920 was started to
compare directional approaches without retry inputs. These are exploratory,
unaudited trials, not identity, survival, control, or passage evidence.

A paired 192-case ship-lip sweep from 390,920 (96 jump and 96 matched no-jump
controls) finished with no native stops, coin, Start or practice-lock inputs.
The selected `up00-run30-dir80-jump1` sampled Trix on the lower deck beyond the
lip at 391,240; its paired no-jump control remained on the near side. This is a
local observation, not proof of doorway passage or earlier uninterrupted play.
`ship-paired-391240` retains every input, endpoint PNG and trace summary, plus
end states for the selected pair. A separate checkpoint-loaded replay matched
its endpoint state and image, with intermediate captures and hashes in
`checkpoint-replay.json`. Full solo input/state hashes at 391,240 are
`6a69cb556e470d7b2a28125c445d71b2506e3d3801d92dde4dd3ed00c73b7c4e` /
`d36991214c89b241f7aa7b36e806fd141b4b7a77fd070dae1a63774ed79abfe2`.
To rerun the sweep, use `tools/quartet_ledge_sweep.py` with frame-390920.state,
`--frame-start 390920 --pad 1 --approaches 0,10,20,30,40,50,60,70`.

From 391,240, `right` ended on Continue after seven retries, `up` sampled Trix
near the lip at 397,240 after two, and 18,000-frame combined aim remained by
the lip after six. Evidence is `lip-397240-*` and `lip-409240-aim3`. The
retained up variant's full input/state hashes are
`8e6ddad78e98d11e413cd1d799f05cf0328a9acd5b5ad1bc984db13c1bc41d59` /
`a9bc5311f99e2924de4e37c56a1a7e00ff7992616c4ec2ef6057178d238e1293`.
These endpoints are not boot-audited and do not prove a doorway passage or
identity/control continuity; additional trials were started.

A second 192-case paired 320-frame sweep from 391,240 finished without native
stops, coin, Start, or practice-lock inputs. The selected
`up00-run10-dir96-jump1` sampled Trix on the raised deck in front of the ship
door at 391,560; its no-jump control remained lower and left. Full per-case
input, screenshot and trace summary, plus selected-pair end states, are under
`ship-upper-paired-391560`. A separate checkpoint-loaded replay matched the
endpoint and image and captured intermediate frames; see its
`checkpoint-replay.json`. Full solo input/state hashes are
`23d6aa68d71a1f2cc4b0c72f530c38004ffdbc4cd8948df18be1865680d397c2` /
`cd01c0b4e21cbd182e5493551a52e5ec53fa5cb656db1ecb57f9562a3607883d`.
The samples support only a local raised-deck crossing, not continuous character
control or passage through the door. A full-boot audit of 391,560 was started.

The alternate specialized route from 397,240 to 415,240 remained around the
door with 27 retry attempts; see `upper-door-415240-special`. From 391,560,
up/down-right/right 6,000-frame trials and 18,000-frame combined aim did not
show passage, with eight, seven, eight, and five retries respectively.
Evidence is under `entry-397560-*` and `entry-409560-aim3`. A `mash-right`
18,000-frame comparison sampled Trix at the right edge with no recorded retries;
full input/state hashes are `de8303875b08dc3fef1d11da42a2ee728d075a62daf774dceb73561d31030f71` /
`a4cb2b79b8465448e991f8dca6d874ebfcf69c62dcaec98104a842c11b733869`.
No retry signal is not a life or identity oracle.

From that 409,560 state, `down-right` sampled Trix in a ship interior with
large tentacles at 415,560 after six retry attempts; `up` showed a different
interior position after five, and the specialized trial ended on a tombstone
after eight. Evidence is under `doorway-415560-*`; selected full input/state
hashes are `d0d84e9e2eee1d4714c5b8ad5745dbccfe68fba968bd3bd05332948647238813` /
`c1fce0f59274c6a17e95e91730ec2d5011db0c7e74247fa44320c7557c21d1c2`.
This is an unaudited exploratory branch with retries; samples do not establish
uninterrupted identity, survival, active control or an ending. A continuation
was started.

Trix 415,560→433,560 `aim` remained in the ship interior near tentacles after
six retry attempts, with Trix visible at the right edge in the last sample.
Full input/state hashes are
`45e40a7d24ba54fe1c040add4208886c6b01133fd60a60dcb23559bddae142fc` /
`2bed7c10a3b66c637713b04aa27136d3532d4013ba747063f2f508f8ed9cb1cf`;
evidence is `interior-433560-aim`. Up, jump and specialized 6,000-frame
comparisons from 433,560 remained at the right edge with zero recorded retries;
evidence is `tentacles-439560-*`. Zero retries does not prove liveness or
control. The object stream at 433,561 included visible target `0x7ee5d` at x177
and additional `0x7ee5d` actors at x311 and x324; the normal aim policy can
choose the nearer offscreen actors. Added an optional `--aim-max-x` target
bound, defaulting to no bound, with a unit test verifying the leftward choice
and unchanged input lock bits. Comparisons using this experimental bound were
started; no change to default steering or identity guarantees is implied.

The Trix 391,560 raised-deck checkpoint now matches an independent full-boot
replay with zero health/magic lock frames; see
`solo-unlocked-trix-ship-391560-audit.json`. The raised-deck screenshots were
reproduced separately from frame 391,240. Neither result establishes continuity.

At 433,560, two 18,000-frame aim-attack1 trials with maximum target x 280
(default targets versus only `0x7ee5d`) remained near the right side with zero
recorded retries. The maximum-x-280 combined attack/jump variant instead sampled
a later green ship deck at 451,560 after three retries. Both the x bound and the
attack mode differ from the original continuation, so the cause of progression
is not isolated. Evidence is `tentacles-451560-*`. The selected full
input/state hashes are `309cf1bc5d46372a8bb17c8633a54389d4117e47fae705f0d396654504c51c31` /
`8a57fdd1adeec08450173844cb62ea59e29fbd19a29e3299c2ed971fb65b7e35`.
This endpoint has not been boot-audited and does not prove identity, survival,
active control, or a clear.

Trix 451,560→469,560 default `aim` remained beside a mast and two enemies on
the green ship deck with zero recorded retries. The 18,000-frame combined aim
and 6,000-frame up/specialized comparisons from there also stayed near the mast
with zero retries; see `lateship-469560-aim` and `mast-*`. The saved 469,560
full input/state hashes are
`a8d104338a502aba0a5a4a654c9270ad6e6ba9c524e203c98e75e8dd83c5a1a2` /
`3816b9c1117d5dcefbb31d6d476154ea4beaa8f748999e73e20cfca6c594e7dc`.
Zero recorded retries and samples alone do not establish life/control or a
clear. Leftward-jump experiments were added with unit coverage and started to
reposition past the apparent mast obstacle.

At 469,560, upper-left and straight-left jump experiments remained by the mast
without retry attempts; down-left jumped to a lower view with Trix and enemies
after five. Evidence is `mast-475560-{upleft,left,downleft}`. The retained
experimental down-left full input/state hashes are
`580a4a3ffe01707d789e9f6c66f6b8ec40a6255eeed22412673fc4c280d8c984` /
`8477f7f55ee44127911d6514fb52eb8c0f7459df23c25c243d8a7eaa19ed8b53`.
The 18,000-frame aim-attack3 continuation had nineteen retry attempts and
ended at an earlier-looking ship room; evidence is `mast-lower-493560-aim3`.
This does not demonstrate a cleared encounter, continuity or progression;
the selected earlier 469,560 and 475,560 checkpoints remain available.

`make -j4 test` passed after adding the experimental bound and leftward jump
modes: 177 Python tests, native/web-runtime checks, and the three recorded
combat regressions. Defaults for existing aim behavior and rightward jumps are
unchanged. These tests do not turn heuristic candidate states or screenshots
into identity, survival, or control oracles.

After the workspace reopened at the earlier base with recovered files
untracked, the files were archived and stashed before fast-forwarding the
current branch to `7aaf2ce`. All 1,694 archived files had paths in the restored
branch; 1,673 were byte-identical, and the changed prior versions were already
present as Git objects. The archive is disposable under `build/`; the stash
also records the pre-resync files. The rebuilt baseline passed `make -j4 test`
(177 Python tests, native/web-runtime checks, and combat regressions).

A 144-case, 320-frame paired mast sweep from 469,560 explored down-first,
leftward approaches and jump/no-jump controls. No native stops were recorded;
the scripts contained no coin, Start or practice-lock inputs. The selected
`down16-run00-dir128-jump0` sample showed Trix on the left of the mast at
469,880; its jump pair ended on the right. This establishes a local sampled
repositioning only, not prior identity, liveness, control, or a cleared
encounter. All per-case input streams, endpoint PNGs, and sampled trajectories
are under `mast-paired-469880`; selected-pair states are retained. A separate
checkpoint-loaded replay matched its state and endpoint PNG, with captures and
hashes in `checkpoint-replay.json`. Full input/state hashes are
`45778c996ee409018675347dcbadebbb58ef784d4756e761a52ba894d3f622f2` /
`7c326d70589486d34223c03e31185c26dd0d35989b434a066d3146c8719e1f85`.
`quartet_ledge_sweep.py` now accepts vertical direction/durations, face
direction, and leftward travel masks; its default script remains unchanged and
unit tests cover default equivalence, paired inputs, and invalid configurations.

From 469,880, 18,000-frame aim and combined-attack aim continuations recorded
14 and 21 retries and ended in earlier-looking ship rooms. Evidence is under
`mast-left-487880-*`; neither establishes forward progress or continuity.
Four 6,000-frame experiments (reach 60, reach 0, focused `0x7660e`, stationary
mash) recorded five, five, five, and two retry attempts respectively. The reach
60 endpoint samples Trix beside an enemy and boss bar near the ship doorway;
evidence is `mast-combat-475880-*`. The retained reach-60 full input/state
hashes are `49d9fac5381d808dd3ce889b4239deaca6b778b91fead23b690e661c96063be4` /
`4c500eeb46d0b079a0ebfc1ac2848f2107f88d145cead57dc655681854ebad22`.
This endpoint is unaudited and shows neither boss defeat nor fixed control;
follow-ups were started. An independent boot audit of the earlier 469,560
checkpoint was also started.

The 469,560 Trix mast checkpoint independently boot-replayed to the exact state
with zero health/magic lock frames; see
`solo-unlocked-trix-mast-469560-audit.json`. Equality does not establish
continuous identity, liveness or control. The expanded matrix options passed
`make -j4 test` (180 Python tests, native/web runtime, and combat regressions).

Trix 475,880→493,880 reach-60 and combined-attack aim continuations recorded 20
and 23 retry attempts and ended in earlier-looking ship rooms; evidence is
`deckboss-493880-*`. At 477,680, the combined-attack stream had sampled Trix
near a ship transition and GO prompt; a checkpoint was reconstructed there by
replaying the first 1,800 inputs from 475,880 with rendering suppressed. Its
full input/state hashes are
`21356b7f2f40adb37fce5bbc894a5027e73dbc18da1dbc0a5fa9cd56cac9c360` /
`43c88608d6966347d5ab9ae4063222d6eb89463918a457bbf30671d099a27b00`.
The later 493,880 samples and retry counts do not establish passage, identity
or control continuity. A segment replay and alternate transition trials were
started from the reconstructed state.

A checkpoint-loaded replay from 475,880 reproduced the reconstructed 477,680
state and both original sampled PNGs (477,080 and 477,680); hashes and
comparisons are in `deckboss-493880-aim3/transition-checkpoint-replay.json`.
From 477,680, jump/right/down-right each returned to an earlier-looking room
with ten recorded retry attempts; `up` stayed near the transition after six
attempts. Evidence is under `transition-483680-*`. The retained `up` full
input/state hashes are `92b7d76c5d0bc92b6cdceabe3488ff86c234b15b2598ef1be8e8db973cb57c4e` /
`e054f92c5e19a643c0a420fbd459fbc4b8c716253990ca67deb06ba8e28dbc90`.

From 483,680, 18,000-frame aim returned to an earlier-looking room after 19
retries; jump and the specialized policy remained near the transition after
eight and five. Evidence is `transition-501680-aim3` and `transition-489680-*`.
The retained specialized 489,680 full input/state hashes are
`332d84cd0778d3c97d41b22cc72491a47bf835c4cddc951a11a8115a9328479c` /
`ec507fdee099e6e94582d47427727b7d175a0ae841badffbe41c15083f67602a`.
A paired directional matrix was started from 489,680. All later branches are
unaudited and do not establish a clear, fixed identity, survival, or control.

A 120-case paired transition sweep from 489,680 sampled Trix in the adjacent
wooden ship room at 490,000, without coin, Start or practice-lock inputs and
with no native stops. Both the selected `down48-run20-dir64-jump1` and its
no-jump control sampled the room, with the jump ending farther right; this is
not evidence that jumping was necessary. The matrix, input streams, endpoint
PNGs, selected-pair states and replay hashes are under
`transition-paired-490000`. A checkpoint-loaded replay reproduced the selected
state and endpoint PNG; full input/state hashes are
`d406876602c13ecefeec441dc48bd611e4d5357547531f77bdb0b8b48b468ef5` /
`b542a42340c71d5684ebc86879c579bfdbc9e4febb57ebbd287ecffa48e96b8c`.
A full-boot audit matched this state with zero health/magic lock frames; see
`solo-unlocked-trix-transition-490000-audit.json`. Neither sampled passage nor equality proves
uninterrupted identity, survival, or control.

From 490,000, right and specialized six-thousand-frame trials recorded seven
retries apiece; right stayed in the room and specialized returned to an
earlier-looking room. The 18,000-frame `mash-right` trial remained at the
right edge with no recorded retry attempts. Evidence is `transition-room-*`;
the selected 508,000 input/state hashes are
`5cdd2810f9f81f96027e4d492dd264179ef131fd2e0fb62c80b35ddd35928451` /
`2cb1116c5adfed9c7de2cf5c9d21b978fda6736fe57f70349d19610720d520a3`.
From 508,000, up, down-right and specialized 6,000-frame trials recorded four,
seven and seven retry attempts. Up sampled Trix in a further wooden-room view
at 514,000; its input/state hashes are
`e06071039034b11715e16a1b95980fa9a2aa7487514bfd8afb673cfef53e3c48` /
`8b4e3d7b990a5aaea314a89de285a37b6464f7f9fb63509228d2c81a7f6451b9`.
Evidence is `seam-514000-*`; the later branches are unaudited and no identity,
life, control or clear claim follows. Two continuations were started.

From 514,000, the 18,000-frame x-bounded combined-attack aim trial and the
6,000-frame jump-up-right trial ended in a tentacle room after 21 and eight
retry attempts; evidence is `shiproom-532000-aim3` and
`shiproom-520000-jump`. Alternative 6,000-frame right and specialized trials
ended on tombstone samples after seven attempts each; 18,000-frame `mash-right`
remained in the wooden room with no recorded retries. Evidence is
`room-alt-*`. The retained mash full input/state hashes are
`a67d5bcaf906166bbc43ddd99f7f7051fd2041e02261058302ccab8eb9cf04c7` /
`8acab46df59251bdd9191416c859c282907fb6e9bf16ae2695d4f8e371e0b8ec`.
This endpoint remains unaudited; zero retries does not establish survival or
active control. Follow-up directions were started from 532,000.

From 532,000, up reached a further wooden-room view at 538,000 with no
recorded retry attempts, whereas down-right and jump-up-right each recorded
six. Evidence is `wood-538000-*`; the up full input/state hashes are
`bf152a9877ab43df0d979f2b8fcb480edd2e779a130b2a6eaaa3c131af094164` /
`667a8545dc0b4bad856fb133f7961aedd434cdbc27dc21db6ca6ffc0aba2bd52`.
This endpoint is unaudited and sampled position and missing retry signals do
not demonstrate life, control, or continuous identity. More trials started.

From 538,000, up remained in the room with no retry attempts, jump-up-right
recorded ten attempts and returned to an earlier-looking area, and 18,000
frames of mash remained in the room with no recorded retries; evidence is
`wood-544000-*` and `wood-556000-mash`. The 556,000 mash input/state hashes
are `5ef5ba5a2921853376a298a5fe91959b99fa43e1c4300fffa2bcec7c0a72c98d` /
`507f4ba097ab061b1cceec9e5ef52017b1d6525c8fb110a3f1f6155217827d6a`.
Further 6,000-frame up/down-right/jump trials recorded zero/ten/seven retry
attempts. The jump endpoint sampled armored enemies in a different-looking
wooden area; it is retained at 562,000 with input/state hashes
`45c5e526c585d220000ecd4ff63ed7e81274b3fa7406b246abdffb635058bc8d` /
`0acaa962f311d2e5d42daf456bb146f00ed01aba91fe9dc2d4a3620c8ad30050`.
Evidence is `wood-562000-*`. Later states are unaudited; neither position nor
retry signals validate identity or active control. Further trials started.

From 562,000, 18,000-frame mash/aim and 6,000-frame up continuations recorded
one/sixteen/two retry attempts. The up endpoint sampled a GO prompt by a
wooden stairway; evidence is `shipboss-*`. Its 568,000 input/state hashes are
`81060c62a8fdcb21eb1dea2dc41a13c71d1c5676c31b58426437e16957c78fae` /
`a7072874995d317aa172eb3a75b8986273ffe203ddd1ef1e4fb046317b66ea72`.
From there up stayed near the stairs without retry attempts; jump-up-right and
right each sampled the stair lip after five/six attempts (`stairs-574000-*`).
The jump branch input/state hashes are
`44f609518ab53cb27ebe7c28c050ff6916cae3bb8156320581c54ddf55fe6d25` /
`d522c3f2e34f22eb4a30c5f6928d6804ef534d3d05b65cb33ba7104eead1faf0`.
These checkpoints are unaudited and retry attempts rule out an uninterrupted
claim. A paired stair sweep was started.

The 120-case stair matrix had no native stops. The selected
`down64-run60-dir64-jump1` sampled Trix farther right on the stairway at
574,320, while the paired no-jump sample stayed left/below. This local
comparison does not establish a necessary jump or continuous identity/control.
The matrix, streams, PNGs and pair states are `stairs-paired-574320`.
Checkpoint-loaded replay reproduced the selected state and PNG; full
input/state hashes are
`177bd96ead236507df611bf54ef479719ed2336b2a15e72c2c290318f2bdb16b` /
`0b86ef3c6f23df7496fe7016f8b088cc49a869579c78293818bf827c6dd3cff2`.
A full-boot audit matched the state with zero health/magic lock frames; see
`solo-unlocked-trix-stairs-574320-audit.json`.

From 574,320, six-thousand-frame right/jump/up trials recorded six/four/one
retry attempts. Up sampled Trix higher on the stairs with a GO prompt at
580,320 (`stairs-580320-*`); its input/state hashes are
`d01ae9ed30e51b8b80554621cbe2a575aff021f5cd27c033de2f38dcdbd68c85` /
`c090b6f6f6389274fe2bddee4de788ae75aeb417db91aea48ee180e31001f1af`.
Further trials started. Later states remain unaudited and do not establish an
uninterrupted clear, identity, survival, or active control.

From 580,320, 6,000-frame up/right/jump trials recorded two/five/five retry
attempts; the jump sampled a skeleton deck at 586,320. The 18,000-frame mash
remained on the stairs with two attempts. Evidence is `upperstairs-*`; the
jump input/state hashes are
`f8d1fa389606d7d67d3b421db781bf1a3789b4de264966842b12639b2a6d4336` /
`f5ca42e56b3268f4203849a918b98e1d4050c39f425721110aa89cf962366198`.
From there, 18,000-frame bounded aim and mash and 6,000-frame up recorded
sixteen/three/three attempts. Aim sampled a cannon area at 604,320 with a
Trix HUD and tombstone, not active control; evidence is `skeleton-*`. Its
input/state hashes are
`067db0e9aaf495530877d69514a37512fcb501f4641e3a45fb7f0639d3f73adf` /
`2b92ae30966caeb6d24a97affdad83bc0d06cdaff66b7670563618483f19f4c8`.
These checkpoints remain unaudited; follow-ups started.

From 604,320 the 18,000-frame aim/mash trials recorded three/two retry
attempts, and 6,000-frame up recorded four; each sampled the cannon area with
a Trix sprite (`cannon-622320-*`, `cannon-610320-up`). The retained aim
input/state hashes are
`9d1d9c9e6141dbddff50c5ce37c8d8c9e34b5e71ea13e51f0d98db27c57abefb` /
`da6c097bb91b9ae8b97a4d8fda89cb2ef2ea0179c530d79d877d49b4fcb979cc`.
From 622,320 up and jump trials recorded two and ten retries, ending on
Continue/tombstone samples; an 18,000-frame aim trial stayed in the area with
zero recorded retries (`cannon-628320-*`, `cannon-640320-aim`). Its retained
input/state hashes are
`92866209fc0fd81ead3a6f76716ead77af2f068f32956bb5be333f6d783062d5` /
`eb827fb28b14371cf4e4cf592437a924c7f2e73df96065895faa80713494473f`.
None is a full-boot-audited or uninterrupted identity/control claim; further
trials started.

From 640,320, 6,000-frame down-right/right and 18,000-frame specialized
trials recorded five/six/21 retries and sampled a cannon-area boss bar;
`cannon-646320-*`, `cannon-658320-special`. The latter input/state hashes are
`db73af0213ba16564f9dba79325dc6d39c041ef8960f536d5e5c1eee47247e43` /
`4c5ba0ba8067f0f1114fcc22310fd724be79e0a6b0996f31a71a93e51749520d`.
From 658,320, 18,000-frame aim/special/mash recorded 13/16/3 retries and
sampled different-looking halls (`cannonboss-676320-*`). The retained aim
input/state hashes are `061ec3226c57852f0664fa2b0ea3ae8aca9f8a5589861bc03004e391d505ada1` /
`1c278149d3779209e253fa56dac29f37b118d754acb0422f3ed2592cd54160ba`;
a full-boot audit was started.

From 676,320, 18,000-frame aim/mash and 6,000-frame jump recorded nine/two/five
retries; aim sampled a barred purple hall at 694,320 (`purple-*`). Its
input/state hashes are `f1020030ad88098465d3d1af32aca53b31a08750a07218ab30f08ad060d5804d` /
`195cf459ef607464a7d612b8c6974f81b0307a51456356f57499ca56ca11bf96`.
Further trials started. No later checkpoint establishes identity, liveness,
active control or an uninterrupted clear.

From 694,320, an 18,000-frame aim/attack-3 continuation recorded no retry
attempts, an 18,000-frame mash-right continuation recorded three, and a
6,000-frame up continuation recorded eight. The aim and mash endpoints show a
barred boss room and health bar; up sampled a skeleton-filled room. Evidence
with inputs, states and selected PNGs is under `bars-712320-aim`,
`bars-712320-mash`, and `bars-700320-up` in `route-trials-dec`. The retained
aim stream/state at 712,320 have SHA-256
`b0cd315a72495cf4a3ad1fda7dc80ffcd47040d8a03e959ca977f2c18802532a` /
`8cfa6ea7533c9833e8e496d8bb5578bbd8303ce638cd486415a50b55c71829c4`.
A checkpoint-loaded replay and further boss trials were started. Zero retry
attempts are not a validated life or control oracle, and this later checkpoint
has not been boot-audited; no boss defeat, ending or continuity is claimed.

The 694,320-to-712,320 checkpoint-loaded replay matched the endpoint and all
three selected PNGs at 700,320, 706,320 and 712,320; the independent captures
are `bars-712320-replay`. From 712,320, another 18,000-frame aim/attack-3
trial stayed in the barred room with no recorded retry attempts; mash-right
recorded two attempts and sampled Trix at the edge of a skeleton-room boss
view. Evidence is `boss-730320-aim` and `boss-730320-mash`. The retained mash
input/state SHA-256 are
`dcfd41a89e1d6c51b7849384dfa90c8442c02794716e6ff653265979e2fa67fd` /
`453f948e2186a94cb3d62fcfa5af38b5d687616b6606cb06712c1a4b2003e346`.
Further aim and leftward trials from that checkpoint were started. None of
these samples establishes a boss defeat, ending, uninterrupted survival,
identity or control, and 712,320 and 730,320 are not full-boot-audited.

After the latest sweep changes, `make -j4 test` again passed 180 Python tests,
native machine/web runtime checks, the boot reset check, and three 4,000-frame
combat regressions.

From the 730,320 mash branch, 6,000 frames of left recorded eight retry
attempts and ended in the skeleton-room boss view with Trix prone. An
18,000-frame aim/attack-3 trial recorded eighteen attempts and sampled a
later-looking outdoor arena with fire and another armored opponent; Trix is
prone in the 748,320 endpoint. Evidence is `boss-736320-left` and
`boss-748320-aim`. The retained 748,320 input/state SHA-256 are
`296ba818273cb3426b3ee6610f07208e74587950b88cfff3eddd246eb1c0e6bb` /
`72c5809a05f68dd72081b9d44adf8e900c5d2c67f35ef725d69958b2cc32757a`.
A checkpoint-loaded replay and further arena trials were started. Retry
attempts and sampled images do not establish continuous survival, identity,
control, a boss defeat or a clear; the checkpoint is not boot-audited.

The 730,320-to-748,320 checkpoint-loaded replay matched the end state and
all three selected PNGs, at 736,320, 742,320 and 748,320; captures are in
`boss-748320-replay`. From 748,320, an 18,000-frame aim continuation recorded
four retry attempts and by 766,320 sampled an apparent attract/demo scene
with no player HUD; it must not be treated as active Trix progression. An
18,000-frame mash-right trial recorded no retry attempts and still sampled
the outdoor boss fight. Evidence is `fire-766320-aim` and
`fire-766320-mash`. The retained mash segment input/state hashes are
`154b27dedfcf44cc8b9ba882631011fc1036d9217b855edb27a04444db6b0593` /
`e550feda8ad46335ee35bd2c0f6f72036bb8a1d781ca75523fcd03a1ac390d42`.
To reconstruct its full input, concatenate `inputs-to-748320.txt` with
`fire-766320-mash/inputs.txt` in that order. A loaded-state replay and further
trials started. No retries detected does not prove survival or control.

The 748,320-to-766,320 mash checkpoint-loaded replay matched the endpoint and
three selected images; see `fire-766320-replay`. From that state, 18,000-frame
aim and mash-right trials recorded three and zero retry attempts respectively.
Aim sampled a title/attract sequence; mash-right still sampled the outdoor
boss fight at 784,320. Evidence is `fire-784320-aim` and `fire-784320-mash`;
the latter segment/state hashes are
`154b27dedfcf44cc8b9ba882631011fc1036d9217b855edb27a04444db6b0593` /
`91270371e5aaba8fa6c13a92ad3360c8123924e354bd74f61a5c0e4003a330cf`.
Reconstruct the full input by appending both mash segments for 766,320 and
784,320 to `inputs-to-748320.txt` in order. Further left and alternate combat
trials started; this result does not establish continuous control or a clear.

The 676,320 full-boot audit passed, with zero health/magic lock frames and the
expected endpoint state; see `solo-unlocked-trix-hall-676320-audit.json`.
This reproduces the input stream, not continuous character control or survival.

From 784,320, 12,000-frame courtyard-boss and left trials recorded 15 and 17
retry attempts; courtyard-boss sampled the outdoor fight with a nearly empty
boss bar, while left sampled a Continue screen. Evidence is
`fire-796320-courtyard` and `fire-796320-left`. The retained courtyard
segment/state hashes are
`22e68dbf71bc7b483c388c93a582ad7edafe332456b2e3814dcc35073513f031` /
`eb4d2e1d27145dcf0b56d63088cc85dbf21b4965e4f2751fe5a8b672aea47c78`.
Append that segment after the two mash segments described above to reconstruct
the full input. Further boss trials started; the checkpoint is not boot-
audited and the samples do not establish a defeat, ending or continuity.

From 796,320, 12,000-frame courtyard-boss and mash trials recorded fifteen
and zero retry attempts; the former sampled a bridge scene with the armored
boss, while mash remained in the earlier arena. Evidence is
`fire-808320-courtyard` and `fire-808320-mash`. The retained courtyard
segment/state SHA-256 are
`b0655704f9b9c64acf0e2b917469cbecf76d57c3f3fb3ce2158eaf7c2ce510c0` /
`44b267ab5b0338594b992d9b1e748b2249d1cb12206c80c36667873a81431dae`.
Reconstruct full 808,320 input by appending, in order, the segment inputs in
`fire-766320-mash`, `fire-784320-mash`, `fire-796320-courtyard`, and
`fire-808320-courtyard` to `inputs-to-748320.txt`. The reconstructed input
SHA-256 is `c028f76792233a032b41b1de79a2ce0adf723c62723d5fa3c909d9df02b052a4`.
A checkpoint replay and bridge trials were started. Retry attempts preclude an
uninterrupted claim; no ending or boss defeat is established.

The 784,320-to-808,320 checkpoint-loaded replay matched its endpoint and
all three selected images, 796,320, 802,320 and 808,320; see
`fire-808320-replay`. A full-boot audit of the reconstructed stream was
started as `trix-bridge-full-boot-replay-e22d952f`, with disposable output
`build/audit-trix-bridge-808320.json`; its result is pending and `build/` may
need reconstruction after restoration.

From 808,320, 18,000-frame courtyard-boss and aim trials recorded 25 and one
retry attempts. Courtyard-boss remained in the bridge fight; aim sampled an
attract sequence, not active play. Evidence is `bridge-826320-courtyard` and
`bridge-826320-aim`. The courtyard segment/state hashes are
`49fac507114d1b228e95450ef36fcfd2d4ee320eebd6688ee7c60b977743fb55` /
`2090f54125206f84816a9f2b89e949b84559cb0b50f7853974c99e5159e2e9eb`.
Its full input can be reconstructed by appending this segment to the 808,320
stream described above. Neither trial establishes an ending or continuous
identity, survival or control; multiplayer coverage is still outstanding.

The 808,320-to-826,320 courtyard checkpoint-loaded replay matched its end
state and PNGs at 814,320, 820,320 and 826,320; see
`bridge-826320-replay`. A sampled actor paired with a shadow at the bridge
had handler `0x8de21` (an experimental candidate, not a validated boss
identity). Restricting aim to that handler from 808,320 with ground attack or
jump-attack recorded four or one retry attempts and ended in apparent attract
sequences. From 826,320, targeted ground attack recorded two attempts and
also sampled attract; courtyard-boss recorded 24 and stayed in the bridge
fight at 844,320. Evidence is `bridge-826320-target1`,
`bridge-826320-target3`, `bridge-844320-target1`, and
`bridge-844320-courtyard`. Its segment/state SHA-256 are
`69639e394df9c969fadc1439812a419d374033283b472e840ed3d7dcdf758845` /
`7df20ac2c84d22b071534ab675161b32e46082e804d34985ec044d1706a0c449`.
Append the 826,320 and 844,320 courtyard segments to the reconstructed 808,320
stream in that order. The 826,320-to-844,320 loaded replay matched the end
state and selected PNGs at 832,320, 838,320 and 844,320; see
`bridge-844320-replay`.

From 844,320, 24,000-frame courtyard-boss and 18,000-frame left trials
recorded 34 and 17 retry attempts respectively. The courtyard endpoint at
868,320 shows a tombstone in the bridge fight and a nearly depleted boss bar;
left sampled attract. Evidence is `bridge-868320-courtyard` and
`bridge-862320-left`. Appending the 868,320 segment to the reconstructed
844,320 stream yields full input SHA-256
`c6333f5c097bc29187ae819f6e05057d9228e5d64099c1e4f595e1d0b21be04b`;
segment/state SHA-256 are
`68bd23dfcff9a52da3fb1f4e373e2c6ffabea5f7403cfb5a27fce262bc6d3ba9` /
`b730574bfe437d4c67041360c22a77526291c398d13a2a58dd9cf2649ec47eb5`.
Further trials and loaded replay started. These observations do not establish
continuous identity, control, survival, boss defeat or an ending.

The 844,320-to-868,320 checkpoint-loaded replay matched the endpoint and
PNGs at 856,320, 862,320 and 868,320 (`bridge-868320-replay`). From 868,320,
18,000-frame courtyard-boss and right trials recorded five and seven retry
attempts and sampled attract sequences, not active Trix progression
(`bridge-886320-courtyard`, `bridge-886320-right`). Further alternatives from
808,320 with stationary mash and up recorded one and ten attempts and sampled
attract, while an 18,000-frame courtyard trial from 844,320 with only candidate
state 26 recorded 26 attempts and ended at the bridge tombstone. Evidence is
`bridge-826320-mash`, `bridge-826320-up`, `bridge-862320-retry26`. Omitting
candidate 65 can send input during selection and does not validate identity.
These are failed exploratory alternatives, not a boss defeat or ending.

### Trix bridge response and ending candidate

The independent full-boot replay to 808,320 passed with zero health/magic
lock frames and the expected checkpoint; see
`solo-unlocked-trix-bridge-808320-audit.json`. This confirms deterministic
replay of the prefix, not continuous survival or control.

From the 868,320 bridge checkpoint, `tools/check_coop_controls.py` compared
220 frames of neutral P1 with Left for 110 frames then Down for 110, adding an
Attack pulse for the first 6 frames of every 24. With practice locks off, the
player-associated slot position differed on 189/220 comparable frames. The
neutral endpoint screenshot shows a tombstone, whereas the driven endpoint
shows Trix. Exact four-pad inputs, checkpoints and screenshots are
`bridge-868540-control-neutral` and `bridge-868540-control-driven`; the latter
also includes a one-word-per-frame P1 version and comparison metadata. This is
a **local counterfactual response**, not proof of continuous identity or
control. Other spot checks at 808,320 and 844,320 produced 80/220 and 47/220
changed comparable frames respectively with the same probe. From 868,320 the
868,540 driven endpoint and three PNGs matched a checkpoint-loaded replay
(`bridge-868540-control-replay`).

From 868,540, a 12,000-frame targeted ground-attack trial sampled the bridge
boss, a transition and **Fin at 871,540**, then later entered an attract
sequence. The script recorded no retry attempts during this final segment,
but this does not prove survival or active control. The source route includes
many earlier retry attempts. The exact final 3,000-frame segment, a reconstructed
871,540 state and selected images are in `fin-871540`. Independently replaying
that segment from 868,540 matched the end state and all seven selected images,
including the Fin PNG. Full input/state/Fin PNG SHA-256:

- `1fd052c101b96f4bece5d864e0083b60ffeaf9d6a55e1107e283c57ca7460490`
- `27ef5d55cfb5c83288038c482cb3f383dde55e027fd1c211511a07b13b17f8b6`
- `f8215be130603059a1ecec754bb5a37713f455f4f47511ce03093dda59d308b0`

The full-boot audit of Fin was started as `trix-ending-full-boot-audit-4f755aab`
and writes disposable `build/audit-trix-fin-871540.json`; its result is
**pending**. To reconstruct the input and rerun it after `build/` is lost:

```sh
mkdir -p build
base=playtest-checkpoints/solo/trix/unlocked-opening/lead20-retry-branch
e=playtest-reports/evidence/solo-unlocked-trix/route-trials-dec
cat "$base/inputs-to-748320.txt" \
  "$e/fire-766320-mash/inputs.txt" "$e/fire-784320-mash/inputs.txt" \
  "$e/fire-796320-courtyard/inputs.txt" "$e/fire-808320-courtyard/inputs.txt" \
  "$e/bridge-826320-courtyard/inputs.txt" "$e/bridge-844320-courtyard/inputs.txt" \
  "$e/bridge-868320-courtyard/inputs.txt" "$e/bridge-868540-control-driven/inputs-p1.txt" \
  "$e/fin-871540/inputs.txt" > build/inputs-to-871540.txt
sha256sum build/inputs-to-871540.txt
python3 tools/audit_solo_unlocked.py --inputs build/inputs-to-871540.txt \
  --expected "$e/fin-871540/end.state" --timeout 4800
```

Four other 12,000-frame variations from 844,320 are preserved under
`bridge-856320-*`. Notably, the targeted jump variation recorded zero retry
attempts but its endpoint was an attract image: retry counts are not a
liveness oracle. Ending and checkpoint evidence alone do not establish an
uninterrupted fixed-character clear. Multiplayer work remains outstanding.
