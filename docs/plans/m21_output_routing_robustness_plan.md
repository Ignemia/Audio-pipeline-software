# M21 Plan: Output Routing Robustness (21-002A verification items 2–6)

> **Status: implemented 2026-12-09 (T-ORR-01 – T-ORR-06 green; manual TC20 step 8 pending).** Plan 2026-12-09; implementation authorised by the user on 2026-12-09 ("prepare the plan, do research write dossier and when it has a full plan implement it"). Follows the 21-002A verification (`m21_virtual_input_output_plan.md` §12). Items 1 and 7 are deferred as `KD-008` / `KD-009`; the fill-loop aliasing is `KD-010` (separate plan `m21_output_fill_estimator_plan.md`).
> **Research**: dossier `agent_memory/artifacts/dossiers/m21_output_routing_robustness/` (S1–S13, experiments E1–E3). Not a DSP stage; no `docs/dsp_research` entry needed.
> **Names today** (the text below keeps the names it was built with): `m_apply_saved`, `m_run_refresh`, `m_retry_failed`, `m_shutdown` and `m_reload_from_store` are in `OutputRoutingService` (`src/config`), not in `OutputRoutingController`; `m_check_stream` is `HardwareOutputStreamService.m_close_if_stopped`; the lock is `DeviceRoutingParts.m_write_lock`; the refresh guard is `InputReconnectPass.m_run_refresh`; replace, reset and import are in `SettingsApplyService`, whose `c_FillOmitted` took over from `Api_Keep_Omitted_Global`.

## 0. Problem

The verification drafts fixed the visible symptoms, but five gaps remain:

| # | Item | Remaining gap |
| --- | --- | --- |
| 2 | Settings save erases the destination | Replace/reset/import and `PUT /api/output-routing` run on separate request threads (`ThreadingHTTPServer`). A replace can read the routing snapshot, lose a routing `PUT` that lands in between, and write the old routing back. |
| 3 | Device refresh frees open streams | Close → scan → reopen are two hooks around the scan. A routing request can reopen a sink while PortAudio is terminated, and a failing scan skips the reopen. |
| 4 | Recording device shows "missing" | The logic is right, but there are no tests for a name present in both directions or for an unknown name. |
| 5 | Stale "Streaming" status | The stopped stream is only reported while polling. The push keeps resampling into a dead ring, and nothing records that a reopen is due. |
| 6 | No reconnect | Only the manual ↻ Reconnect exists. Plan §1.4 promised automatic recovery. |

## 1. Design

### 1.1 One write gate (item 2)
`ApplicationLauncher` creates one `threading.RLock` (`output_write_lock`) and injects it as `write_lock` into:
- `SettingsController`, around replace (`PUT /api/settings`), reset and import, from the routing snapshot up to the notify;
- `OutputRoutingController`, around `m_put_routing`, `m_apply_saved`, `m_run_refresh` and `m_retry_failed`.

An `RLock` is used because the settings notify re-enters `OutputRoutingController.m_reload_from_store` on the same thread. The default `None` builds a private lock, so existing tests and constructors keep working. The server keeps preserving omitted routing keys (`Api_Keep_Omitted_Global`), a documented exception to pure `PUT` replace (RFC 9110 §9.3.4): routing is owned by its own endpoint. An imported destination that does not exist on this machine shows `missing` (documented in the GUI spec).

### 1.2 Atomic refresh (item 3)
`DeviceController(..., refresh_guard: Callable[[Callable[[], object]], object] | None = None)` replaces `before_refresh` / `after_refresh`. `m_refresh_devices` calls `refresh_guard(scan)` when a guard is set, and `scan()` otherwise.

`OutputRoutingController.m_run_refresh(scan_devices: Callable[[], ServiceResult[list[AudioDeviceInfo]]]) -> ServiceResult[list[AudioDeviceInfo]]`, under the gate:
1. close all sinks (`m_suspend_for_refresh`);
2. `result = scan_devices()` in `try`;
3. reopen in `finally` (`m_resume_after_refresh`; never `return` there);
4. return the result.

A failing scan still reopens and the exception propagates to the API's existing error path. `KD-007` (the mic stream during refresh) was left untouched here and was resolved on 2026-12-20. A non-destructive rescan is not available: the bundled PortAudio's `PaWasapi_UpdateDeviceList` returns `paInternalError` (dossier E1).

### 1.3 Recording-device tests (item 4)
No code change. New tests:
- a name present as both output and input resolves to the output (`streaming`);
- an input-only name → `error` + `MSG_RECORDING_DEVICE`;
- an unknown name → `missing`.

### 1.4 Sticky stopped detection (item 5)
`HardwareOutputStreamService`:
- `m_check_stream() -> bool`: if state is `streaming` and `not stream.m_is_active()`, close the stream (outside the callback), set state `error` with `MSG_STREAM_STOPPED`, keep the device name, and set retryable. Returns True when the sink was just marked stopped.
- `m_is_retryable() -> bool`: True for open failure or stopped stream; False for idle/closed, `missing` and recording-device errors (`m_set_error` takes `retryable: bool = False`).
- `m_push_block` already returns 0 without an open stream; `m_check_stream` closing the stream makes that cover a dead device too.
- `m_get_status_dict` calls `m_check_stream()` first, so polling makes the state sticky. The supervisor also calls it, so the state is sticky without polling.
- **Review fix (2026-12-10)**: the getter is now read-only (reports `error`, `MSG_STREAM_STOPPED`, `retryable` while the stream reads inactive), and only the reconnect pass mutates: `m_check_stream` closes the stream after `STOPPED_CONFIRM_CHECKS` = 2 consecutive inactive reads, so one failed `active` query cannot stop audio. A real device stop is therefore re-opened on the second supervisor pass (about 4 s). The status exposes `retryable` (`KEY_RETRYABLE`), which the picker uses to show ↻ Reconnect.

### 1.5 Automatic reconnect (item 6)
Built as `ReconnectSupervisor` in `src/audio/reconnect_supervisor/` (it now also serves the microphone):
```
class ReconnectSupervisor:
    def __init__(self, retry_pass: Callable[[], int], base_interval_s: float = 2.0,
                 max_interval_s: float = 30.0, thread_name: str = "output-reconnect") -> None
    def m_start(self) -> bool          # daemon thread "output-reconnect"
    def m_stop(self, timeout_s: float = 2.0) -> bool
    def m_tick(self) -> float          # one retry pass; returns the next wait (testable without threads)
```
For the outputs, `retry_pass` is `OutputRoutingController.m_retry_failed() -> int`. Under the gate, it runs `m_check_stream()` on every sink, reopens each retryable sink on its saved device name, and returns how many sinks needed a reconnect in this pass. Backoff: after a pass that needed none, the wait resets to the base interval; otherwise it doubles up to the maximum. Counting attempts rather than remaining failures makes a flapping device (re-opens, stops again) back off too. The thread waits on an `Event`, so `m_stop` returns at once. The launcher starts the supervisor after `m_apply_saved()` and stops it first in `m_stop`, then calls `OutputRoutingController.m_shutdown()` (instead of `m_output_bus.m_close_all()`): under the gate it closes both sinks and sets a flag that makes `m_apply_master`/`m_apply_monitor`/`m_retry_failed` no-ops, so a pass that was blocked on the gate when `m_stop` timed out cannot re-open a sink. `m_stop` keeps the thread reference until the thread exits, and `m_start` refuses while it is alive. The backoff counts attempts: one successful recovery makes the next check 4 s instead of 2 s, which is the price of backing off a flapping device without separate flap tracking. Shutdown waits for an HTTP write that holds the gate (deliberate). ↻ Reconnect stays for an immediate retry. **Limitation**: a device first plugged in after startup is not in PortAudio's list until a refresh (**↻ Refresh devices**; `KD-007` is resolved), so it stays `missing`.

## 2. Constants
`ReconnectConstants` (`src/audio`): `BASE_INTERVAL_S = 2.0`, `MAX_INTERVAL_S = 30.0`, `OUTPUT_THREAD_NAME = "output-reconnect"`, `STOP_TIMEOUT_S = 2.0`.

## 3. Tests
| ID | Test | Pass |
| --- | --- | --- |
| T-ORR-01 | A routing `PUT` started while a settings replace holds the gate is applied after it; the final store and routing keep the `PUT` destination | final destination == PUT value |
| T-ORR-02 | `m_run_refresh` with a raising scan reopens the sinks and re-raises | sinks reopened, exception raised |
| T-ORR-03 | A name present in both directions → `streaming`; input-only → `error`; unknown → `missing` | states as listed |
| T-ORR-04 | A stream that goes inactive → `m_check_stream` True, state `error`/`MSG_STREAM_STOPPED`, stream closed, retryable; push returns 0 | as listed |
| T-ORR-05 | `m_retry_failed` reopens a stopped sink on the pass that confirms the stop and returns 1 for that pass (0 otherwise); a recording-device error is not retried | count and states |
| T-ORR-06 | Supervisor `m_tick` backoff: 2 → 4 → … → 30 while failing, back to 2 after success; `m_start`/`m_stop` join within the timeout | intervals as listed |

## 4. Docs
`ARCHITECTURE.md` (supervisor, gate), `GUI_SPECIFICATION.md` §9.0a (automatic reconnect, import → `missing`), `MANUAL_TESTING_PLAN.md` TC20 step 8 (waits for the automatic reconnect), `CHANGELOG.md`, `m21_virtual_input_output_plan.md` §1.4/§12 cross-reference, `docs/deck_data/plans/m21.json` (tests, constants, class).
