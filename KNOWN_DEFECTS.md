# ResonantAudio — Known Defects & Deferred Improvements

This document tracks verified real-world defects, acoustic corner cases, and deferred quality-of-life improvements discovered during live hardware and integration testing. Each entry records reproduction conditions, engineering root-cause hypotheses, workarounds, and planned resolution milestones.

---

## 🎯 Open-Speaker Echo Handling Progress Tracker (`MicInputNode` Gain Ladder)

Because live speaker-to-mic loop stability improves monotonically as we fix clock drift, delay lockup, howling protection, and residual suppression, progress on `KD-001` and `KD-002` is benchmarked against the **maximum `Mic Input` gain (`trim`)** at which open-speaker monitoring handles echo cleanly without feedback runaway:

| Input Gain (`trim`) | Status | Milestone / Date | Live Verification Summary |
| :---: | :--- | :--- | :--- |
| **`-8.0 dB`** | ✅ Baseline | **M09** (2026-11-29) | Initial pre-gate/pre-ASRC ceiling before ambient self-oscillation on open speakers (`KD-001`) |
| **`-6.0 dB`** | ✅ **Achieved** | **M11.2 Step 1 (`511dcb8`)** (2026-12-02) | Verified live after event-driven WASAPI loopback + Silent Render Keeper + Adriaensen DLL/PI + Smith-Gossett ASRC (`+2.0 dB` live stability headroom over M09 baseline) |
| **`0.0 dB`** | 🧪 **Impl. · Pending Live Check** | **M11.2 Steps 2–4** (2026-12-02) | `DelayLockSupervisor` adaptive re-unlock + 5-criteria emergency howl override + WebRTC `NonLinearEstimate` RES fallback implemented & automated-verified; ready for live speaker check |
| **`+10.0 dB`** | 🚀 **Stretch Target** | **Future High-Gain Hardening** | Target stable open-speaker echo cancellation even at `+10.0 dB` boosted mic trim |

---

## Active Defects

### `KD-001` — Ambient Room Noise Acoustic Feedback Loop Above Stable Input Gain Ceiling (`input -> aec`)

- **Status**: `In Progress (M11.2 Steps 1–4 Implemented & Automated Verified; Live -6.0 dB Verified, Pending Live 0.0 dB Speaker Check)`
- **Severity**: `Medium` (Stable up to `-6.0 dB` live after Step 1 `511dcb8`; Steps 2–4 implemented & verified across continuous `DOUBLE_TALK` shift, howl override, and fallback RES tests)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/node.py`) + `MicInputNode` (`src/dsp_nodes/{mic_input,virtual_output}/node.py`) + Live Browser/Speaker Monitor (`Mic Input -> Echo Cancellation -> Monitor`)
- **Reported During**: Milestone 09 Manual Live Hardware Verification (2026-11-29)

#### Observed Behavior
- Live `Mic Input -> Echo Cancellation` cancels speaker playback echo cleanly and sounds stable across speech and test bursts when `Mic Input` trim is at or below `-8.0 dB`.
- However, when **`Mic Input` gain (`trim`) is raised above `-8.0 dB`** while actively monitoring `input -> aec` over open desktop speakers (with no external music playing), ambient room noise recirculates through the open acoustic speaker-to-mic loop and becomes **audibly self-oscillating / buzzing** as a feedback tail.

#### Technical Root-Cause Hypotheses
1. **No Noise Gate Yet (`M11` Prioritized Next)**:
   Idle room noise enters the mic unattenuated. Until **Milestone 11 (`5-State Noise Gate`)** is implemented, steady low-level microphone hiss and room ambience flow continuously out to the monitor/speakers and back into the microphone.
2. **Low-Level Energy Gating Floor in AEC (`DTD_MIN_REF_ENERGY` / `POST_RES_MIN_ECHO_ENERGY`)**:
   Near silence, recirculating ambient noise can hover near or below `DTD_MIN_REF_ENERGY` (`1e-7`) / `POST_RES_MIN_ECHO_ENERGY` (`1e-8`) or exhibit weak temporal autocorrelation compared to broadband room hiss, allowing low-level residual self-loopback energy to rebuild cleanly when open-loop mic gain pushes loop amplification above `1.0`.
3. **Closed Positive-Feedback Physics on Live Self-Monitoring**:
   While `PbfdafEchoCanceller`'s per-frame orthogonal projection guard strictly guarantees $E_{\text{out}} \le E_{\text{mic}}$ inside the linear echo canceller (`src/dsp_nodes/aec/node.py`), pushing `MicInputNode` trim above `-8 dB` adds net pre-AEC acoustic gain between the speakers and microphone across every round-trip of the live monitor stream.

#### Workaround
- Keep `Mic Input` gain (`trim`) at or below **`-8.0 dB`** when auditioning `input -> aec` over open speakers.
- Use headphones for continuous live monitoring (as noted in the amber `.aec-loop-warning` banner inside `#node-modal`), or keep live browser monitor **OFF** when testing high microphone trim while recording Dual-Track A/B via `⏺ Rec Solo A/B`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002A..D` — Implemented)**:
   - Reordered canonical default pipeline to `input -> aec -> gate -> ... -> output` (Schema V3 migration) so `EchoCancellationNode` models a strictly linear echo path and `NoiseGateNode` cleanly closes on residual echo tails without gate-modulated nonlinearity.
   - Added 4th-order `250 Hz` HPF + 2nd-order `4,500 Hz` LPF voice-band sidechain, `15.0 ms` RMS smoothing, `12 × 200 ms` stationarity-gated Min-Stats anti-latch margin guard, and non-blocking `POST /api/nodes/gate/calibrate` P95 room-floor calibration in `src/dsp_nodes/gate/node.py`.
   - Added Cohen & Berdugo (2002) MCRA stationary-noise-transparent dereverb and DTD-gated narrowband howl suppressor in `src/dsp_nodes/aec/node.py`.
2. **Milestone 11.2 (`Loopback Clock Sync & AEC Hardening` — Step 1 Verified Live @ `-6.0 dB`; Steps 2–4 Targeting `0.0 dB` / `+10.0 dB`)**:
   - **Step 1 (`511dcb8`, Implemented & Verified Live)**: Replaced sleep-jittered loopback polling with event-driven WASAPI capture + Silent Render Keeper + Adriaensen QPC DLL/PI controller + Smith-Gossett ASRC (`src/dsp_math/`, `src/audio/loopback.py`), lifting clean live speaker echo handling from `-8.0 dB` to **`-6.0 dB`** input gain (`trim`).
   - **Steps 2–4 (Implemented · Automated Verified, Pending Live `0.0 dB` Check)**: Step 2 (`DelayLockSupervisor` adaptive re-unlock in `src/dsp_nodes/aec/delay_lock_supervisor.py` & `bulk_delay_estimator.py`) + Step 3 (5-criteria DTD-independent emergency howl override in `closed_loop_howl_suppressor.py` & render-envelope RES fallback in `spectral_post_filter.py`) + Step 4 (`KD-003` shadow reset, set-based Schema V3 `_matches_topology()`, and DIP-clean per-node `peak_dbfs`/`rms_dbfs`).

---

### `KD-002` — Live Monitor Into Audible Speakers Causes Cleaned Vocals to Feedback-Loop Onto Themselves

- **Status**: `In Progress (M11.2 Steps 1–4 Implemented; Live -6.0 dB Verified, Pending Live 0.0 dB Check)`
- **Severity**: `Medium` (Echo handled live up to `-6.0 dB` input trim after `511dcb8`; Steps 2–4 targeting `0.0 dB` unity trim implemented & verified in offline suite)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/node.py`) + `NoiseGateNode` (`src/dsp_nodes/gate/node.py`) + `LoopbackReferenceService` (`src/audio/loopback.py`) + `BrowserAudioMonitorPlayer` (`design/mockup/mockup.js`)
- **Reported During**: Post-Milestone 11 Live Monitor & Speaker Feedback Hardware Testing (2026-12-01)

#### Observed Behavior
- When **live Monitor** is enabled and routed to desktop speakers that are audible to the microphone (`Mic Input -> Noise Gate -> Echo Cancellation -> Output -> Browser Monitor -> Speakers -> Mic`), speaking into the microphone causes the **cleaned vocal output** playing from the speakers to be picked back up by the microphone and **feedback-loop onto itself** (audible echo/re-circulation on top of live speech).
- During **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`), live browser monitoring was automatically muted so no feedback loop occurred, causing live monitor output and recorded output to sound noticeably different when using open speakers. **Since Task 21-002A (D6, 2026-12-08) the monitor keeps playing while recording**, so on open speakers the take now contains the same echo the monitor produces. Use headphones (or the server monitor on a headset) while recording until this defect is closed.
- Commit `2aa4654` fixed the 100% false-DTD freeze under positive mic trim (`+5 dB`) and the 128-sample DTD coherence lag, significantly improving stability and preventing runaway full-scale howling, but live vocal self-monitoring over audible speakers still exhibits residual vocal feedback-looping.

#### Technical Root-Cause Hypotheses
1. **Self-Monitoring Round-Trip Latency & Closed-Loop Vocal Recirculation**:
   Browser Web Audio monitoring (`BrowserAudioStreamService` + `MonitorRingProcessor` buffering + OS/WASAPI output) introduces ~60–110 ms of round-trip latency. While speaking continuously, the delayed cleaned voice from the speakers overlaps with ongoing near-end speech (continuous double-talk), limiting PBFDAF convergence rate and allowing residual vocal energy to re-enter the mic.
2. **Non-Linear Noise Gate Upstream of AEC (`input -> gate -> aec -> output`)**:
   Because `NoiseGateNode` currently sits upstream of `EchoCancellationNode`, gate `ATTACK`/`RELEASE` gain envelopes non-linearly modulate speaker echo before AEC sees it, and speaker echo above threshold can hold or re-trigger the gate open.
3. **Click-to-Audition Solo Bypass**:
   Opening a node settings popup (`Mic Input` or `Noise Gate`) while Monitor is ON switches live monitoring to Solo Audition (`input` or `input -> gate`), bypassing `EchoCancellationNode` until the popup is closed.

#### Workaround
- Use **headphones** whenever live browser monitoring is enabled.
- When using open desktop speakers, keep live **Monitor OFF** and rely on **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`) + A/B Review (`review.html`) to audition the true processed signal without acoustic feedback.
- Keep node popups closed during live speaker monitoring so audition stays on `Master Output`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002B..C` — Implemented)**:
   - Replaced binary shadow freeze with **Valin (2007)** continuous per-bin error-normalized NLMS step, upgraded RES to **WebRTC AEC3** subtractive Wiener filtering, added active-tail non-destructive `BulkDelayEstimator` lock hysteresis + DTD re-lock freeze, and added DTD-gated `ClosedLoopHowlSuppressor` (`src/dsp_nodes/aec/node.py`).
   - Promoted canonical `input -> aec -> gate -> ... -> output` default topology (`Schema V3`), tightened HTTP monitor streaming (`512 -> 256` frames, `2 ms` poll) and `MonitorRingProcessor` (`1536/6144/2048 -> 768/3072/1024`), and added `keepAecOnMonitor` Solo-Audition AEC Guard in `design/mockup/mockup.js`.
2. **Milestone 11.2 (Step 1 Live `-6.0 dB` Verified → Steps 2–4 Targeting `0.0 dB` & `+10.0 dB`)**:
   - Step 1 (`511dcb8`) stabilized loopback timing (`event_driven=True`, QPC DLL/PI, Smith-Gossett ASRC), enabling clean live echo cancellation at `-6.0 dB` `MicInputNode` trim.
   - Steps 2–3 target unity `0.0 dB` input trim live on speakers, with `+10.0 dB` tracked as our future high-gain stretch target.

---

### `KD-003` — `AudioPipelineService.reset_all_nodes()` Does Not Reset Audition Shadow Clones

- **Status**: `Resolved (M11.2 Step 4)`
- **Severity**: `Low`
- **Component**: `AudioPipelineService` (`src/dsp_graph/audio_pipeline_service.py`)
- **Reported During**: S4.2 refactor audit (2026-12-02)

#### Observed Behavior
- The class defined `reset_all_nodes()` twice; Python kept the second definition, which resets the crossfader and every graph node but not the `AuditionShadowPool` clones. The first definition (dead code, removed in S4.2) also reset shadow clones but called a non-existent `graph.list_nodes()`.
- Pinned by `tests/test_dsp_graph/test_public_api.py::TestResetAllNodes`.

#### Technical Root-Cause Hypotheses
- Leftover from an earlier refactor; the shadow-pool reset was never wired into the surviving method.

#### Resolution
- **Fixed in M11.2 Step 4**: Wired `self._shadow_pool.reset_all()` directly inside `AudioPipelineService.reset_all_nodes()` alongside resetting all graph nodes and `CrossfadeMixer`, and updated `AudioNode.reset()` to reset telemetry `peak_dbfs`/`rms_dbfs` to `SILENCE_DBFS`. Verified in `tests/test_dsp_graph/test_public_api.py::TestResetAllNodes::test_resets_every_graph_node_and_crossfader` asserting both `_active_clones` and `_prev_clones` are reset.

---

### `KD-004` — Live Parameter Changes From HTTP Threads Race the DSP Worker (Limiter `lookahead`/`holdMs`/`reactionMode`, AEC `tailMs`)

- **Status**: `Resolved (M12 Task 12-002B Part 3a)`
- **Severity**: `High` (the DSP worker thread died silently; the engine kept reporting `RUNNING` with no audio output)
- **Component**: `AudioNode` parameter setters called from `GraphController.update_node` / `SettingsRuntimeHydrator.hydrate_runtime` against live nodes; `SafetyLimiter` (`src/dsp_output_controls/safety_limiter.py`), `SlidingWindowMin` (`src/dsp_math/sliding_window_min.py`), `PbfdafEchoCanceller` (`src/dsp_nodes/aec/pbfdaf_echo_canceller.py`), `AudioEngineService._dsp_worker_loop` (`src/audio/engine.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), found by stress-probing the live HTTP API while audio flowed

#### Observed Behavior
- Dragging (or PUTting with `preview: true`) the limiter `lookahead`, `holdMs`, or `reactionMode`, or the AEC `tailMs`, while audio is flowing raised `ValueError: could not broadcast input array ...` inside the DSP worker thread within roughly `10–90` requests. The worker had no `try/except`, so the thread ended and audio stopped permanently while the engine status stayed `RUNNING`.
- Compressor and Noise Gate parameters, and the other limiter parameters, were exercised the same way and did not fail.

#### Technical Root-Cause Hypotheses
- Setters executed on the HTTP thread resize window and partition arrays (`SlidingWindowMin.configure`, AEC partition buffers) while `process()` on the worker thread was mid-block, so array shapes diverged between two statements of the same block.

#### Resolution
- **Fixed in Part 3a**: node mutations now run through an `INodeCommandExecutor` (`src/audio/command_executor.py`). `WorkerCommandExecutor` hands each command to the DSP worker over a `queue.SimpleQueue`; the worker drains it before every block and on idle iterations, so live DSP state has a single writer and no lock is taken on the worker. `GraphController.update_node` (including rollback), `SettingsRuntimeHydrator.hydrate_runtime`, and the `PUT /api/global` mode/device propagation use it; stopped engines run commands inline.
- The worker loop now catches exceptions per block (`dsp_error_count` / `last_error` in `GET /api/state` → `dsp_errors`), so a failing node costs one block instead of ending audio.
- Verified by `tests/test_api/test_live_node_updates_api.py` (`0` lost blocks under live limiter/AEC changes; the same test fails with `70` lost blocks when the worker executor is replaced by inline execution), `tests/test_audio/test_command_executors.py`, and `tests/test_audio/test_engine_command_path.py`.

#### Follow-ups From the Whole-Milestone Code Review (2026-12-03, all resolved, one commit each)
- **Remaining live mutations moved onto the executor (finding 1)**: `GraphController.update_edges`, `set_audition`, `calibrate_gate`, and the edge/audition/shadow-pool steps of `SettingsRuntimeHydrator.hydrate_runtime` also ran on HTTP threads; they now run on the worker. `tests/test_api/test_live_graph_commands_api.py`.
- **Ownership-aware detach (finding 4)**: a stale worker that outlived the `stop()` join could detach its restarted successor, silently restoring this race; `detach_worker(worker)` is now keyed by thread identity and the stale worker exits. `tests/test_audio/test_command_executors.py`, `tests/test_audio/test_engine_command_path.py`.
- **Rejected updates no longer reset DSP (finding 5)**: `AudioNode.apply_parameter_batch` validates the whole batch first (compressor and limiter pre-validate); other nodes roll back by value without `clear_parameters()`/`reset()`. `tests/test_dsp/test_atomic_parameter_updates.py`. Remaining: gate and AEC do not pre-validate, so a rejected batch briefly applies earlier keys before the value-only restore.
- **Apply-then-persist for `PUT /api/global` (finding 6)**: the document is persisted only after the live nodes accepted the change, with a best-effort engine reconfigure revert. `tests/test_api/test_global_update_consistency.py`.
- **Hydration failures are surfaced (finding 7)**: `StateStoreConstants.NODE_APPLY_TIMEOUT_S = 2.0` bounds every executor call in `hydrate_runtime`; a failure returns `nodes_applied=false` and `PUT /api/settings` / `POST /api/settings/reset` answer HTTP 500 (the document stays persisted so the client can retry). `tests/test_api/test_settings_hydration_failure_api.py`.
- **Limiter `reactionMode` is a preset (finding 8)**: timing defaults apply only when the mode changes; a full-state echo no longer blocks them (dossier `limiter_node_validation.md` §5). Residual: a mode change carrying timing identical to the current timing is treated as an echo.
- **Compressor reset and upward detector (finding 9)**: `CompressorNode.reset()` calls `super().reset()` and republishes idle meters; the upward RMS detector now tracks the sidechain every block, removing a late whisper lift of up to `7.1 dB` at `100 ms` after a toggle (dossier `compressor_node_validation.md` §5).
- **Failing-node containment (finding 10)**: `AudioNode.process` contains node exceptions (limiter falls back to a hard clamp at full scale, others pass through), a per-node circuit breaker trips after `8` consecutive failures, and `GET /api/state` keeps `dsp_errors` and adds `dsp_health`. Before this a deterministic node fault dropped about `950` blocks per second while the engine reported `RUNNING`. `tests/test_dsp_core/test_node_fault_containment.py`, `tests/test_audio/test_engine_fault_containment.py`, `tests/test_api/test_dsp_health_api.py`. Residual: the mockup does not display `dsp_health` yet (Part B).
- **Not audited, still open**: `AudioEngineService.reconfigure`, `update_sample_rate`, `consume_calibration_result` and the loopback arming were not checked for the same race, and reads (`get_node`, telemetry) still happen directly on HTTP threads.

---

### `KD-005` — Live Limiter `lookahead`/`holdMs`/`reactionMode` Change Lets Peaks Through the Ceiling

- **Status**: `Resolved (M12 Task 12-002B Part 3b)`
- **Severity**: `High` (output reached `+4.7 .. +6.2 dBTP` against a `-1.0 dBTP` ceiling, i.e. above digital full scale)
- **Component**: `SafetyLimiter._reconfigure_windows` (`src/dsp_output_controls/safety_limiter.py`), `PeakLimiterNode` (`src/dsp_nodes/limiter/node.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), measured single-threaded with no race

#### Observed Behavior
- With a continuous `+9.5 dBFS` tone, changing `lookahead` (`1.5 -> 3.0 ms` or `1.5 -> 0.5 ms`) or `reactionMode` (`fast -> smooth`) mid-stream raised the output true peak to `+4.74` / `+6.20` / `+4.74 dBTP` (ceiling `-1.0`). `holdMs`, `truePeak`, `release`, and `ceiling` changes did not overshoot in the same test.

#### Technical Root-Cause Hypotheses
- `_reconfigure_windows` clears the sliding-minimum and box-smoother history, but the delay line still holds loud audio that the new windows never analyzed, so those samples emerge unlimited.
- A plain reset-and-resume fix is also insufficient: the abrupt cut from full-scale audio to silence rings in the `4x` true-peak filter and measured `-0.85 dBTP` (`180 Hz`) and `-0.40 dBTP` (`11 kHz`) against the `-1.00` ceiling. A fade-in alone gave no improvement; a `>= 0.5 ms` fade-out before the reset plus a fade-in after it held every swept case at `-1.00 dBTP`.

#### Resolution
- **Fixed in Part 3b**: `SafetyLimiter` now *stages* a window-geometry change (`lookahead`, `holdMs`, `truePeak`, and therefore the `reactionMode` preset that sets all three) and applies it as a transition driven by the new `GeometryFadeSequencer` (`src/dsp_output_controls/geometry_fade.py`, phases in `src/dsp_output_controls/geometry_fade_phase.py`): a `1.0 ms` linear output fade-out (research minimum `0.5 ms`; `LevelStageConstants.LIMITER_GEOMETRY_FADE_MS` / `LIMITER_MIN_GEOMETRY_FADE_MS`), the window, delay-line, release and true-peak rebuild at the exact null (`_apply_staged_geometry`), a silent hold for the new latency while the emptied delay line refills, and a `1.0 ms` fade-in on the re-emerging audio.
- Setters still report the requested value immediately, while `get_latency_samples()` and the active true-peak detector (`get_active_true_peak()`) stay on the old alignment until the null, so no block is ever processed with mismatched windows and delay. Node mutations already arrive on the DSP worker single-writer path (`WorkerCommandExecutor` drains its queue before every block), so the transition is armed between blocks and runs sample-exact inside `process_inplace`; the ramp tables are built in `configure`, so nothing is allocated per block.
- A request whose derived geometry is unchanged (the GUI's full-state echo, or `holdMs` inside the true-peak floor) never arms a transition, so steady-state processing is untouched: the pre-fix output vectors reproduce byte-for-byte.
- The refill hold goes beyond the researched fade pair: a restore ramp spent on the silent refill left the first re-emerging sample at full gain, which measured `27x` the tone's own sample-to-sample step at `180 Hz` (an audible click). With the hold the largest step across the whole transition is `0.73x` the pre-change maximum.
- Measured after the fix (`+9.5 dBFS` tone, `-1.0 dBTP` ceiling, independent `4x` probe): `lookahead 1.5 -> 3.0 ms`, `1.5 -> 0.5 ms` and `reactionMode fast -> smooth` at `180 Hz`, `3 kHz`, and `11 kHz` all hold `-1.00 dBTP` (this worktree's pre-fix reproduction measured `+4.71 .. +9.73 dBTP`). A `60`-case sweep (`5` frequencies x `3` target lookaheads x `4` change instants) has a worst case of `-0.996 dBTP` at `11 kHz`, where the restore ramp's own modulation adds `0.004 dB`. `8 / 44.1 / 96 / 192 kHz`, block sizes `32 .. 1024` (bit-identical outputs across block sizes), and back-to-back changes `0 .. 96` samples apart all hold `-1.00 dBTP`.
- Verified by `tests/test_dsp_output_controls/test_geometry_fade.py` (`12` ramp shape, phase order, re-arm continuity, overrun and configuration cases), `tests/test_dsp_output_controls/test_safety_limiter.py::TestSafetyLimiterLiveGeometry` (`9` cases: ceiling across live `lookahead`/`holdMs`/mode-timing changes, staging and latency hand-over, no-op changes never ducking, sample-exact block-size invariance, `truePeak` staging, `reset()` applying staged geometry, and the recorded pre-fix steady-state vector), and `tests/test_dsp/test_limiter.py::test_live_reaction_mode_change_holds_the_ceiling` / `::test_live_lookahead_change_holds_the_ceiling`. Full suite `457 / 457`.

---

### `KD-006` — Monitor Output Target Selection Is Ignored; Live Monitor Always Plays on the OS Default Device

- **Status**: `Fix Implemented (Task 6-004, 2026-12-08); pending live hardware check (MANUAL_TESTING_PLAN.md Test Case 19)`
- **Severity**: `Medium` (no audio loss, but the setting looks functional and is not; users with headphones and speakers can't keep the monitor off the speakers without changing the Windows default device, which also feeds KD-002)
- **Component**: `GlobalSettingsModal.vue` (`#cfg-phones`), `BrowserAudioMonitorPlayer` (`frontend/webapp/src/audio/MonitorRingWorklet.ts`), `wsGlobalPopup.ts`, `pipelineDefaults.ts`
- **Reported During**: User live hardware check, Global Settings → Monitor Output Target = `Headphones (Sony INZONE H9)` (2026-12-08)

#### Observed Behavior
- Selecting any entry in **Monitor Output Target (Browser Web Audio)** and pressing OK has no audible effect: the live monitor keeps playing on the browser's / Windows' default output device.

#### Technical Root-Cause Hypotheses
1. **The dropdown is a mockup leftover**: `#cfg-phones` lists three hardcoded strings (`Browser Page Output (OS Default)`, `Headphones (Sony INZONE H9)`, `Focusrite Scarlett 2i2`), not the machine's real output devices.
2. **The selection is persisted but never applied**: `applyGlobalPopup()` writes `globalState.phones` and syncs it to the server as `phones` / `monitor_device_name`, but nothing reads it back on the client.
3. **The player has no sink routing**: `BrowserAudioMonitorPlayer.prepareAudioContext()` always connects to `audioCtx.destination` and never calls `AudioContext.setSinkId()`.
4. **Never scoped**: Milestone 06 Task 6-003 specified playback on the "active OS output device" only; no task covered per-device monitor routing.

#### Workaround
- Set the wanted device as the Windows default playback device (or the per-app output for the browser in Windows *Volume mixer → App volume and device preferences*) before enabling Monitor.

#### Resolution
- **Fixed in Task 6-004** ([`docs/plans/m06_monitor_output_device_plan.md`](./docs/plans/m06_monitor_output_device_plan.md) v1.1): `MonitorOutputDeviceCatalog` lists real `audiooutput` devices (`enumerateDevices()`, with a one-click **Show device names** permission request), `BrowserAudioMonitorPlayer.setOutputDevice()` applies `AudioContext.setSinkId()` on every context creation and live on **OK**, and `wsMonitorOutput.ts` re-applies the saved label on settings load/import/reset and on `devicechange`. The device label stays the persisted value (no server change). A missing device or a rejected `setSinkId` plays on the OS default with one toast; Firefox/Safari disable the dropdown with a note.
- Verified by the frontend gate (`check:standards`, `typecheck`, `build`); live check pending in `MANUAL_TESTING_PLAN.md` Test Case 19.

---

## Defect Log Template

```markdown
### `KD-XXX` — Short Descriptive Title

- **Status**: `Open | In Progress | Resolved`
- **Severity**: `Low | Medium | High | Critical`
- **Component**: `module/path.py`
- **Reported During**: `Milestone / Test Case / Date`

#### Observed Behavior
...

#### Technical Root-Cause Hypotheses
...

#### Workaround
...

#### Planned Resolution Path
...
```

---

## Cross-References

- [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md)
- [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)
- [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md)
- [`docs/plans/m09_io_and_aec_plan.html`](./docs/plans/m09_io_and_aec_plan.html)
- [`docs/plans/m11_1_idle_room_fix_plan.html`](./docs/plans/m11_1_idle_room_fix_plan.html)
- [`docs/plans/m11_2_loopback_aec_fix_plan.html`](./docs/plans/m11_2_loopback_aec_fix_plan.html)
- [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md)
- [`docs/dsp_research/loopback_clock_sync.md`](./docs/dsp_research/loopback_clock_sync.md)
- [`docs/dsp_research/aec_delay_estimation.md`](./docs/dsp_research/aec_delay_estimation.md)
