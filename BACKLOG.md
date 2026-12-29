# Backlog

Work that is finished in code but whose manual hardware tests were deferred by the maintainer. Each item is marked finished in [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md) and the docs deck. Its automated tests pass; only the hands-on check with real devices is outstanding. The test steps are in [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md).

**Found a bug in one of these?** Open a GitHub issue as usual: what you did, what you expected, what happened, your OS, audio devices and browser, and the runtime log if you ran with `--dev` (`debug_probes/logs/`). The maintainer then tags the matching item below as **Manual testing failed** and links the issue.

**Tags:** `Manual testing pending` (not tested by hand yet) · `Manual testing failed` (an issue was found, see link) · `Manual testing passed` (verified; the item can be removed)

---

## Hear and see the review fixes in the running app

- **Tag:** `Manual testing pending`
- **State:** implemented; automated tests pass, without a real microphone or speakers.
- **Covers:** the monitor on a chosen device, a take in Compare, the gate with a fan starting, Solo, unplugging the headset, a buffer size change, a preset change and the notice about a damaged settings file
- **Manual tests:** Test Case 34
- **Issues:** none

## Try the setup paths on real computers (M21 Task 21-006)

- **Tag:** `Manual testing pending`
- **State:** implemented; automated tests pass. Tried for real: setup, start and rebuild on Windows with Python and Node.js present, and the Docker guide in WSL against a sound server without real devices (both streams ran, but the audio thread was too slow there and the output had about ten gaps per second). Only with stand-ins: `winget` and every package manager.
- **Who can do this:** anyone with a fresh Windows, Linux or Mac, best a virtual machine
- **Covers:** the licence questions of winget and the new programs in the same window, `sudo ./setup.sh --install` on real distributions, Homebrew, a real microphone and virtual cable in Docker on a Linux desktop, and the deck build in the background while you speak
- **Manual tests:** Test Case 33
- **Issues:** none

## Try the new look by hand (M-GUI)

- **Tag:** `Manual testing pending`
- **State:** implemented, code reviewed and merged (PR #7); automated tests pass.
- **Covers:** the first start with your real settings (nothing lost in the move to the Simply Voice folder), every tab at the smallest, default and largest window, every node in Basic and Advanced with the right-click menu, and comparing a real recording on the **Compare** tab
- **Manual tests:** Test Case 32
- **Issues:** none

## Finish testing the visual equalizer (M14)

- **Tag:** `Manual testing pending`
- **State:** implemented, code reviewed; unit, API, integration and smoke tests pass (2026-12-24).
- **Manual tests:** Test Case 29
- **Issues:** none

## Listen to the equalizer voice presets (M14 Task 14-002)

- **Tag:** `Manual testing pending`
- **State:** implemented, code reviewed and automatically tested on 2026-12-24. The High curves were never heard on a real high voice.
- **Manual tests:** Test Case 31
- **Issues:** none

## Finish testing the live spectrum (M15)

- **Tag:** `Manual testing pending`
- **State:** implemented, code reviewed; unit, API, integration and smoke tests pass (2026-12-24).
- **Covers:** the live spectrum behind the equalizer curve, the **Spectrum** and **View A/B** buttons
- **Manual tests:** Test Case 30
- **Issues:** none

## Compare the load of the live spectrum on an idle computer (M15)

- **Tag:** `Manual testing pending`
- **State:** measured on 2026-12-24 with the real audio load and the spectrum viewer open, but not on an idle computer: median +0.2 ms per 10.7 ms block, deadline misses 45 against 29 in 16 runs of 9 s, no under- or overruns.
- **Covers:** the same comparison, with and without the viewer, while nothing else runs. If audio suffers, the rate drops to 20 Hz.
- **Manual tests:** [`m15_live_spectrum_plan.md`](./docs/plans/m15_live_spectrum_plan.md), section "Risks"
- **Issues:** none

## Check the AI Denoise panel and the Inworld install (M16 Tasks 16-001, 16-002)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-22 (implemented and automatically verified; the maintainer asked to continue without waiting)
- **Covers:** the rebuilt AI Denoise popup and node card, a model download from the panel, the settings upgrade to V5, `run.ps1 install-inworld` / `remove-inworld`
- **Manual tests:** Test Case 27 (part A)
- **Issues:** none

## Listen to AI Denoise and try it in a real game (M16 Task 16-003)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-22 (implemented, automatically verified and code reviewed; the maintainer used it with Inworld and recorded an A/B take, and it works well)
- **Covers:** listening to every model, the game-start warning and the GPU priority in a demanding game
- **Manual tests:** Test Case 27 (parts B and C)
- **Issues:** `KD-063`

## Check devices, resting and profiles with real people and games (M16 Tasks 16-004 to 16-007)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-22 (implemented; automated tests pass, checked live on an RTX 4070 Ti and AMD built-in graphics)
- **Covers:** device choice and speed check, FastEnhancer on graphics cards, Inworld on a second NVIDIA card, resting while silent, the six first-start profiles, settings V6
- **Manual tests:** Test Case 28
- **Issues:** none

## Help wanted: try AI Denoise on an Intel NPU or a Mac (M16 Task 16-007)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-22 (written from the makers' documentation and tested with stand-ins only; the maintainer has neither device)
- **Who can do this:** anyone with an Intel Core Ultra 200 or newer (NPU), or a Mac with an Apple chip
- **Covers:** FastEnhancer on the NPU (`.\run.ps1 install-npu`, then choose the NPU in the AI Denoise panel) and Inworld on the Mac's own graphics (`python tools/inworld_runtime/__init__.py install`)
- **Please report:** the device, whether the model loads, the delay and the share of late blocks shown in the panel, and how it sounds
- **Manual tests:** Test Case 28
- **Issues:** none

## Finish testing settings persistence, offline runner, HPF and the virtual input (M03, M10, M21)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-21 (marked finished with Phases 1-3; implemented and automatically verified earlier)
- **Covers:** settings surviving a real restart (Task 3-004), the offline node runner on a recording, the high-pass filter sweep (cutoff, Q, slope) and the output stream into a virtual input (Task 21-002A)
- **Manual tests:** Test Case 17 (restart leg, step 6), Test Case 15, Test Case 18 (steps 1 to 8), Test Case 20
- **Issues:** none

## Finish testing telemetry and logging (M04)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-12 (implemented 2026-12-10, code reviewed)
- **Covers:** Task 4-001 / 4-002 live telemetry stream (SSE) with polling fallback, Task 4-003 static runtime log, DSP-layer logging and `--dev` / `--telemetry` debug probes
- **Manual tests:** Test Case 22 (live stream in the browser at 30–60 FPS, polling fallback after 3 errors, stream resume), Test Case 24 (`--dev --telemetry` runtime log, 10 s sync, sample capture, trace and WAVs; restart without flags logs only debug and errors), and the restart leg of Test Case 17
- **Issues:** none

## Microphone unplug and replug recovery (KD-017)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-12
- **Covers:** the backend notices a microphone that stops delivering audio (`INPUT_LOST`), finds it again by name after a replug (even on a new device index) and restarts the engine without an app restart; webapp toasts for both events
- **Manual tests:** Test Case 25
- **Issues:** none

## Finish testing compressor and limiter (M12)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-13, implemented and done, manual testing in backlog (Task 12-002B code review done, Task 12-003 implemented and live-checked 2026-12-12)
- **Covers:** compressor Raw vs. Compressed and limiter Raw vs. Limited A/B captures, heard on the **Compare** tab, the Basic-mode `Scream Blocked` badge against real peaks, and the `KD-005` re-test (changing limiter lookahead, hold and reaction mode while audio flows never exceeds the ceiling)
- **Manual tests:** Test Case 26
- **Issues:** none

## Finish testing the speech gate and its hook (M13)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-17 (Tasks 13-001, 13-001b, 13-001c, 13-001d and 13-003 implemented and code reviewed; Task 13-002 infrastructure finished; its training run is the next item)
- **Covers:** the speech gate with a real microphone (onset not clipped, transients and distant voices rejected, T-LAT-1 take on the **Compare** tab), the in-panel **Download Silero Model** button (loads without a restart), the additive `vad` block of `GET /api/health`, and the push-to-talk hook for external clients (two-client edges, `hold_ms` test edge, forced release on bypass and shutdown, Host/Origin refusal, client count in the panel)
- **Manual tests:** Test Case 21 (steps 1-9) and Test Case 23 (steps 1-5)
- **Issues:** none

## Train the ResonantVAD-CNN (M13 Task 13-002)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-17 as infrastructure; the training run itself was skipped by the maintainer
- **Covers:** the real training run (`py tools/vad_training/__init__.py train|export|benchmark` in the training venv, LibriSpeech + MUSAN, several GB) and the acceptance benchmark T-13002-09 (`tests/validation/test_gate_labeled_corpus.py`, needs `tests/samples/vad`): within 2 F1 points of Silero, better on whisper/yell. Until trained weights exist, backend `resonant_cnn` cannot be selected; the gate keeps its running detector.
- **Related:** deferred to the late prototype stage together with speaker recognition (Task 13-004) and the push-to-talk scanner (Task 13-005), which will supply labeled clips for this run.
- **Also decides:** `KD-018` (whispers stay out, short sounds open the gate): the acceptance benchmark T-13002-09 and the three criteria of that entry on the reference setup. The compressor part is measured and needs no change: use `whisperBoost 12` for whispers.
- **Open choices when picked up:** CPU or GPU (CUDA torch in `.venv-train`), dataset download budget, Git LFS for the sample corpus
- **Issues:** none

## Hands-on checks of the defect fixes of 2026-12-19 and 2026-12-20

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-20 (automated gate green; code reviewed in nine rounds)
- **Covers:** click-free bypass of eight nodes and nothing replayed after rewiring or solo (`KD-021`, `KD-023`, `KD-024`); the **↻ Refresh devices** button with a real microphone (`KD-011`, `KD-007`); the `(fallback)` detector note on the speech gate card (`KD-016`); the web page and API in a browser, also through Docker on `localhost` (`KD-014`)
- **Manual tests:** Test Case 18 steps 9 to 11; step 6 of Test Case 25; open the app and use it once through the browser and once through Docker
- **Issues:** none

## Live open-speaker and workbench checks (KD-001, KD-002, KD-015, KD-016)

- **Tag:** `Manual testing pending`
- **Finished:** implemented and automatically verified earlier (M11.2, 2026-12-12); only the hardware leg is open
- **Covers:** `KD-001` and `KD-002`: live check with the speaker at `0 dB` and `+10 dB` gain (stable up to `-6 dB` was verified); `KD-015`: Test Case 8 (live monitoring) at buffer `512`, then `1024` or `2048` (set as in Test Case 7) on the workbench PC; `KD-016`: `setup.ps1` on the workbench PC finishes (the Visual C++ runtime check)
- **Manual tests:** Test Case 14, Test Case 8 at the buffer sizes above, `.\setup.ps1` on the workbench PC
- **Issues:** none
