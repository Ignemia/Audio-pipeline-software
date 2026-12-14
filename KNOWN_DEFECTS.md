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
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) + `MicInputNode` (`src/dsp_nodes/mic_input/mic_input_node/mic_input_node.py` / `src/dsp_nodes/virtual_output/virtual_output_node/virtual_output_node.py`) + Live Browser/Speaker Monitor (`Mic Input -> Echo Cancellation -> Monitor`)
- **Reported During**: Milestone 09 Manual Live Hardware Verification (2026-11-29)

#### Observed Behavior
- Live `Mic Input -> Echo Cancellation` cancels speaker playback echo cleanly and sounds stable across speech and test bursts when `Mic Input` trim is at or below `-8.0 dB`.
- However, when **`Mic Input` gain (`trim`) is raised above `-8.0 dB`** while actively monitoring `input -> aec` over open desktop speakers (with no external music playing), ambient room noise recirculates through the open acoustic speaker-to-mic loop and becomes **audibly self-oscillating / buzzing** as a feedback tail.

#### Technical Root-Cause Hypotheses
1. **No Noise Gate Yet (`M11` Prioritized Next)** *(historical hypothesis; as of 2026-12-09 the 5-state noise gate is implemented (M11, M11.1) and in the default chain)*:
   Idle room noise enters the mic unattenuated. Until **Milestone 11 (`5-State Noise Gate`)** is implemented, steady low-level microphone hiss and room ambience flow continuously out to the monitor/speakers and back into the microphone.
2. **Low-Level Energy Gating Floor in AEC (`DTD_MIN_REF_ENERGY` / `POST_RES_MIN_ECHO_ENERGY`)**:
   Near silence, recirculating ambient noise can hover near or below `DTD_MIN_REF_ENERGY` (`1e-7`) / `POST_RES_MIN_ECHO_ENERGY` (`1e-8`) or exhibit weak temporal autocorrelation compared to broadband room hiss, allowing low-level residual self-loopback energy to rebuild cleanly when open-loop mic gain pushes loop amplification above `1.0`.
3. **Closed Positive-Feedback Physics on Live Self-Monitoring**:
   While `PbfdafEchoCanceller`'s per-frame orthogonal projection guard strictly guarantees $E_{\text{out}} \le E_{\text{mic}}$ inside the linear echo canceller (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`), pushing `MicInputNode` trim above `-8 dB` adds net pre-AEC acoustic gain between the speakers and microphone across every round-trip of the live monitor stream.

#### Workaround
- Keep `Mic Input` gain (`trim`) at or below **`-8.0 dB`** when auditioning `input -> aec` over open speakers.
- Use headphones for continuous live monitoring (as noted in the amber `.aec-loop-warning` banner inside `#node-modal`), or keep live browser monitor **OFF** when testing high microphone trim while recording Dual-Track A/B via `⏺ Rec Solo A/B`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002A..D` — Implemented)**:
   - Reordered canonical default pipeline to `input -> aec -> gate -> ... -> output` (Schema V3 migration) so `EchoCancellationNode` models a strictly linear echo path and `NoiseGateNode` cleanly closes on residual echo tails without gate-modulated nonlinearity.
   - Added 4th-order `250 Hz` HPF + 2nd-order `4,500 Hz` LPF voice-band sidechain, `15.0 ms` RMS smoothing, `12 × 200 ms` stationarity-gated Min-Stats anti-latch margin guard, and non-blocking `POST /api/nodes/gate/calibrate` P95 room-floor calibration in `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`.
   - Added Cohen & Berdugo (2002) MCRA stationary-noise-transparent dereverb and DTD-gated narrowband howl suppressor in `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`.
2. **Milestone 11.2 (`Loopback Clock Sync & AEC Hardening` — Step 1 Verified Live @ `-6.0 dB`; Steps 2–4 Targeting `0.0 dB` / `+10.0 dB`)**:
   - **Step 1 (`511dcb8`, Implemented & Verified Live)**: Replaced sleep-jittered loopback polling with event-driven WASAPI capture + Silent Render Keeper + Adriaensen QPC DLL/PI controller + Smith-Gossett ASRC (`src/dsp_math/`, `src/audio/loopback_reference_service/loopback_reference_service.py`), lifting clean live speaker echo handling from `-8.0 dB` to **`-6.0 dB`** input gain (`trim`).
   - **Steps 2–4 (Implemented · Automated Verified, Pending Live `0.0 dB` Check)**: Step 2 (`DelayLockSupervisor` adaptive re-unlock in `src/dsp_nodes/aec/delay_lock_supervisor/delay_lock_supervisor.py` & `bulk_delay_estimator.py`) + Step 3 (5-criteria DTD-independent emergency howl override in `closed_loop_howl_suppressor.py` & render-envelope RES fallback in `spectral_post_filter_service.py`) + Step 4 (`KD-003` shadow reset, set-based Schema V3 `_matches_topology()`, and DIP-clean per-node `peak_dbfs`/`rms_dbfs`).

---

### `KD-002` — Live Monitor Into Audible Speakers Causes Cleaned Vocals to Feedback-Loop Onto Themselves

- **Status**: `In Progress (M11.2 Steps 1–4 Implemented; Live -6.0 dB Verified, Pending Live 0.0 dB Check)`
- **Severity**: `Medium` (Echo handled live up to `-6.0 dB` input trim after `511dcb8`; Steps 2–4 targeting `0.0 dB` unity trim implemented & verified in offline suite)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) + `NoiseGateNode` (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`) + `LoopbackReferenceService` (`src/audio/loopback_reference_service/loopback_reference_service.py`) + browser monitor playback (`frontend/webapp/src/audio/MonitorRingWorklet.ts`, `frontend/webapp/src/workstation/wsMonitorOutput.ts`; originally `design/mockup/mockup.js`)
- **Reported During**: Post-Milestone 11 Live Monitor & Speaker Feedback Hardware Testing (2026-12-01)

#### Observed Behavior
- When **live Monitor** is enabled and routed to desktop speakers that are audible to the microphone (`Mic Input -> Noise Gate -> Echo Cancellation -> Output -> Browser Monitor -> Speakers -> Mic`), speaking into the microphone causes the **cleaned vocal output** playing from the speakers to be picked back up by the microphone and **feedback-loop onto itself** (audible echo/re-circulation on top of live speech).
- During **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`), live browser monitoring was automatically muted so no feedback loop occurred, causing live monitor output and recorded output to sound noticeably different when using open speakers. **Since Task 21-002A (D6, 2026-12-08) the monitor keeps playing while recording**, so on open speakers the take now contains the same echo the monitor produces. Use headphones (or the server monitor on a headset) while recording until this defect is closed.
- Commit `2aa4654` fixed the 100% false-DTD freeze under positive mic trim (`+5 dB`) and the 128-sample DTD coherence lag, significantly improving stability and preventing runaway full-scale howling, but live vocal self-monitoring over audible speakers still exhibits residual vocal feedback-looping.

#### Technical Root-Cause Hypotheses
1. **Self-Monitoring Round-Trip Latency & Closed-Loop Vocal Recirculation**:
   Browser Web Audio monitoring (`BrowserAudioStreamService` + `MonitorRingProcessor` buffering + OS/WASAPI output) introduces ~60–110 ms of round-trip latency. While speaking continuously, the delayed cleaned voice from the speakers overlaps with ongoing near-end speech (continuous double-talk), limiting PBFDAF convergence rate and allowing residual vocal energy to re-enter the mic.
2. **Non-Linear Noise Gate Upstream of AEC (`input -> gate -> aec -> output`)** *(note 2026-12-09: the current default chain is again `input -> gate -> aec -> hpf -> speech_gate -> limiter -> comp -> output`, a user decision (entries 20261208-002/003) that is not re-litigated; this hypothesis stays open for the live re-test)*:
   Because `NoiseGateNode` currently sits upstream of `EchoCancellationNode`, gate `ATTACK`/`RELEASE` gain envelopes non-linearly modulate speaker echo before AEC sees it, and speaker echo above threshold can hold or re-trigger the gate open.
3. **Click-to-Audition Solo Bypass**:
   Opening a node settings popup (`Mic Input` or `Noise Gate`) while Monitor is ON switches live monitoring to Solo Audition (`input` or `input -> gate`), bypassing `EchoCancellationNode` until the popup is closed.

#### Workaround
- Use **headphones** whenever live browser monitoring is enabled.
- When using open desktop speakers, keep live **Monitor OFF** and rely on **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`) + A/B Review (`review.html`) to audition the true processed signal without acoustic feedback.
- Keep node popups closed during live speaker monitoring so audition stays on `Master Output`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002B..C` — Implemented)**:
   - Replaced binary shadow freeze with **Valin (2007)** continuous per-bin error-normalized NLMS step, upgraded RES to **WebRTC AEC3** subtractive Wiener filtering, added active-tail non-destructive `BulkDelayEstimator` lock hysteresis + DTD re-lock freeze, and added DTD-gated `ClosedLoopHowlSuppressor` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`).
   - Promoted canonical `input -> aec -> gate -> ... -> output` default topology (`Schema V3`), tightened HTTP monitor streaming (`512 -> 256` frames, `2 ms` poll) and `MonitorRingProcessor` (`1536/6144/2048 -> 768/3072/1024`), and added `keepAecOnMonitor` Solo-Audition AEC Guard in `design/mockup/mockup.js`.
2. **Milestone 11.2 (Step 1 Live `-6.0 dB` Verified → Steps 2–4 Targeting `0.0 dB` & `+10.0 dB`)**:
   - Step 1 (`511dcb8`) stabilized loopback timing (`event_driven=True`, QPC DLL/PI, Smith-Gossett ASRC), enabling clean live echo cancellation at `-6.0 dB` `MicInputNode` trim.
   - Steps 2–3 target unity `0.0 dB` input trim live on speakers, with `+10.0 dB` tracked as our future high-gain stretch target.

---

### `KD-003` — `AudioPipelineService.reset_all_nodes()` Does Not Reset Audition Shadow Clones

- **Status**: `Resolved (M11.2 Step 4)`
- **Severity**: `Low`
- **Component**: `AudioPipelineService` (`src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`)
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
- **Component**: `AudioNode` parameter setters called from `GraphController.update_node` / `SettingsRuntimeHydrator.hydrate_runtime` against live nodes; `SafetyLimiter` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`), `SlidingWindowMin` (`src/dsp_math/sliding_window_min/sliding_window_min.py`), `PbfdafEchoCanceller` (`src/dsp_nodes/aec/pbfdaf_echo_canceller/pbfdaf_echo_canceller.py`), `AudioEngineService._dsp_worker_loop` (`src/audio/audio_engine_service/audio_engine_service.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), found by stress-probing the live HTTP API while audio flowed

#### Observed Behavior
- Dragging (or PUTting with `preview: true`) the limiter `lookahead`, `holdMs`, or `reactionMode`, or the AEC `tailMs`, while audio is flowing raised `ValueError: could not broadcast input array ...` inside the DSP worker thread within roughly `10–90` requests. The worker had no `try/except`, so the thread ended and audio stopped permanently while the engine status stayed `RUNNING`.
- Compressor and Noise Gate parameters, and the other limiter parameters, were exercised the same way and did not fail.

#### Technical Root-Cause Hypotheses
- Setters executed on the HTTP thread resize window and partition arrays (`SlidingWindowMin.configure`, AEC partition buffers) while `process()` on the worker thread was mid-block, so array shapes diverged between two statements of the same block.

#### Resolution
- **Fixed in Part 3a**: node mutations now run through an `INodeCommandExecutor` (`src/audio/i_node_command_executor/i_node_command_executor.py`). `WorkerCommandExecutor` hands each command to the DSP worker over a `queue.SimpleQueue`; the worker drains it before every block and on idle iterations, so live DSP state has a single writer and no lock is taken on the worker. `GraphController.update_node` (including rollback), `SettingsRuntimeHydrator.hydrate_runtime`, and the `PUT /api/global` mode/device propagation use it; stopped engines run commands inline.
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
- **Failing-node containment (finding 10)**: `AudioNode.process` contains node exceptions (limiter falls back to a hard clamp at full scale, others pass through), a per-node circuit breaker trips after `8` consecutive failures, and `GET /api/state` keeps `dsp_errors` and adds `dsp_health`. Before this a deterministic node fault dropped about `950` blocks per second while the engine reported `RUNNING`. `tests/test_dsp_core/test_node_fault_containment.py`, `tests/test_audio/test_engine_fault_containment.py`, `tests/test_api/test_dsp_health_api.py`. The `dsp_health` display shipped in M12 Task 12-002B Part B (`8433e63`, `PanelComp`/`PanelLimiter` health UI); this residual is closed.
- **Residuals closed by Task 12-003 (2026-12-12)** ([`docs/plans/m12_003_kd004_residual_plan.md`](./docs/plans/m12_003_kd004_residual_plan.md)):
  - **Batch pre-validation (residual 1, fixed)**: root cause was that the base `AudioNode.m_validate_parameter` accepts every key, so nodes without an override got no pre-validation. `NoiseGateNode` and `EchoCancellationNode` now pre-validate through side-effect-free `Gate_Parse_Param` / `Aec_Parse_Param`, which their setters reuse. The new contract test also caught `MicInputNode` and `VirtualOutputNode` (no pre-validation either); they now pre-validate through new `GainStage.m_validate_gain_db` / `m_validate_smooth_ms` and `CeilingCap.m_validate_cap_db`. A rejected batch now applies nothing, bumps no version and resets nothing, with no snapshot restore needed. Standing gate for every implemented node: `tests/test_dsp/test_parameter_batch_atomicity_contract.py` (a new node without a contract row fails).
  - **Limiter `reactionMode` echo heuristic (residual 2, accepted)**: kept as a documented limitation (user decision 2026-12-10): a mode change carrying timing identical to the current timing is treated as an echo.
  - **Engine paths (residual 3, audited, no change)**: `AudioEngineService.m_reconfigure` stops and joins the worker under the lifecycle `RLock` before reallocating buffers and calls `LoopbackReferenceService.m_update_sample_rate` only while the worker is stopped. Loopback arming/retargeting runs under the loopback `RLock` while the worker pulls lock-free; the window is one in-flight block whose pull helpers are exception-contained. Gate calibration starts on the worker via the executor; `m_consume_calibration_result` reads and clears one tuple reference on the HTTP thread, which can only lose a result if a second calibration completes in between (impossible: each lasts at least `500 ms` and starts through the executor). Probes found no failure: `tests/test_api/test_live_engine_reconfigure_race_api.py` (8 reconfigure + loopback toggle + calibration cycles over HTTP under live audio, `0` DSP errors, worker alive) and `tests/test_audio/test_loopback_rearm_race.py` (retarget/disarm/rate change against a lock-free paced-tone pull; also traps exceptions the service would contain: none, all samples finite and in range). Exploratory run: about `2.9 M` lock-free reads against 45 full retarget/rate cycles, no hidden exception.
  - **Reads on HTTP threads (residual 4, accepted)**: `get_node` copies the parameter dict with `dict(...)` (a single C-level copy under the GIL) and telemetry is read from snapshots, so reads stay on HTTP threads (plan D2).
- **M12 code review follow-ups (fixed 2026-12-13)**:
  - **Inline commands vs. engine lifecycle (residual 3 reopened, fixed)**: with no worker attached, `WorkerCommandExecutor.m_execute` ran commands inline on any HTTP thread with no lock, while `m_start` reset every node (`Audio_Reset_Engine_Buffers` → `m_update_sample_rate`) on the lifecycle thread and `m_attach_worker` did not wait for running inline commands. A `PUT /api/nodes/aec {tailMs}` during a reconfigure could reallocate AEC partitions while they were being reset. Inline commands now run under one re-entrant inline lock; `m_attach_worker`, the detach drain and the new `m_run_exclusive` (used for buffer/node-rate reallocation) take the same lock. Lock order: engine lifecycle lock → inline lock; commands never take the lifecycle lock. Test: `tests/test_audio/test_command_executor_lifecycle_lock.py`.
  - **Swallowed output-stage failures (fixed)**: `SafetyLimiter`, `GainStage` and `CeilingCap` catch their own exceptions and return `False`, which `PeakLimiterNode`, `VirtualOutputNode`, `MicInputNode` and `PassthroughAudioNode` ignored, so a failing safety stage passed unlimited audio with healthy DSP health. The nodes now raise on `False`, so the block is contained, counted and (limiter) hard-clamped. Test: `tests/test_dsp_core/test_limiter_fail_safe.py`.
  - **Saved settings with one bad value (fixed)**: hydration ignored the batch result, so one invalid saved value silently dropped the node's whole config (params, enabled, mode) while reporting success. `PUT /api/settings` now validates every node's parameters and answers `400` before saving; startup and import hydration drop only the invalid keys, apply the rest and warn (`MSG_SAVED_PARAMS_REJECTED`). Test: `tests/test_api/test_settings_param_validation_api.py`.
  - **Breaker never closed for AEC / mic input / virtual output (fixed)**: their `m_reset` overrides skipped `super().m_reset()`. Disabled nodes are no longer reported as bypassed or failing, and faults of the audition clones feeding the monitor are reported as `<node id> (audition)`. Test: `tests/test_dsp_core/test_fault_health_scope.py`.

---

### `KD-005` — Live Limiter `lookahead`/`holdMs`/`reactionMode` Change Lets Peaks Through the Ceiling

- **Status**: `Resolved (M12 Task 12-002B Part 3b)`; live hardware re-test deferred to `BACKLOG.md` (MANUAL_TESTING_PLAN.md Test Case 26 part D, M12 finished 2026-12-13)
- **Severity**: `High` (output reached `+4.7 .. +6.2 dBTP` against a `-1.0 dBTP` ceiling, i.e. above digital full scale)
- **Component**: `SafetyLimiter._reconfigure_windows` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`), `PeakLimiterNode` (`src/dsp_nodes/limiter/peak_limiter_node/peak_limiter_node.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), measured single-threaded with no race

#### Observed Behavior
- With a continuous `+9.5 dBFS` tone, changing `lookahead` (`1.5 -> 3.0 ms` or `1.5 -> 0.5 ms`) or `reactionMode` (`fast -> smooth`) mid-stream raised the output true peak to `+4.74` / `+6.20` / `+4.74 dBTP` (ceiling `-1.0`). `holdMs`, `truePeak`, `release`, and `ceiling` changes did not overshoot in the same test.

#### Technical Root-Cause Hypotheses
- `_reconfigure_windows` clears the sliding-minimum and box-smoother history, but the delay line still holds loud audio that the new windows never analyzed, so those samples emerge unlimited.
- A plain reset-and-resume fix is also insufficient: the abrupt cut from full-scale audio to silence rings in the `4x` true-peak filter and measured `-0.85 dBTP` (`180 Hz`) and `-0.40 dBTP` (`11 kHz`) against the `-1.00` ceiling. A fade-in alone gave no improvement; a `>= 0.5 ms` fade-out before the reset plus a fade-in after it held every swept case at `-1.00 dBTP`.

#### Resolution
- **Fixed in Part 3b**: `SafetyLimiter` now *stages* a window-geometry change (`lookahead`, `holdMs`, `truePeak`, and therefore the `reactionMode` preset that sets all three) and applies it as a transition driven by the new `GeometryFadeSequencer` (`src/dsp_output_controls/geometry_fade_sequencer/geometry_fade_sequencer.py`, phases in `src/dsp_output_controls/enums.py`): a `1.0 ms` linear output fade-out (research minimum `0.5 ms`; `LevelStageConstants.LIMITER_GEOMETRY_FADE_MS` / `LIMITER_MIN_GEOMETRY_FADE_MS`), the window, delay-line, release and true-peak rebuild at the exact null (`_apply_staged_geometry`), a silent hold for the new latency while the emptied delay line refills, and a `1.0 ms` fade-in on the re-emerging audio.
- Setters still report the requested value immediately, while `get_latency_samples()` and the active true-peak detector (`get_active_true_peak()`) stay on the old alignment until the null, so no block is ever processed with mismatched windows and delay. Node mutations already arrive on the DSP worker single-writer path (`WorkerCommandExecutor` drains its queue before every block), so the transition is armed between blocks and runs sample-exact inside `process_inplace`; the ramp tables are built in `configure`, so nothing is allocated per block.
- A request whose derived geometry is unchanged (the GUI's full-state echo, or `holdMs` inside the true-peak floor) never arms a transition, so steady-state processing is untouched: the pre-fix output vectors reproduce byte-for-byte.
- The refill hold goes beyond the researched fade pair: a restore ramp spent on the silent refill left the first re-emerging sample at full gain, which measured `27x` the tone's own sample-to-sample step at `180 Hz` (an audible click). With the hold the largest step across the whole transition is `0.73x` the pre-change maximum.
- Measured after the fix (`+9.5 dBFS` tone, `-1.0 dBTP` ceiling, independent `4x` probe): `lookahead 1.5 -> 3.0 ms`, `1.5 -> 0.5 ms` and `reactionMode fast -> smooth` at `180 Hz`, `3 kHz`, and `11 kHz` all hold `-1.00 dBTP` (this worktree's pre-fix reproduction measured `+4.71 .. +9.73 dBTP`). A `60`-case sweep (`5` frequencies x `3` target lookaheads x `4` change instants) has a worst case of `-0.996 dBTP` at `11 kHz`, where the restore ramp's own modulation adds `0.004 dB`. `8 / 44.1 / 96 / 192 kHz`, block sizes `32 .. 1024` (bit-identical outputs across block sizes), and back-to-back changes `0 .. 96` samples apart all hold `-1.00 dBTP`.
- Verified by `tests/test_dsp_output_controls/test_geometry_fade.py` (`12` ramp shape, phase order, re-arm continuity, overrun and configuration cases), `tests/test_dsp_output_controls/test_safety_limiter.py::TestSafetyLimiterLiveGeometry` (`9` cases: ceiling across live `lookahead`/`holdMs`/mode-timing changes, staging and latency hand-over, no-op changes never ducking, sample-exact block-size invariance, `truePeak` staging, `reset()` applying staged geometry, and the recorded pre-fix steady-state vector), and `tests/test_dsp/test_limiter.py::test_live_reaction_mode_change_holds_the_ceiling` / `::test_live_lookahead_change_holds_the_ceiling`. Full suite `457 / 457`.

---

### `KD-006` — Monitor Output Target Selection Is Ignored; Live Monitor Always Plays on the OS Default Device

- **Status**: `Fixed (Task 6-004, 2026-12-08); verified live by the user 2026-12-12 (MANUAL_TESTING_PLAN.md Test Case 19)`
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

### `KD-007` — `POST /api/devices/refresh` Stops the Microphone Stream Without Telling the Engine

- **Status**: `Open — deferred` (user, 2026-12-09: "note it and skip"; found by code review during the Task 21-002A verification; live reproduction pending; the webapp does not call the endpoint)
- **Severity**: `Medium` (the engine would keep reporting running while no audio flows; only scripts or tools that call the endpoint can trigger it)
- **Component**: `SoundDeviceBackendProvider.m_refresh_backend` (`src/audio/sound_device_backend_provider/`), `DeviceController.m_refresh_devices`, `AudioEngineService`
- **Reported During**: Task 21-002A verification (plan `docs/plans/m21_virtual_input_output_plan.md` §12)

#### Observed Behavior
- After `POST /api/devices/refresh` the device list is re-scanned, but the engine's microphone input stream has been freed by PortAudio. The engine state does not change.

#### Technical Root-Cause Hypotheses
1. `m_refresh_backend` calls `sd._terminate()` / `sd._initialize()` to re-enumerate devices. `Pa_Terminate` closes every open PortAudio stream, including the engine's input stream.
2. Task 21-002A closes and re-opens the output sinks around the refresh (`before_refresh` / `after_refresh`), but nothing does the same for the input stream.

#### Workaround
- Stop and start the engine after a device refresh, or restart the server to pick up newly connected devices.

#### Planned Resolution Path
- Stop the engine's input stream before the re-scan and restart it afterwards (an engine hook like the output-routing one), or refuse the refresh while the engine runs. Then the webapp can call refresh, so newly connected devices and ↻ Reconnect work without a server restart.

---

### `KD-008` — Low-Rate (8/16 kHz) Microphones: Output Sink Start-Up Excursion and Extra Latency With Long Blocks

- **Status**: `Deferred until Phase 5 is complete` (user, 2026-12-09). Mitigated 2026-12-09: the chunked push removed the constant dropouts (plan m21 §12 V1, T-HOS-07).
- **Severity**: `Low` (no dropouts in simulation; brief pitch drift after start, a few ms of extra latency, not yet checked on hardware)
- **Component**: `HardwareOutputStreamService` (`src/audio/hardware_output_stream_service/`), `FillLevelDriftController` (`src/dsp_math/fill_level_drift_controller/`), `MasterOutputConstants.TARGET_FILL_MS`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- A 16 kHz or 8 kHz mic is upsampled to the engine rate, so 384–1536 samples reach the output sink per engine block. In simulation, 768–1536-sample blocks start with a 1.5–5k ppm drift excursion that settles in 10–20 s. With 384-sample blocks, the live run started at −3000 ppm and settled within 10 s.
- The loop holds the pre-push fill at 20 ms, so the average latency grows by about half a block (up to +16 ms with 1536-sample blocks).
- No live test with a real Bluetooth Hands-Free or other low-rate mic yet.

#### Technical Root-Cause Hypotheses
1. Priming cannot know the producer phase, so the loop starts up to half a block off target and the 0.25 Hz acquisition bandwidth turns that into an integrator excursion.
2. The 20 ms target does not scale with the block length.

#### Workaround
- Use a 48 kHz / 44.1 kHz mic, or a 64/128-sample buffer with a 16 kHz mic.

#### Planned Resolution Path
- After Phase 5: live test with Bluetooth HFP mics (Test Case 20 step 10), scale the priming level and target with the push length, and re-measure once `KD-010` lands.

---

### `KD-009` — Output Sink Start-Up and Stall Transients (Drift Excursion, Slow Settling, ~15 ms Stall Tolerance)

- **Status**: `Deferred until Phase 5 is complete` (user, 2026-12-09). Mitigated 2026-12-09 by the `loopback_clock_sync.md` §4 guards (plan m21 §12 V7, T-HOS-09 – T-HOS-12).
- **Severity**: `Low` (no audible artefacts measured; slight pitch drift for seconds after a start or a hiccup, and a short dropout after a long DSP stall)
- **Component**: `FillLevelDriftController`, `HardwareOutputStreamService`, `MasterOutputConstants.TARGET_FILL_MS`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- Live (WASAPI shared, Steam Streaming Speakers → Steam Streaming Microphone): the start-up drift excursion is −850 ppm with 128-sample pushes and −3000 ppm with 384-sample pushes, settling within ~10 s.
- Simulation: a 150 ms device stall winds the integrator by ~350 ppm, which decays over ~10 s.
- With the 20 ms target, a DSP-worker stall longer than ~15 ms (GIL, scheduling) causes a 10–20 ms dropout that recovers in one device period.

#### Technical Root-Cause Hypotheses
1. The 0.25 Hz acquisition bandwidth turns any priming offset into an integrator excursion that the 0.05 Hz loop then unwinds slowly.
2. The integrator keeps integrating while the device is stalled (no conditional integration).
3. The 20 ms target (plan decision A5) leaves ~15 ms of stall tolerance; more costs latency.

#### Workaround
- None needed for speech. Avoid heavy CPU load on the server while streaming.

#### Planned Resolution Path
- After Phase 5: P-only acquisition or conditional integration, a target calibrated per device period and push length, and a latency/tolerance decision on the 20 ms target. Re-measure once `KD-010` lands.

---

### `KD-010` — Output Fill Loop Aliases the Device Period When Mic and Device Periods Match (Thinner Safety Margin)

- **Status**: `Resolved 2026-12-09 (simulation-verified; live confirmation in manual Test Case 20 pending)`. Fix: plan `docs/plans/m21_output_fill_estimator_plan.md`, research `docs/dsp_research/output_fill_estimator.md`.
- **Severity**: `Medium` (no dropouts in simulation, but the minimum post-read margin can fall to ~5 ms)
- **Component**: `FillLevelDriftController` (`src/dsp_math/fill_level_drift_controller/`), `HardwareOutputStreamService.m_push_block` / `m_audio_callback`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- On WASAPI the mic and the output device usually both run 10 ms periods. The loop samples the ring fill at push time, so the device's read sawtooth aliases into its error signal. As the clocks slip, the measured fill drifts with a beat period of about N/(skew·fs) (50 s at 200 ppm), and the loop tracks the alias.
- Simulation: the drift estimate is off by up to the true skew, the fill swings by up to half a device period, and the minimum post-read margin is 5–16 ms, with no xruns.

#### Technical Root-Cause Hypotheses
1. `FillLevelDriftController` smooths `ring.m_available_read()` sampled at push time (EMA 0.2 s) instead of the timestamped sawtooth-free estimate the research prescribes (`docs/dsp_research/loopback_clock_sync.md` §3.4, Adriaensen 2012).

#### Workaround
- None needed; the margin stays positive in simulation.

#### Planned Resolution Path
- Done: `ConsumerPhaseFillEstimator` (est = fill + (0.5 − φ)·N from the timestamp of the last device read, published under a seqlock) feeds the PI loop. Simulation: worst drift error 4–7 ppm (was up to 1453), minimum post-read margin ≥ 10.3 ms (was 5.2), 0 xruns at 0/±50/±200/±500 ppm. Tests T-CPF-01 – 03, T-HOS-13.

---

### `KD-011` — No Refresh Button Next to the Output Device List

- **Status**: `Open` (user, 2026-12-10)
- **Severity**: `Low`
- **Component**: Webapp output device list (`frontend/webapp`), `POST /api/devices/refresh` (see `KD-007`)
- **Reported During**: Test environment session (2026-12-10)

#### Observed Behavior
- The output device list has no refresh control. A device connected after page load (for example a virtual cable) does not appear until the page or server is restarted.

#### Technical Root-Cause Hypotheses
1. The webapp never calls `POST /api/devices/refresh`, and the endpoint is unsafe while the engine runs (`KD-007`).

#### Workaround
- Reload the page, or restart the server, after connecting a device.

#### Planned Resolution Path
- Add a refresh button next to the output device list that re-fetches the devices. Resolve `KD-007` first, or have the button refuse or stop the engine safely, since the re-scan frees the input stream.

---

### `KD-012` — Install Fails on Clean Python 3.12+ (`deepfilternet`); Silero VAD Unavailable on Python 3.15 (`onnxruntime`)

- **Status**: `Open` (user, 2026-12-10: "good enough for now", fix later)
- **Severity**: `Medium`
- **Component**: `requirements.txt`, `pyproject.toml` (`requires-python`, dependencies, ruff/mypy/black targets), `Dockerfile` (`rust-wheels` stage), CI matrices (`.github/workflows/tests.yml`, `.gitlab-ci.yml`), `src/dsp_nodes/speech_gate/vad_runner_factory/`
- **Reported During**: Python version support research, scratch venvs 3.12.16 / 3.13.18 / 3.14.10 / 3.15.2, wheel-only installs (2026-12-10)
- **Target support range**: Python 3.12.0 to 3.14.x required; 3.15.x preferred.

#### Observed Behavior
- `pip install -r requirements.txt` fails without a Rust toolchain on **every** supported Python version: `deepfilternet 0.5.6` needs `DeepFilterLib 0.5.6` (last release 2023-08), which ships Windows wheels only for cp38 to cp311. It also pins `numpy<2.0` and `packaging<24`, which conflict with the numpy 2.x stack.
- On Python 3.15, `onnxruntime` (1.32.0, latest) has no `cp315` wheel, so it cannot be installed. `VadRunnerFactory.s_CreateWithFallback` then silently uses `HeuristicVadRunner` instead of Silero (verified: 3.12.10 / 3.14.10 load Silero, 3.15.2 falls back to heuristic). Only the node card shows the active detector.
- Everything else works: the test suite passes on 3.13 (742 passed, 6 skipped), 3.14 (742 passed, 6 skipped) and 3.15 (736 passed, 12 skipped: Silero tests skip without `onnxruntime`); ruff, pyrefly and the docs drift check are clean on 3.15. All other runtime, dev and training packages have 3.15 wheels.
- `pyproject.toml` still declares `requires-python = ">=3.10"`, but numpy 2.5 and scipy 1.18 need 3.12 or newer.

#### Technical Root-Cause Hypotheses
1. `deepfilternet` upstream is unmaintained and is not imported anywhere in `src/`; it is a dead dependency.
2. Microsoft has not published ONNX Runtime wheels for CPython 3.15 yet (neither PyPI nor the nightly feed).

#### Workaround
- Use Python 3.12 to 3.14 and install `requirements.txt` without `deepfilternet` (as the Dockerfile and `requirements-ci.txt` already do).

#### Planned Resolution Path
1. Remove `deepfilternet` from `requirements.txt` and `pyproject.toml`, and drop the Dockerfile `rust-wheels` stage (reverses the 2026-12-08 "keep deepfilternet, build in Docker" decision; needs user sign-off). Future AI denoise: run a DeepFilterNet3 ONNX export through `onnxruntime`.
2. Set `requires-python` to `>=3.12`, ruff target `py312`, mypy `3.12`, black targets `py312`-`py314`; add 3.13 and 3.14 to both CI matrices.
3. Python 3.15, pending a user decision: either block it (`<3.15` + installer message) or allow it with `onnxruntime; python_version < "3.15"` and a startup/UI warning that Silero is unavailable. Close this item once ONNX Runtime ships `cp315` wheels and Silero loads on 3.15.

---

### `KD-013` — Unhandled `WinError 10053`/`10054` Tracebacks & Unbounded Keep-Alive Threads on Browser Disconnect

- **Status**: `Resolved (2026-12-10)`
- **Severity**: `Low` (stderr noise and lingering idle worker threads; server process stayed up and continued serving new connections)
- **Component**: `ResonantHttpRequestHandler` (`src/api/resonant_http_request_handler/resonant_http_request_handler.py`), `HttpControlServerService` (`src/api/http_control_server_service/http_control_server_service.py`), `HttpServerConstants` (`src/api/http_server_constants/http_server_constants.py`)
- **Reported During**: Workbench PC live run (`main.py -w 8765 -hl --test-env`, Windows + Zen Browser, 2026-12-10)

#### Observed Behavior
- Closing the browser window while tabs were connected to `http://127.0.0.1:8765` printed unhandled `ConnectionAbortedError: [WinError 10053]` and `ConnectionResetError: [WinError 10054]` tracebacks to `stderr` from `socketserver.py` → `http/server.py` (`BaseHTTPRequestHandler.handle` → `handle_one_request` → `rfile.readline(65537)`).
- Idle HTTP/1.1 keep-alive connections also held `ThreadingHTTPServer` worker threads blocked indefinitely because no socket timeout was set.
- `do_*` and `m_send_bytes_response` error handlers caught exceptions without setting `self.close_connection = True`, risking HTTP/1.1 keep-alive reuse of a broken/partially-written socket.

#### Technical Root-Cause Hypotheses
1. `ResonantHttpRequestHandler` sets `protocol_version = "HTTP/1.1"`, so `BaseHTTPRequestHandler` leaves `close_connection = False` and loops in `handle()` waiting on `rfile.readline(65537)` with `timeout = None`.
2. When a browser window closes abruptly, it tears down open loopback keep-alive sockets with TCP RST/abort (`WinError 10054`/`10053`). Stdlib `BaseHTTPRequestHandler.handle_one_request()` only catches `TimeoutError`, so `ConnectionError` propagates to `socketserver.BaseServer.handle_error()`.

#### Resolution
- Added `HttpServerConstants.KEEP_ALIVE_TIMEOUT_SECONDS = 15.0` and bound `timeout` (`ClassVar[float | None]`) on `ResonantHttpRequestHandler` and via `HttpControlServerService(keep_alive_timeout_s=...)` so idle keep-alive sockets close cleanly instead of parking threads indefinitely.
- Overrode `ResonantHttpRequestHandler.handle_one_request()` (added `"handle_one_request"` to `StandardsConfig.EXEMPT_STDLIB_OVERRIDES`) to catch `(BrokenPipeError, ConnectionAbortedError, ConnectionResetError, TimeoutError)` and set `self.close_connection = True` silently.
- Set `self.close_connection = True` on exception paths in `do_GET`, `do_POST`, `do_PUT`, `do_DELETE`, `do_HEAD`, `do_OPTIONS`, and `m_send_bytes_response`, and added `Cache-Control: no-cache, no-store, must-revalidate` to `do_HEAD`.
- Verified by regression tests in `tests/test_api/test_server.py` (`test_abrupt_keep_alive_disconnect_emits_no_stderr_traceback`, `test_idle_keep_alive_connection_times_out_cleanly`, `test_handler_disconnect_and_write_failure_close_connection`, and `HEAD` no-store check).

### `KD-014` — Wildcard `Access-Control-Allow-Origin: *` on REST, Monitor PCM and Static Responses

- **Status**: `Open` (found while building M04 Task 4-001; the new telemetry stream and `/api/debug/*` are same-origin only and guarded by `HostOriginGuard`, the older routes were left unchanged on purpose)
- **Severity**: `Low` (loopback bind by default; matters when a browser page from another origin or a DNS-rebinding host talks to `127.0.0.1:8765`)
- **Component**: `ResonantHttpRequestHandler` (`m_send_json_response`, `m_send_bytes_response`, `do_OPTIONS`, `__m_stream_browser_monitor_pcm`, recording WAV delivery)
- **Reported During**: M04 plan review, 2026-12-10 (`docs/plans/m04_telemetry_stream_plan.md` decision D7)

#### Observed Behavior
- Every REST JSON response, the static assets, the PCM monitor stream and the recording downloads send `Access-Control-Allow-Origin: *`, and `do_OPTIONS` answers pre-flights for any origin. Any web page open in the user's browser can therefore read state or control the pipeline through `fetch()` while the app runs.

#### Planned Direction
- Apply `HostOriginGuard` (already built in M04) to the remaining `/api/*` and stream routes and drop the wildcard header, keeping a configurable allow-list only if a legitimate cross-origin client appears. Needs a regression test that the Vue webapp, the docs deck dev server and the Docker port mapping still work.

### `KD-015` — Electrical-Wiring-Like Static and Crackle on Workbench Mic Input (`in_ring` Overruns at 128-Sample Blocks)

- **Status**: `Fix Implemented (2026-12-12)`. Live re-test on the workbench PC is still pending: run Test Case 5 at `512`, then `1024` or `2048` if needed.
- **Severity**: `High` (about 29% of mic audio was dropped before recording or audition, so every take was unusable on the affected PC)
- **Component**: `BufferSizePreset` (`src/audio/enums.py`), `AudioEngineService` input ring (`src/audio/audio_engine_service/`), `DeviceDiscoveryService` / `AudioDeviceInfo` (`src/audio/`), `EngineControlController` (`src/api/engine_control_controller/`), `SettingsRuntimeHydrator` (`src/config/settings_runtime_hydrator/`), `GlobalSettingsModal.vue` (`frontend/webapp/src/components/`)
- **Reported During**: Workbench PC live run (HyperX QuadCast, Windows 11, Ryzen 5 4600G, Python 3.11.9, `origin/main` `0d93de4`, 2026-12-10)

#### Observed Behavior
- The mic sounded clean in Teams and in the Windows "Listen to this device" test. In ResonantAudio it had a harsh hum or buzz, like faulty wiring, plus rhythmic crackle and choppy speech.
- Telemetry at `buffer_size = 128` (deadline `2666.67 us`): median DSP time `3172 us`, p95 `5580 us`, **78%** of blocks over the deadline, and about **110 `in_ring` overruns per second**.
- `raw.wav` showed 303 step discontinuities exactly at `idx % 128 == 127`.

#### Root Cause
- The Python DSP chain has a fixed cost per block, so at 128 samples it cannot keep up on this CPU. The input ring overflows and drops about 224 samples from each 10 ms WASAPI burst.
- Each drop cuts out the zero crossing of the quiet 50 Hz room floor (`-46.6 dBFS`) and splices `+0.007` directly onto `-0.007`. This turns an inaudible smooth hum into a square-wave buzz with strong broadband harmonics.
- The UI only offered `64`, `128` and `256` samples, so the user could not pick a block size the CPU could sustain.

#### Resolution
- `BufferSizePreset` now covers all 8 powers of two from `64` to `8192`. The webapp shows them on an 8-step slider (`#cfg-buffer`) with a per-value *Choose when / Avoid when* card.
- Rings now scale with block size so that large blocks cannot overrun or deadlock: `in_ring = max(4096, 4 × block)`, hardware output `32768` at `8192`, browser monitor `32768`, loopback `65536`, and `MonitorRingWorklet` `65536`.
- When the input device changes, the app applies that microphone's recommended buffer size, taken from its PortAudio input latency via `BufferSizePreset.s_ForLatency` (a 10 ms WASAPI mic gets `512`). This happens on `PUT /api/global` without an explicit `buffer`, in the Settings and Mic Input pickers, and on a fresh install. A manual choice always takes precedence afterwards.
- Tests: `tests/test_audio/test_buffer_size_presets.py` and `tests/integration/test_buffer_size_auto_match_integration.py`. The integration test runs the full default chain at `512` and `8192` and checks for zero overruns.
- **Landing note**: the fix was first committed on 2026-12-10 as `e85f58f` on the local worktree branch `feat/buffer-size-slider`. It was never merged or pushed, so the workbench PC still had only the 3 old options after pulling. On 2026-12-12 the commit was rebased onto `main` with regenerated deck data and webapp build, and then pushed.

### `KD-016` — Speech Gate Silently Runs the Loudness Heuristic When the Silero Model Is Missing

- **Status**: `In Progress`. Setup is now automated by `setup.ps1` / `setup.sh`, and `run.ps1` / `run.sh` run setup by themselves on first start (2026-12-12). The UI still does not show that the gate fell back to the heuristic.
- **Severity**: `Medium` (the speech gate does not do its job: keyboard clicks, snaps and other transients pass as speech)
- **Component**: `ModelAssetLocator` / `OnnxSessionHost` / `HeuristicVadRunner` (`src/dsp_nodes/speech_gate/`), setup documentation, speech-gate advanced settings in the webapp
- **Reported During**: Workbench PC (Python 3.11.9) after the KD-015 fix, 2026-12-12; the same symptom on the development PC on 2026-12-08 (agent memory entry 008)

#### Observed Behavior
- Advanced settings showed Silero VAD as the backend, but keyboard clicks, finger snaps and other loud sounds opened the gate as speech.
- The workbench telemetry (`worklab_diag.json`) reported `vad_backend: "heuristic"` and `model_loaded: false`.

#### Root Cause
- The Silero weights are git-ignored and must not be redistributed (M13 Q2). They are downloaded only by `tools/model_fetcher`, and the README listed that step as *optional*.
- When the model is missing, the gate falls back to a level heuristic that cannot tell a loud transient from speech. Nothing in the UI shows that the fallback is active.

#### Resolution / Planned Direction
- Done: `setup.ps1` / `setup.sh` download and verify the model and check that onnxruntime opens it. `run.ps1` / `run.sh` run setup by themselves when the model or the venv is missing, or the requirements changed. `run.ps1 status` reports the active speech-gate backend.
- Follow-up (2026-12-12): on the workbench, `setup.ps1` stopped at the final check with only `Traceback (most recent call last):`. Windows PowerShell 5.1 turns the first stderr line of a native command into a terminating error when `2>&1` is used under `ErrorActionPreference=Stop`, so the rest of the message was lost. Setup now captures native output with a temporary `Continue` and prints the whole traceback.
- The likely root cause on that PC is a missing Microsoft Visual C++ runtime. onnxruntime needs `msvcp140.dll`, which Python does not ship, so the import fails with `DLL load failed while importing onnxruntime_pybind11_state`. Setup now checks for the runtime DLLs and installs `Microsoft.VCRedist.2015+.x64` with `winget` when they are missing or when that error appears, then runs the check again. To be confirmed on the workbench.
- Open: show a visible warning on the speech-gate node and in its advanced settings when `vad_backend` is `heuristic` while Silero was requested. This needs a planned GUI change.

---

### `KD-017` — Backend Does Not Recover When the Microphone Is Unplugged and Plugged Back In

- **Status**: `Fixed` (2026-12-12). Manual hardware test (Test Case 25) deferred to [`BACKLOG.md`](./BACKLOG.md).
- **Severity**: `High` (all processing stops until the app is restarted)
- **Component**: `AudioEngineService` input stream (`src/audio/audio_engine_service/`), `SoundDeviceManagedStream`, `DeviceDiscoveryService` (PortAudio device list), `OutputReconnectSupervisor` (reconnect thread, output side only)
- **Reported During**: User report, 2026-12-12

#### Observed Behavior
- Unplugging the microphone and plugging it back in does not bring the audio back. The engine keeps reporting `RUNNING`, but no input arrives, and only restarting the app recovers it.

#### Root Cause
- Nothing watches the input stream. `AudioEngineService` opens the mic once in `m_start()` and never checks it again. The reconnect pass added for the output sinks (`OutputRoutingController.m_retry_failed`) covers only the master and monitor outputs.
- The engine config stores only the PortAudio **device index**. After a replug, PortAudio's device list is stale until it is re-initialised (`m_scan_devices(force_refresh=True)`), and the index can change, so reopening the same index would not find the mic either.

#### Resolution / Planned Direction
- Watch the input: a stream that reads inactive, or delivers no callbacks for a timeout, counts as lost. The engine status should report that the mic is lost instead of `RUNNING`.
- On the existing reconnect thread: refresh the device list (closing and reopening the output sinks the way `m_run_refresh` already does), find the saved mic **by name**, and restart the engine on its new index. Back off while the mic is absent.
- Surface the state in `/api/health`, telemetry and a UI toast.

#### Fix (2026-12-12)
- New engine status `AudioEngineStatus.INPUT_LOST`; `AudioEngineService.m_stop(end_status)` ends in it, and `m_reconfigure` also restarts an engine whose mic was lost.
- `InputReconnectPass` (`src/api/input_reconnect_pass/`) runs on its own `OutputReconnectSupervisor` thread (`input-reconnect`, every 2 s, backing off to 30 s while attempts continue). While the engine runs, two passes in a row without a new processed block mean the stream died: the engine stops with `INPUT_LOST` and the mic's name is kept. While lost, each pass re-initialises PortAudio through `OutputRoutingController.m_run_refresh` (output sinks closed and reopened around the scan), finds the mic by name and restarts the engine on its new index. A failed reopen goes back to `INPUT_LOST`; a manual Stop or a new mic choice ends the wait.
- `/api/health` and `/api/state` report `engine_status: "INPUT_LOST"`; the webapp shows a toast when the mic is lost and when it is back. The runtime log gets `DEVICE` entries for both.
- Tests: `tests/test_api/test_input_reconnect_pass.py` (healthy mic, stall detection, absent mic, replug on a shifted index, failed reopen, manual stop and shutdown).

---

### `KD-018` — Speech Gate Misjudges Quiet Sounds: Whispers Stay Out, Random Quiet Noise Gets In and Is Made Loud

- **Status**: `In Progress` (Minimum Speech Time bypass fixed 2026-12-14; whispers and false opens on short noises remain)
- **Severity**: `Medium` (whispered and quiet speech is cut, so the compressor's make-up gain and `whisperBoost` cannot lift it; quiet noise that slips through is lifted instead)
- **Component**: `SileroVadRunner`, `SpeechLevelGate`, `SpeechDecisionEngine` (`src/dsp_nodes/speech_gate/`); upstream `NoiseGateNode` (`src/dsp_nodes/gate/noise_gate_node/`); chain order (`speech_gate` sits before `limiter` and `comp`)
- **Reported During**: User report, live use with Silero loaded (`backend: silero_onnx`), 2026-12-13

#### Observed Behavior
- Quiet speech and whispers are not detected as speech, so the speech gate does not open.
- The intended use (whisper into the mic and let the compressor make it louder) does not work: the compressor sits after the speech gate (`input -> gate -> aec -> hpf -> speech_gate -> limiter -> comp -> output`) and never receives the whisper.
- The opposite also happens (user report, same day): now and then the gate opens on a quiet non-speech noise, although it is not speech and should fail the Minimum Speech Time (`onsetMs`). The limiter and compressor then make that quiet noise loud.

#### Expected Behavior (reference setup: streamer in a room that is not silent)
The maintainer's saved chain is the reference setup for a streamer without a quiet room. Before AI denoise and EQ exist, it must:
1. Output whispers, normal speech and yells at the same level.
2. Let no room noise through outside the gated speech windows.
3. Keep room noise limited inside those windows too.

#### Reference Settings Snapshot
`test_env` profile, every node in Basic mode, `48 kHz`, buffer `2048`. Saved `2026-12-13 16:26 UTC`; the speech gate was retuned at `16:38 UTC` (preset `custom`, onset `80 ms`, hangover `300 ms`). Each debug capture's manifest records the exact settings it ran with.

| Node | Preset | Values that matter here |
| :--- | :--- | :--- |
| Mic input | `far` | M-Track Line 1/2, trim `+5 dB` |
| Noise gate | `far_noisy` | open `-35.8 dBFS` / close `-39.8 dBFS` (Peak), sidechain `280-4500 Hz`, floor `-40 dB`, attack `1.8 ms`, hold `60 ms`, release `120 ms`, lookahead `20 ms`, `autoFloorMargin` on |
| Echo cancellation | `dereverb_only` | AEC strength `0`, dereverb `55`, RT60 `500 ms` |
| High-pass | `heavy_desk` | `110 Hz`, `24 dB/oct` |
| Speech gate | `custom` (from `whisper_sensitive`) | Silero, on/off `0.35` / `0.22`, onset `80 ms` (was `40`), hangover `300 ms` (was `450`), min hold `200 ms`, lookahead `200 ms`, smoothing `20 ms`, `minLevelDb -35 dBFS` |
| Limiter | `broadcast_master` | ceiling `-1 dB`, true peak on |
| Compressor | `uniform` | `whisperBoost 7 dB`, `yellTame 70 %`, `targetVol 0`, knee `8 dB` |
| Output | `boost` | gain `+2 dB`, cap `-0.5 dBFS`, to VB-Cable |

#### Technical Root-Cause Hypotheses
Not yet measured on a capture. In the snapshot above, three stages can each keep a whisper out:
1. **Silero misses whispers.** The pinned model is the Silero v6.3 file (upstream commit `446da2a`, 2026-11-26; the code and several docs still call it "v5"), the newest release, so there is no newer Silero to upgrade to. Whispered speech has no voicing (no pitch, noise-like spectrum), and Silero is trained mostly on voiced speech. This was accepted on 2026-12-08 until the in-house CNN (Task 13-002, which plans synthetic whisper augmentation and a whisper acceptance check, T-13002-09).
2. **The speech gate's level condition.** `minLevelDb` is `-35 dBFS` (default `-50`). While the gate is closed, `SpeechLevelGate.m_apply` forces the speech probability to `0.0` below that level, so even a confident Silero hop cannot open the gate. The compressor research puts quiet whisper RMS at `-38` to `-32 dBFS`, so a whisper sits at or under this threshold. The `whisper_sensitive` preset does not change `minLevelDb`.
3. **The noise gate before it.** The noise gate opens at `-35.8 dBFS` peak (closes at `-39.8`). Its sidechain measures only `280-4500 Hz`, which leaves out much of a whisper's energy. `autoFloorMargin` can raise the threshold further. When closed it attenuates by `40 dB`, so a whisper that does not open it reaches the speech gate about `40 dB` quieter, far under `minLevelDb`, whatever the VAD does.
4. **Onset timer.** The open threshold is `0.35`, and `onsetMs` needs the probability above it for that long in a row. Whisper probabilities that hover around the threshold may keep resetting the timer.

A second gap stands behind the gate. Even when a whisper gets through, the compressor's Basic macros cannot bring it up to speech level. The estimate below uses the `DSP_SPECIFICATION.md` §6.1 formulas and the snapshot's compressor settings. It has not been measured.
- Upward compression starts at a fixed `-24 dBFS` and adds at most `whisperBoost` dB (`12` max). A whisper at `-35` to `-40 dBFS` comes out about `9-13 dB` below normal speech (`-18 dBFS` in, about `-17` out). Yells come out within about `3 dB` of speech, so the downward side already meets criterion 1.
- Raising a whisper also raises the room noise under it by the same gain. Only the upward floor (`UPWARD_FLOOR_DB` `-50 dBFS`, no boost below `-60`) keeps quiet room noise from being lifted. Without AI denoise, that floor is what bounds criterion 3.

#### Findings (2026-12-13)
- **Room noise, measured live** (`/api/nodes/*` telemetry, silence): mic input about `-48` to `-50 dBFS` RMS with peaks near `-39 dBFS`. The noise gate's ambient floor estimate is `-47.8 dBFS`, so its open threshold (`-35.8`) sits only about `4 dB` above the room's peaks. The room noise RMS lies inside the compressor's upward band (above `-50 dBFS`), so any room noise that passes the gates is boosted like a whisper.
- **Silero on a louder non-speech stretch, measured live**: input about `-35 dBFS` RMS, noise gate open, speech-gate level `-36` to `-38 dBFS`, Silero probability `0.0`. What the sound was is unknown, so this neither confirms nor rules out hypothesis 1.
- **Confirmed: Minimum Speech Time is bypassed in the live (async) mode.** The live engine runs the VAD on its worker thread (`AudioEngineService` starts it). Each audio block, `SpeechDecisionEngine.m_run` reads only the newest Silero probability but passes the time of every hop finished since the last block (`__m_on_hop(p, hops)` → `fsm.m_step(p, hop_ms * hops)`). With two hops in one block, a single `32 ms` hop counts as `64 ms`, and hops between two block reads are never checked. At buffer `2048` / `48 kHz` every third block carries two hops (`1, 1, 2`). Reproduced with `SpeechGateStateMachine` (onset `40 ms`): one hop whose smoothed probability reaches `0.35` goes to `ACTIVE` in a two-hop block, and to `ONSET_DEBOUNCE` → `SILENT` in a one-hop block. With `smoothMs 20` that takes a raw Silero value of about `0.44` or more in that hop. At onset `80 ms` two such reads are needed, but the hop between them is skipped. The probability smoother also advances only one hop per block. Once open, the gate stays open at least `minHoldMs + hangoverMs` (`500 ms` now), and the `200 ms` lookahead lets the sound before the trigger through as well.
- **Why the noise comes out loud** (estimate, §6.1 formulas): a noise at `-35 dBFS` gets about `+6 dB` upward boost, `+3 dB` make-up and `+2 dB` output gain, about `+11 dB` in total. The compressor cannot tell such noise from a whisper.
- A false open still needs the speech-gate level at or above `minLevelDb` (`-35 dBFS`) at that moment. Short, quiet-sounding noises (clicks, rustles) with peaks above both `-35.8 dBFS` thresholds can meet it.
- **5-minute capture, 2026-12-13 17:39-17:44** (`--dev --telemetry`, taps raw / hpf / speech_gate / output, settings as in the snapshot): 6 openings. Every one began the same way. The noise gate was closed, so the speech gate's input sat near `-85 dBFS`. A short sound then opened the noise gate, the speech-gate input jumped about `60 dB` within one block to `-22` to `-30 dBFS`, and Silero's smoothed value rose to `0.36`-`0.91` for one or two block reads. Four of the six opened at `0.36`-`0.48`, just over the `0.35` threshold. The VAD worker dropped no frames, and its decision latency stayed at `32-33 ms`.
- **Silero is erratic on these sounds.** The same captured audio was replayed through the app's own detector path (`VadInferenceWorker`: resampler, 512-sample framer, Silero) at 16 hop phases, `2 ms` apart:
  - With the noise gate (the real speech-gate input), the highest value near one event ranged from `0.05` to `0.87` depending only on the phase; near another, from `0.14` to `0.84`.
  - Without the noise gate (raw mic through the same high-pass), the same sounds scored `0.5`-`0.98` at most phases.
  
  Silero's recurrent state changes the result too: a replay started 4 s before an event did not match the live value. So whether such a sound opens the gate is close to chance. That matches the report that it never repeats on demand.
- User report: a hiccup, moving the keyboard, putting the phone down and drinking water have each triggered a false open. None of them does it every time.
- Not a cause: Silero's cold-start outputs (`0.49`, `0.32`, `0.23` on room noise for the first three hops after a reset) fall inside the gate's `10`-hop warm-up.

#### Findings (2026-12-14)
- **Offline replay of the two 5-minute captures** (16 hop phases per event, the app's detector path; tool and tables in the KD-018 research dossier):

  | Variant | Window 1: opens per 16 phases, events 1-6 | Window 2 (no live opens): mean opens per pass |
  | :--- | :--- | :--- |
  | Live code, onset `80 ms` | 11, 9, 15, 16, 3, 9 | 2.69 |
  | Per-hop fix, onset `80 ms` | 10, 9, 14, 16, 3, 9 | 2.75 |
  | Per-hop fix, onset `128 ms` | 9, 3, 13, 16, 3, 8 | 2.44 |
  | Per-hop fix, onset `160 ms` | 6, 0, 13, 16, 1, 7 | 1.50 |

- The per-hop fix alone barely changes the false-open count at onset `80 ms`: most of these sounds keep Silero above the threshold for three hops or more. It is still a real defect, and with it fixed `onsetMs` means what it says.
- A longer onset cuts false opens (`160 ms`: about `44 %` fewer in window 2), but at buffer `2048` the gate's own onset-clip check needs a lookahead of at least `onset + 2 hops + inference + one block (43 ms) + 7 ms`. For onset `160 ms` that is about `275 ms`, so with the current `200 ms` lookahead word starts would be clipped. Onset therefore stays at `80 ms`, which fits under `200 ms`.

#### Workaround
None meets the reference setup. Each option trades room noise for whispers:
- Speech gate: set `minLevelDb` to `-80` (level condition off) or near the whisper level, and raise the sensitivity.
- Noise gate: lower its threshold under the whisper level, or bypass it while whispering.
- Speech gate in `observe` mode or bypassed: the compressor gets the whisper, but noise between words passes too.

All three break criterion 2, because room noise at whisper level then passes too.

#### Planned Resolution Path
- Measure first: record whisper, speech and yell takes in the noisy room with `--dev`. Per hop, read the raw Silero probability, the speech gate input level, the noise gate state and the compressor gain. That shows which stage closes the gate and how far the whisper output falls short.
- **Done (2026-12-14): Minimum Speech Time bypass.** The VAD worker thread now queues every hop's probability in a preallocated lock-free queue (`HOP_QUEUE_CAPACITY` 256; a full queue drops the new hop and counts it in telemetry `vad_hops_dropped`). Each audio block the decision engine drains the queue and runs the level condition, smoother, warm-up and state machine once per hop with that hop's own probability and duration, as synchronous mode already did. Regression tests (`tests/test_dsp/test_speech_gate_async_hops.py`): one hop above the threshold never opens the gate at onset `80 ms` for block sizes of 1-4 hops and `2048`; two hops (`64 ms`) do not open it and three (`96 ms`) do; the smoother steps once per hop. Against the old engine they fail: a lone spike opened the gate at 3-hop blocks, and a real `96 ms` run was missed at `2048` blocks because skipped hops reset the onset timer.
- Then plan a fix (needs plan approval and the DSP research gate). The acceptance test is the three criteria above, checked on that capture. Candidates:
  - Gate: a whisper preset that lowers `minLevelDb` and the noise gate threshold together.
  - Gate: a level-normalised detector input for the VAD only (the audio path unchanged).
  - Gate: whisper-aware detection in the in-house CNN (Task 13-002).
  - Compressor: a larger or level-tracking upward range so whispers reach speech level, while the upward floor keeps room noise down.

---

### `KD-019` — Milestone 12 Second Code Review: Output Fallback, Settings Lockout, Engine Stop Races, Health Scope

- **Status**: `Resolved` (2026-12-14, automated tests; no hardware check needed)
- **Severity**: `High` (F1 weakened the last output stage; F4 and F5 allowed two writers of live DSP state)
- **Component**: `VirtualOutputNode`, `MicInputNode`, `SettingsRuntimeHydrator`, `WorkerCommandExecutor`,
  `AudioEngineService`, `PipelineFaultSummary`, `PeakLimiterNode`
- **Reported During**: Code review of `664dc64`, 2026-12-13

Twelve findings (F1-F12) with the fix plan: [`docs/reviews/m12_code_review_2026-12-13.md`](./docs/reviews/m12_code_review_2026-12-13.md).

#### Resolution
All twelve are fixed, each with a regression test. One accepted trade-off (F5): a DSP worker that never returns
from a block now needs an app restart, where the engine used to start a second worker beside it.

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
- [`docs/plans/_legacy/m09_io_and_aec_plan.html`](./docs/plans/_legacy/m09_io_and_aec_plan.html)
- [`docs/plans/_legacy/m11_1_idle_room_fix_plan.html`](./docs/plans/_legacy/m11_1_idle_room_fix_plan.html)
- [`docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html`](./docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html)
- [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md)
- [`docs/dsp_research/loopback_clock_sync.md`](./docs/dsp_research/loopback_clock_sync.md)
- [`docs/dsp_research/aec_delay_estimation.md`](./docs/dsp_research/aec_delay_estimation.md)
