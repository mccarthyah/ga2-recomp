# No-lock quartet: short-horizon prison-area search

Starting from the previously verified jump-only tent checkpoint at frame 21720, a series of short pulse searches reached the prison-area GO prompt at frame 26220. The native boot replay reproduced the exact endpoint. From frames 3201–26220 all four candidate damage bytes stayed nonzero and all four candidate counters remained 2; all player-associated slots were present, with no late Start or health/magic locks. **These are provisional signals, not proof of uninterrupted life, reference correctness, or a full-game clear.** The candidate damage bytes at 26220 were only `[2,4,2,2]`, so further movement is particularly risky.

| Frame | Selected observation | Candidate damage P1–P4 | Native state SHA-256 |
|---:|---|---|---|
| 23220 | regroup near tent | 2,6,2,10 | `953576a1332b0ec85906038c3699833d9ba4a4494a03c4bb93680c24899d87b3` |
| 24020 | tent exit, enemies present | 2,6,2,8 | `fb1c5c974953a2e931dbc73991784c84c7eda63f71a828e7515e0d539261b951` |
| 25020 | prison-area guards | 2,4,2,4 | `6c430a08bdbb95c2f7271b32de6b2aba9deb3b051f9e665fb5a57106a22a6831` |
| 25420 | guards still present | 2,4,2,4 | `f17083a75cad9f8b60d527d62d96e441cc84bd92ce5556fbb450dd4d8313fd81` |
| 25820 | prison area | 2,4,2,2 | `e8502e521ef17805f364e921c129da2bd39270996e07ac685f7d6b0230a74e55` |
| 26220 | GO visible, no enemy visible in sampled image | 2,4,2,2 | `5c9f27112bd796f821d747b824cc1a0837e4ca72319442b78b709b13faa1c913` |

All six points were individually audited from boot against their native endpoint states. The 26220 input SHA-256 is `4ade38e31ebecae5e19c6629632c29bff876259be66f6901147b26a32ae817b9`; the full frame-interleaved damage trace SHA-256 is `5b97818f66ecfb3e1d29b6cfce1bcf4b38b4b8ee16b4a77d9d9319243c17019d`. Candidate counters stayed `[2,2,2,2]` after frame 3200. Independent pad probes at frame 25020 changed 203/184/219/219 of 220 comparable frames; this tests local responsiveness only. [Audits](quartet-prison-26220-audit.json), [screenshots](evidence/quartet-prison-search/) and [inputs, states and traces](../playtest-checkpoints/quartet/prison-search/) are preserved.

## Search and limitations

Nine bounded pulse matrices comprise 600 independent trial inputs. Each used the recorded native checkpoint, locks 0, P1 render suppressed except at the last frame, action-3 pulses with periods 24/40/60, widths 4/8, and pad offsets 0/5. Magic-enabled trials temporarily override action with bit 4 according to the periodic rule in `quartet_pulse_sweep.py`. Input ZIP archives and summaries retain each trial's exact bytes and hashes; the selected route's inputs are also unpacked in `segments/`. Endpoint counters alone do not establish no temporary loss, progress, or life. The selected route was independently traced frame-by-frame from boot.

At 25020 no magic-enabled 1000-frame trial preserved all four positive candidate damage bytes and counters 2. Shortening to 400 frames allowed staged selection at 25420, 25820 and 26220. Of 72 600-frame no-magic alternatives at 26220, 36 had positive candidate damage and counters 2, but all were directions 16, 32 or 128, with scroll 46, consistent with remaining by the GO scene; no rightward direction preserved those endpoint signals. A 2000-frame rightward jump-attack follow-up produced counters `[1,1,1,1]`; a jump-only follow-up produced all zero counters, and a 1200-frame pickup follow-up lost counters. These are not no-loss continuations. Some screen images omit partially off-screen heroes, so HUDs and sampled pictures alone cannot establish that all four are active.

As a diagnostic contrast, an alternative 2500-frame rightward jump-attack continuation from 23220 reached a GO prompt at 25720, with HUDs visible and counters `[1,2,1,2]`. Independent tracing showed P1 and P3 candidate damage bytes each reached zero and their counters dropped 2→1 at frames 24020 and 24070. Their exact semantic meaning remains unverified, but this branch should not be confused with the nonzero-signal 26220 route.

## Reproduction

```sh
make -j4 prep
D=playtest-checkpoints/quartet/prison-search
cat playtest-checkpoints/quartet/tent-search/boot-to-21720-jump.txt "$D"/segments/1[1-6]-*.txt | cmp - "$D/boot-to-26220.txt"
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-26220.txt" --expected "$D/checkpoints/26220.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-26220.txt" --expected "$D/checkpoints/26220.state" --exe build/ga2_boot --counters --output build/replay-prison-trace
python3 tools/check_coop_controls.py ga2-settings.bin.txt "$D/checkpoints/25020.state" --exe build/ga2_boot --pads 1,2,3,4 --locks 0 --frames 220
python3 tools/quartet_pulse_sweep.py --checkpoint "$D/checkpoints/26220.state" --output build/replay-prison-go-sweep --exe build/ga2_boot --frames 600 --directions 16 32 64 80 96 128
```

The matched Stern Stage 4 MAME comparison remains outstanding; native state files cannot be loaded into MAME, and these experiments do not demonstrate a complete quartet run.

## Further 200-frame searches through the next wave

Six more matrices (396 inputs total) used 200-frame no-magic pulses starting at 26220, 26420, 26620, 26820, 27020 and 27220. A selected five-segment continuation reached **27220** in the following guard wave; the party is clustered and partly occluded in the screenshot, and this is not the end of the encounter. The complete boot replay matched native checkpoint SHA-256 `6a06085207c67a3f56013391455ad524575a0508a58dccba0d40181237d466cd`, input SHA-256 `a3968154ddf998bc5f321a873eeee38e190383ac649c0a589ad85e1744c6277d`. All four candidate damage bytes were `[2,2,2,2]`, with no zero from 3201 onward, and all candidate counters remained 2; full damage trace SHA-256 `be40345ae2b05caaf94dfce21ecc0442d5222657bf3c39a1883ee2a449a73e6a`. These provisional signals do not establish deathless play.

At 27220, six of the 72 next 200-frame trial endpoints retained positive candidate bytes and all counters 2, but all six used leftward direction 128; the next fight or area has not been cleared. These are endpoint observations only and the 27420 alternatives have not been independently boot-audited. All six additional matrices' exact inputs, summaries and selected checkpoint captures are preserved.

```sh
D=playtest-checkpoints/quartet/prison-search
cat playtest-checkpoints/quartet/tent-search/boot-to-21720-jump.txt "$D"/segments/*.txt | cmp - "$D/boot-to-27220.txt"
python3 tools/audit_quartet_replay.py --inputs "$D/boot-to-27220.txt" --expected "$D/checkpoints/27220.state" --exe build/ga2_boot
python3 tools/quartet_damage_trace.py --inputs "$D/boot-to-27220.txt" --expected "$D/checkpoints/27220.state" --exe build/ga2_boot --counters --output build/replay-prison-27220-trace
```
