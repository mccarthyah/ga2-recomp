# Browser play and replays

The experimental browser build runs the same generated V60 code as the native
player inside WebAssembly. It is a static site: it needs no game server and has
no network multiplayer. Upload the matching **World, Rev B `ga2.zip`** using the
file picker; all 19 chips are checked locally by size and SHA-1. Program, tiles,
and sprite regions are assembled in the browser. ROM data is never posted to a
server. The archive itself is not included in `build/site`.

**Distribution:** the WebAssembly binary contains code statically translated
from the game, and checkpoints contain captured guest RAM. Even though raw ROMs
are not included, those files may be copyright-derived. `ga2.zip` is already
tracked in this repository. Review the necessary rights for the source,
compiled artifact, checkpoints, and public hosting before publishing or sharing.
This prototype does not establish a distribution license.

## Build and run locally

Install Python 3, Node 22, and Emscripten 5.0.7 (`em++` on `PATH`), then:

```sh
python3 tools/prep_ga2.py ga2.zip --output build/roms
python3 tools/build_web.py
python3 -m http.server 4173 --directory build/site
```

Open `http://localhost:4173/`. A secure context (HTTPS or localhost) is needed
for Web Crypto; ZIP decompression requires a browser implementing
`DecompressionStream('deflate-raw')`. Pick a locally held, correctly matching
archive. Do not open the HTML as `file://`: worker scripts and replay assets
need HTTP. The build generates ROM-derived C++ and WebAssembly under ignored
`build/` and does not copy `ga2.zip` or assembled ROM regions into the site.

Use **Boot & play from start** to play from boot, or choose a recorded roster
and **Watch replay**. Arrow keys move, Z attacks, X jumps, C casts magic, Enter
is Start and 5 inserts a coin. Click the screen to focus. The keyboard player
can be set to P1–P4; up to four standard-mapped gamepads can also be used locally.
Connected gamepads keep their player slots when another disconnects; a new or
waiting controller takes the lowest vacant slot. To reassign them, disconnect
all gamepads, then reconnect them in the desired order. If the browser blocks gamepad
access (for example, due to an embedding policy),
keyboard and touch still work. Touch buttons control the selected keyboard
player. A keyboard or touch press released between rendered frames is delivered
for at least one live game step;
presses while paused or watching a replay are not queued. Pending taps are
discarded on pause or focus loss. Health/magic practice locks are off by default
for live play and may be enabled explicitly. Recorded replays
use the exact original per-frame masks, including any locks, regardless of the
live toggles. **Take control** branches into live play from the current frame.

The catalog includes all 15 roster finishing legs, plus longer preserved routes
for solo Goah, two trios, and the quartet. These are checkpoint-based replays,
not necessarily complete runs from boot. The solo Goah long replay begins with
a native Continue from Dora; health lock is off for Dora's intentional defeat
and on for Goah's subsequent gameplay. The Stern/Dora/Goah and quartet long
replays begin after native Stage 5 opening joins. The quartet route is not a
verified continuous four-player full-game run. Completion is marked verified
only when the browser's final native checkpoint has the expected SHA-256. Once a
replay completes, use **Take control** or load another session; it cannot be
resumed past its recorded inputs. If a session fails to load or execute, start
a new game or reload a replay rather than resuming the incomplete state.

For a browser/core regression test, build the native executable with the same
current `tools/recompile.py` output and prepare `build/program.bin` as usual,
then run `node tools/check_web.cjs` (or add `--all` for every catalog entry).
The test compares local ZIP assembly, native and WebAssembly boot state, a
native and WebAssembly RGB frame, and replay final checkpoint hashes. It also
checks WebAssembly frames for artificial display-blank and sprite-flip setups
against archived native output; those setups were compared separately to an
older MAME reference. `make test` and CTest additionally exercise the browser
adapter as native C++ at both screen widths. Run `node tools/test_web_controls.cjs`
for deterministic control and session-race tests (no ROM or WebAssembly
needed). Selecting a new archive cancels the previous session; a late result
from an older selection cannot replace the new one. Likewise, messages already
in transit from a replay or game cannot change the controls or display after a
new session is requested. If the browser worker fails unexpectedly, reload the
page to start a fresh worker. Set `GA2_NATIVE` to the native executable if it
is not `build/ga2_boot`.

## GitHub Pages

`.github/workflows/pages.yml` validates browser builds on branch pushes and
publishes `build/site` only after changes land on `main`. Configure the
repository's Pages source as **GitHub Actions**, confirm redistribution rights,
and merge the PR to trigger deployment. This branch alone does not deploy.
The upload excludes the source ZIP, prepared ROM images, and native executable.
The WebAssembly binary and test checkpoints still require the rights review
above. The workflow requires a matching archive present at `ga2.zip` during
build; this repository currently tracks it. If removed, supply it securely by a
separate, authorized build process rather than committing or uploading it.

## Known limitations

- Rendering is experimental; sound is not implemented.
- Real-time speed depends on the browser and device. Replay speed settings are
  targets, not guaranteed frame rates.
- Some game paths can stop at an untranslated instruction or callback. A native
  post-Fin replay now reaches title and attract after lifting the observed
  callback chain, but other paths may still stop. Stops are reported, not hidden.
- The checked native-to-WASM state format assumes the compatible v2 checkpoint
  serialization and the pinned World Rev B program. The automated replay hash
  comparison detects mismatches instead of silently claiming verification.
- A practice-locked quartet boot-to-Fin replay exists; no-lock and continuously
  deathless quartet clears remain unverified.

## Prototype validation

The local WebAssembly build was tested in Chromium with a locally selected
archive: the Dora/Goah/Trix finishing replay reached its expected final hash,
then the session accepted a live-control takeover and a fresh boot. A mobile
viewport was also checked for layout and boot, with only same-origin GET
requests observed. The browser ROM assembly matched the native prepared images
byte-for-byte. All 15 short finishing legs were checked against their native
final-state hashes in WebAssembly; the longer Dora/Goah/Trix storage-to-Fin
and quartet opening-to-Fin routes were also checked. The generated reference build matched native boot and
multi-pad state and an RGB frame. These tests do not imply all possible inputs,
browsers, devices, or the longer optional routes have been verified.
