# Experimental MAME audio-state points

These are historical MAME2003-Plus states, **not native states**. They require a separately built core with the exact System 32 video, GA2 sound-bank, and RF5C68 enable-key patches. They are incompatible with the unmodified, video-only, and video+sound-bank state formats; see the [investigation](../../../../playtest-reports/mame-audio-state-investigation.md). They do not establish a clear, continuous survival or hardware correctness.

| State | Input from boot | SHA-256 |
| --- | --- | --- |
| `video-sound-pcm-6000.state` | first 6000 frames of [waterfall inputs](../waterfall-attempt/inputs.txt) | `2fe1e270d02707913825160aeadc1950d6ad31c154746c8735d39a44a82b4ce8` |
| `video-sound-pcm-18000.state` | first 18000 frames of [waterfall inputs](../waterfall-attempt/inputs.txt) | `6ccbd387a6615f294b9186eeb5e0630bc79fe6f7050d101a60a421a05d86bd92` |
| `video-sound-pcm-48000.state` | [deeper inputs](../deeper-attempt/inputs.txt) followed by [continuation to 48000](../deeper-attempt/continuation-48000/inputs.txt) | `15d257d8450412b759f5950ab27dbc738c073e4d765a74c5348a2fff33d7c986` |

For each checkpoint, a fresh-process reload matched uninterrupted, no-save and clean boot audio for the next 500 frames in the finite experiment. The 48000 test used the additional [continuation to 60000](../deeper-attempt/continuation-60000/inputs.txt) as the final segment; it does not change the first 48000 frames. The three files above were produced in a separate local build; hashes and exact comparison parameters are in the linked report.
