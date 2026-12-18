# Exploratory MAME progression points

These are **not native states** and are not compatible with the unmodified or
video-only MAME core. Each state requires the separate experimental build with
both the System 32 video patch and GA2 sound-bank patch; see the
[waterfall investigation](../../../../playtest-reports/mame-waterfall-state-investigation.md).
The input contains repeated Coin and Start, an earlier restart, and character
changes. This is not a continuous Stern run or a Stage 4 clear.

| State | Reconstruct input from boot | State SHA-256 | Evidence |
| --- | --- | --- | --- |
| `video-and-sound-30000.state` | First 30000 lines of `inputs.txt` | `bf5c0a7850218280a9d970c568ef275d8bcdb6944f1ef7ddaf9d4fe3f3178b51` | Boot-generated state equals the frame-18000 resumed state; screenshot also matched clean-core boot. |
| `video-and-sound-38000.state` | All 38000 lines of `inputs.txt` | `ccdff1b66dab632f5966ce58a814e00f4dca7fc52d3b7a441754b5763a5998db` | Boot-generated state equals the frame-30000 resumed state; screenshot also matched clean-core boot. |
| `continuation-48000/video-and-sound-48000.state` | `inputs.txt` followed by `continuation-48000/inputs.txt` | `a33d82ec9f486bff81c4b8bf9a18ed163b0ec54499260aaf3e120b943db7bd83` | Boot-generated state equals the frame-38000 resumed state; clean boot matched four resumed RGB captures from 42000 through 48000. |
| `continuation-60000/video-and-sound-60000.state` | Previous two input segments followed by `continuation-60000/inputs.txt` | `3a3853b6a0bbf5dda29ef9cef9796c78a2d8aef14c1d27f1a9ffdd0f22d48141` | Boot-generated state equals the frame-48000 resumed state; clean boot matched three resumed RGB captures at 52000, 56000 and 60000. |

Each equality is only for the fields serialized by that build. Incomplete
state registration and later divergence remain possible. The local binary
hashes and clean-core capture settings are in `run.json` and
`continuation-48000/run.json` and `continuation-60000/run.json`. The later
run metadata hashes the **concatenated** full input, not the continuation
segments by themselves.
