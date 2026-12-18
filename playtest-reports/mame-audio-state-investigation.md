# MAME reference: RF5C68 audio save-state investigation

The earlier [waterfall state investigation](mame-waterfall-state-investigation.md) compared RGB and serialized bytes, **not audio**. Subsequent raw callback capture found a real defect in that two-patch experimental core: a frame-18000 reload differs from the uninterrupted run for every audio frame 18001–18065, then matches for 18066–18500. Saving versus not saving, and clean versus patched boot, matched all 500 frames. Each recording has 400,000 interleaved stereo samples; the clean/save hash is `c0d4c3848223e3d9e84dd598464c98d2436563af38ae2e2829f854ee602b0fb5`, the resumed hash is `6375fd147ebadddc307b564eea5869cabee212cacda4a20baaece80c65144aeb`. [Full before result](mame-waterfall-audio-before.json).

Diagnostic driver-gain ablation muted the RF5C68 PCM outputs: the two audio captures matched for all 500 frames (both `543318e5339edec0cc8989c1e79a7551a966244e030ea6a2e713ea6927c6c64c`). Muting the YM3438 FM outputs instead left the same 65 mismatched frames (boot `f58631b537227cc6e9fd63f43bf7ccf1bbe6346966b1042d2d6a5a349ee9a3e2`, reload `0481f1c0994ecb22b0d3d46ec1d97915fdd429a430188a3d133b6e56e131cc05`). The 100 corresponding work-RAM frames were identical; this does not imply other memory or device state was identical.

Inspection found the actual defect in the pinned core's state registry: `rf5c68`, instance zero, `enable` is registered first for channel 0 and then again for the global chip enable. The second registration is rejected as a duplicate. Diagnostic callbacks immediately before saving and after loading show the other displayed channel values, sample-RAM hash and stream positions equal, but global enable **1 on save and 0 on load**: [save trace](evidence/mame-audio-state-experiment/boot-state-trace.txt), [load trace](evidence/mame-audio-state-experiment/resume-state-trace.txt). The optional [diagnostic patch](../tools/reference-patches/mame2003-audio-state-telemetry-experiment.patch) generated these traces on top of the video and sound-bank patches; it is not the fix.

The separate [one-line PCM patch](../tools/reference-patches/mame2003-rf5c68-enable-state-experiment.patch) gives the global flag a unique `chip_enable` key. This changes the serialization schema; **all three patches are required for the new states, and the previous states are incompatible**. Do not treat it as a native-runtime or upstream fix.

## Measured results

| Save frame | First–last audio frames | Clean, save, no-save, resumed PCM SHA-256 | Result |
| --- | --- | --- | --- |
| 6000 | 6001–6500 | `dd3097af070ff204b50f989db647a0b8683aa3018b005e52f5d6df4f52163c1e` | 500/500 frame blocks identical |
| 18000 | 18001–18500 | `c0d4c3848223e3d9e84dd598464c98d2436563af38ae2e2829f854ee602b0fb5` | 500/500 frame blocks identical |
| 48000 | 48001–48500 | `13f3ae2262085c8cb3f39a96d5c81b4b1a7303d482511dcc2f146074df179fdb` | 500/500 frame blocks identical |

See the machine-readable [6000](mame-audio-6000-after.json), [18000](mame-waterfall-audio-after.json), and [48000](mame-audio-48000-after.json) results for core, host, ROM, EEPROM, input, state and patch hashes. At each endpoint, the four PPM captures also matched each other, but these are only three sampled images, not a frame-by-frame video comparison. The frame-48000 route includes repeated Coin/Start, restarts and character changes; it is not a clear. The older two-patch checkpoints have **not** been retroactively fixed. Captures are raw libretro callback samples, not independently verified hardware sound. Three finite tests do not establish complete save-state correctness or matched Stage 4 gameplay.

[Organized new checkpoints and their exact inputs](../playtest-checkpoints/reference/mame2003-plus/audio-state-experiment/README.md).

## Reproduce

Starting with the pinned clean build, prepared ROM, and the two-patch checkout from the [waterfall instructions](mame-waterfall-state-investigation.md#reproduce):

```sh
cp -a build/mame2003-video-sound-experiment build/mame2003-video-sound-pcm-experiment
git -C build/mame2003-video-sound-pcm-experiment apply --unidiff-zero "$PWD/tools/reference-patches/mame2003-rf5c68-enable-state-experiment.patch"
make -C build/mame2003-video-sound-pcm-experiment -j4
python3 tools/mame_audio_state_probe.py --source build/mame2003-plus \
  --experimental-source build/mame2003-video-sound-pcm-experiment --pcm-fix \
  --rom build/mame-rom/ga2j.zip --output build/audio-fix-18000
python3 tools/mame_audio_state_probe.py --source build/mame2003-plus \
  --experimental-source build/mame2003-video-sound-pcm-experiment --pcm-fix \
  --rom build/mame-rom/ga2j.zip --save-frame 6000 --output build/audio-fix-6000
cat playtest-checkpoints/reference/mame2003-plus/deeper-attempt/inputs.txt \
  playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-48000/inputs.txt \
  playtest-checkpoints/reference/mame2003-plus/deeper-attempt/continuation-60000/inputs.txt > build/deeper-full-inputs.txt
python3 tools/mame_audio_state_probe.py --source build/mame2003-plus \
  --experimental-source build/mame2003-video-sound-pcm-experiment --pcm-fix \
  --rom build/mame-rom/ga2j.zip --inputs build/deeper-full-inputs.txt \
  --save-frame 48000 --output build/audio-fix-48000
```

Omit `--pcm-fix` and use the two-patch checkout to reproduce the earlier mismatch at 18000. The tool verifies source revision, exact tracked patches, ROM chips, input length and EEPROM length, and records frame-indexed little-endian signed-16 stereo. Differences are reported as measurements, not treated as an execution failure. Binaries are independently built; the tool records their hashes but cannot prove a binary was built from its accompanying checkout.
