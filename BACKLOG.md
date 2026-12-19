# Backlog

Work that is finished in code but whose manual hardware tests were deferred by the maintainer. Each item is marked finished in [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md) and the docs deck. Its automated tests pass; only the hands-on check with real devices is outstanding. The test steps are in [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md).

**Found a bug in one of these?** Open a GitHub issue as usual: what you did, what you expected, what happened, your OS, audio devices and browser, and the runtime log if you ran with `--dev` (`debug_probes/logs/`). The maintainer then tags the matching item below as **Manual testing failed** and links the issue.

**Tags:** `Manual testing pending` (not tested by hand yet) · `Manual testing failed` (an issue was found, see link) · `Manual testing passed` (verified; the item can be removed)

---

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
- **Covers:** compressor Raw vs. Compressed and limiter Raw vs. Limited A/B captures on `/review.html`, the Basic-mode `Scream Blocked` badge against real peaks, and the `KD-005` re-test (changing limiter lookahead, hold and reaction mode while audio flows never exceeds the ceiling)
- **Manual tests:** Test Case 26
- **Issues:** none

## Finish testing the speech gate and its hook (M13)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-17 (Tasks 13-001, 13-001b, 13-001c, 13-001d and 13-003 implemented and code reviewed; Task 13-002 infrastructure finished; its training run is the next item)
- **Covers:** the speech gate with a real microphone (onset not clipped, transients and distant voices rejected, T-LAT-1 take on `/review.html`), the in-panel **Download Silero Model** button (loads without a restart), the additive `vad` block of `GET /api/health`, and the push-to-talk hook for external clients (two-client edges, `hold_ms` test edge, forced release on bypass and shutdown, Host/Origin refusal, client count in the panel)
- **Manual tests:** Test Case 21 (steps 1-9) and Test Case 23 (steps 1-5)
- **Issues:** none

## Train the ResonantVAD-CNN (M13 Task 13-002)

- **Tag:** `Manual testing pending`
- **Finished:** 2026-12-17 as infrastructure; the training run itself was skipped by the maintainer
- **Covers:** the real training run (`py tools/vad_training/__init__.py train|export|benchmark` in the training venv, LibriSpeech + MUSAN, several GB) and the acceptance benchmark T-13002-09 (`tests/validation/test_gate_labeled_corpus.py`, needs `tests/samples/vad`): within 2 F1 points of Silero, better on whisper/yell. Until trained weights exist, backend `resonant_cnn` cannot be selected; the gate keeps its running detector.
- **Related:** deferred to the late prototype stage together with speaker recognition (Task 13-004) and the push-to-talk scanner (Task 13-005), which will supply labeled clips for this run.
- **Open choices when picked up:** CPU or GPU (CUDA torch in `.venv-train`), dataset download budget, Git LFS for the sample corpus
- **Issues:** none
