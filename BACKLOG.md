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
