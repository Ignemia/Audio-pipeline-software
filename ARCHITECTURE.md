# Simply Voice Architecture & System Design

> **Note**: *Simply Voice* is the name of the application; until December 2026 it used the placeholder name *ResonantAudio*. The codebase is built via **agentic coding** (primarily Google Gemini, with occasional help from Claude and Qwen) under hands-on developer oversight—the strict SOLID OOP standards, plan-review gates, and interactive UML/CFG review below keep the architecture clean and coherent.

## 1. Overview & Architectural Principles

Simply Voice is designed as a **real-time audio processing pipeline** with a strict separation of concerns:
1. **Real-Time Safety**: The low-level audio callback must never block on disk I/O, network, lock contention, or heavy UI rendering.
2. **Modular Node Pipeline**: Every DSP block (Gate, Compressor, EQ, Denoise) implements a uniform interface, allowing nodes to be dynamically reordered, bypassed, or soloed without stopping audio streams.
3. **Visual-First Ergonomics**: Visualizers (RTA spectrum, peak meters, gain reduction) receive downsampled data through lock-free hand-overs (the newest telemetry packet, the spectrum ring buffers) to keep UI rendering completely isolated from audio computation.
4. **Strict SOLID OOP & Microservices Design**: Every domain responsibility is isolated into a single-responsibility service class with explicit interfaces, named constants instead of raw numbers and strings, and an explicit return value on every method.

---

## 1.1 Strict SOLID OOP & Microservices Rules

The rules of the codebase (one class per directory and file, where module-level helper functions may live, Extended Hungarian notation, explicit return types, the `try`/`except`/`finally` control flow, line limits) are written in [`AGENTS.md`](./AGENTS.md). That file is binding and this one does not repeat it; `tests/architecture/` enforces the rules.

- **Services**: each responsibility is one class with explicit inputs and outputs, for example `AudioEngineService`, `AudioGraphService`, `AudioPipelineService`, `DeviceDiscoveryService`, `HardwareOutputBus`, `PipelineStateStoreService`, `TelemetryCollectorService` and `SpectrumAnalyzerService`.
- **Interfaces**: services depend on small abstract base classes handed to their constructors, for example `INodeCommandExecutor`, `ITelemetryPacketSource`, `ILevelStage`, `ICalibratable` and `IResponseCurveNode`.
- **Plan gate** (`Plan` $\rightarrow$ `Plan review` $\rightarrow$ `Implement` $\rightarrow$ `Sync`): the plan of a milestone (`docs/deck_data/plans/<milestone_id>.json`, shown in the Plan tab of the documentation deck) is approved before any code is written, and the deck data and documents are brought up to date once the tests pass. Older HTML plans are kept in [`docs/plans/_legacy/`](./docs/plans/_legacy/).

---

## 2. Concurrency & Threading Model

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Audio Callback Thread                           │
│  (Triggered by OS Audio Server: WASAPI / PortAudio / sounddevice)       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ write(input_samples)
                                    ▼
                 ┌──────────────────────────────────────┐
                 │    Input Lock-Free SPSC Ring Buffer  │
                 └──────────────────┬───────────────────┘
                                    │ read()
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                          DSP Worker Thread                             │
│                                                                        │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │                 Reorderable Node Pipeline                      │   │
│   │                                                                │   │
│   │  [Input Resample] ──► [Noise Gate] ──► [AI Denoise Node]*      │   │
│   │          ▲                 ▲                  ▲                │   │
│   │          └───────(Nodes dynamically reorderable)───────┘       │   │
│   │                                                                │   │
│   │  ──► [Limiter] ──► [Compressor] ──► [High Pass] ──► [EQ (RTA)] │   │
│   └────────────────────────────────────────────────────────────────┘   │
│                                   │                                    │
│   *Heavy AI model runs in-thread or via parallel dedicated worker      │
│   Calculates per-node execution time (nanoseconds)                     │
└───────────────────┬─────────────────────────────────┬──────────────────┘
                    │ write(processed)                │ write(telemetry)
                    ▼                                 ▼
   ┌─────────────────────────────────┐   ┌───────────────────────────────┐
   │ Output Lock-Free Ring Buffer    │   │ Latest Telemetry Packet       │
   └────────────────┬────────────────┘   └───────────────┬───────────────┘
                    │ read()                             │ snapshot + SSE stream (M04)
                    ▼                                    ▼
┌──────────────────────────────────┐     ┌───────────────────────────────┐
│     Audio Output Callback        │     │  HTTP Control & API Server    │
│  (Sends audio to Virtual Cable)  │     │  (Serves webapp/dist/ GUI)   │
└──────────────────────────────────┘     │  - REST State & Node Control  │
                                         │  - Live RTA & Meter Streaming │
                                         │  - Dynamic DAG & Audition API │
                                         └───────────────────────────────┘
```

### Thread Responsibilities

| Thread | Owner | Starts | Stops | Daemon | Role |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **Audio In Callback** | `MicrophoneLink` (PortAudio stream), run by `AudioEngineService` | `m_start` | `m_stop` | PortAudio's | **Hard real-time.** Pulls frames from the mic and writes them to the input ring buffer (sized to at least `max(4096, 4 × block_size)`, so every `BufferSizePreset` from `64` to `8192` runs without starvation or deadlock, and to what a late callback brings at once). A WASAPI microphone gets a buffer of one block and the longer of a block and `40 ms` (`CAPTURE_RESERVE_MS`): room for late callbacks that delays nothing, so the delay shown leaves it out (`KD-072`). A callback later than that buffer lasts counts as a loss, and sound after a full ring is joined to the sound before it over `5 ms` (`CAPTURE_JOIN_MS`). Device cadence: `64`–`8192` samples, auto-matched to the mic's native period on device change, user-overridable |
| **DSP Worker** | `DspWorkerThread` with `EngineBlockProcessor`, run by `AudioEngineService` | `m_start` | `m_stop` (joined for up to 2 s) | yes | **Soft real-time**, at the buffer cadence. Pops frames, runs the node chain, pushes output and telemetry. Drains the node command queue between blocks (single writer of live DSP state) and survives a failing block by counting it (`dsp_errors`) |
| **Audio Out Callback** (one per open sink: master → virtual input, optional server monitor) | `HardwareOutputStreamService` in `HardwareOutputBus` | `OutputRoutingService` opens the sink | sink closed or `m_shutdown` | PortAudio's | **Hard real-time**, WASAPI shared device clock. `m_audio_callback` copies drift-corrected mono from its SPSC ring into every device channel, one call per WASAPI period (`blocksize` 0, device buffer 50 ms: `WASAPI_LATENCY_S`); silent until primed at 40 ms (at least one block) + half a period and push (excess trimmed), and a ring over-filled by a stall is trimmed back (hard skip). Every such cut is a 5 ms blend. No allocation, no locks (Task 21-002A) |
| **Speaker loopback capture** | `LoopbackReferenceService` | a loopback target is enabled while the engine runs | `m_stop` (engine stop or target off) | yes | Writes the echo cancellation reference into its ring |
| **Node workers**: speech detector, AI Denoise, denoise engine loader, equalizer design | their nodes (`WorkerThread`) | engine start (`m_start_async_workers`; the denoise worker once its engine is loaded) | when the DSP worker is retired (`m_stop_async_workers`) | yes | Work that must not run on the DSP worker |
| **Recorder writer** | `DualTrackRecorderService`, which makes a `RunningTake` for every recording | `m_start_recording` | `m_stop_recording`, or by itself when the take is full | yes | Writes the raw and processed tracks and then the description to disk; the stop waits for it at most 3 s. A take that reached 5 minutes or cannot be written is ended by a short thread of its own (`SimplyVoiceFullTakeEnd`) |
| **HTTP API & GUI server**, plus one thread per request or stream | `HttpControlServerService` | `m_start` | `m_stop` | yes | At most `64` open connections (`MAX_OPEN_CONNECTIONS`) and `30 s` for a request to arrive (`REQUEST_TIMEOUT_SECONDS`). Serves `frontend/webapp/dist/`, REST control (`PUT /api/nodes/<id>`, `PUT /api/global`) and telemetry (`GET /api/telemetry/snapshot`, polled every 160 ms as the fallback, and the SSE stream of section 6a). It never mutates live nodes directly: it submits commands through `INodeCommandExecutor`, which the DSP worker applies between blocks (inline when the engine is stopped) |
| **Telemetry publisher** | `TelemetryStreamService` | server start | server stop | yes | 30 Hz telemetry stream |
| **Spectrum publisher** | `SpectrumStreamService` | first viewer | last viewer leaves, or server stop | yes | Live spectrum (section 6b) |
| **Speech hook broadcaster** | `VadHookBroadcasterService` | server start | server stop | yes | Push-to-talk events |
| **`output-reconnect`** and **`input-reconnect`** | two `ReconnectSupervisor` | app start | app stop | yes | Reconnect passes (table below) |
| **Model download** | `ModelDownloadService` | a download request | with the download or the app | yes | Fetches and checks a model |
| **`calibration-saver`** | `CalibrationSaver` (`PeriodicWorker`) | a calibration starts | when the result is saved, or the node measures no more | yes | Every 100 ms: saves what a room calibration measured, also when no page asks for it |
| **`hardware-report`** | `HardwareReportService` (built by `HardwareApiWiring`) | app start | ends by itself after one read | yes | Reads the parts of the computer once (section 4.2) |
| **Settings flush timer** | `PipelineStateStoreService` (`DebouncedFlushTimer`) | a settings change | fires once, or `m_shutdown`; again after a longer wait when the save failed | yes | Saves the settings file |
| **Log writer and probes** | `DiagnosticsBootstrapper` (`RuntimeLog`, engine status, telemetry trace, debug capture) | app start (the trace and capture threads only with `--telemetry`) | app stop, the log writer last | yes | Section 6c |
| **Denoise figures** | `DenoiseStatusPublisher` | app start | app stop | yes | Once a second: what the noise removal does goes into its telemetry. `GET /api/denoise/status` only reads |
| **Denoise supervisor** | `DenoiseSupervisor` | `main.py` | exit or restart | **no** | One denoise model per session (section 10) |
| **Game warning window and its hotkeys** | `GameWarningWindow`, `GlobalHotkeyListener` | a warning is shown | the warning is closed | yes | Native window and global keys |

The threads that carry audio (DSP worker, speaker capture, speech detector and denoise worker) ask Windows for the "Pro Audio" class (`AudioThreadPriority`, `src/win32`); the web and telemetry threads get no such class. At the start, `RealTimePreparer` (`src/app`) puts the whole process into Windows' high priority class (`ProcessPriority`; elsewhere a nice value of `-10`, if the account may), because a web thread that waits for the processor can hold the interpreter lock and stop the sound (`KD-068`), and forbids Windows to slow the timers of the app while its window is hidden (`KD-075`). A process that was not started at normal priority keeps the one it has. Before audio starts, the launcher collects garbage once and calls `gc.freeze()`, so later full collections do not walk the start-up objects.

### Server-Side Output Routing (Task 21-002A)

| Class | File | Responsibility |
| :--- | :--- | :--- |
| `VirtualCableDetector` / `VirtualCableConstants` | `src/audio/virtual_cable_detector/`, `src/audio/virtual_cable_constants/` | Name patterns for virtual-mic feeds plus user-flagged names → `VirtualOutputSource.AUTO` / `USER` |
| `HardwareOutputStreamService` | `src/audio/hardware_output_stream_service/` | One output device: opens, watches and closes the stream, status (`state`, `fill_ms`, `drift_ppm`, `underruns`, `overruns`, `hard_skips`, `device_holes`, `dropped_blocks`, and `failed_blocks`, `failed_callbacks`, `last_error` for exceptions in the sound path, which `OutputSinkWatcher` logs). `m_push_block` never waits: a block that finds the lock taken is dropped and counted (`dropped_blocks`). `m_close_if_stopped` (reconnect pass only; it asks the device outside that lock) turns a stream that reads inactive on `STOPPED_CONFIRM_CHECKS` (2) consecutive checks into a sticky, retryable `error` (stream closed, device name kept, pushes stop); the status getter is read-only and reports `error` + `retryable` while the stream reads inactive. `m_is_retryable` tells the reconnect pass what to re-open. `m_is_open_on(device, rate, block_size)` re-opens when the fill target changes |
| `DriftCorrectedOutputFeed` | `src/audio/drift_corrected_output_feed/` | The sound path of one output device: DSP-worker `m_push_block` (sawtooth-free fill from `ConsumerPhaseFillEstimator`, using the device-read timestamp the callback publishes under a seqlock (KD-010) → PI ratio once per block → `VariableRateResampler` in ≤ 256-sample chunks → ring), allocation-free callback with the `loopback_clock_sync.md` §4 guards (prime and trim, integrator held while unprimed, re-prime after an underrun, hard skip). `OutputCutFader` blends the cuts these make. Hard-skip limit `max(min(n + max(4096, 8·push), capacity − push), level + push + n)`, so long pushes still trim before the ring overruns. A callback that comes later than the device buffer lasts counts as a device hole, because PortAudio reports none in WASAPI shared mode (`KD-071`). |
| `OutputCutFader` | `src/audio/output_cut_fader/` | Hides cuts in the played sound with 5 ms blends (`CUT_FADE_MS`, raised cosine) inside the callback: an empty ring fades out (the last samples played backwards), returning sound fades in, and a hard skip blends from the skipped into the later sound (`KD-070`, `KD-074`) |
| `HardwareOutputBus` | `src/audio/hardware_output_bus/` | `AudioEngineService.m_get_output_bus()`: master sink (fed every block) and server monitor sink (fed when `monitor_target == HARDWARE_DEVICE`) |
| `FillLevelDriftController` | `src/dsp_math/fill_level_drift_controller/` | PI loop on the smoothed ring fill → resampling step ratio, ±0.5 % clamp; `m_get_hold_ratio` / `m_reseed_fill` for the start-up and stall guards |
| `OutputRoutingSettings` | `src/config/output_routing_settings/` | Persisted `master_output_device`, `monitor_output_target`, `user_virtual_outputs` inside `GlobalSettingsModel` |
| `OutputRoutingController` | `src/api/output_routing_controller/` | `GET/PUT /api/output-routing`: checks the body and builds the answer; the work is done by `OutputRoutingService` |
| `OutputRoutingService` | `src/config/output_routing_service/` | Resolves names to device indices and opens/closes sinks (idempotent; a recording device reports `error`; devices that cannot be read report an `error` that is retried, never `missing`). Applied at startup, after a buffer size change (`PUT /api/global`), after settings replace/reset/import (`SettingsApplyService` `on_hydrated`) and around `POST /api/devices/refresh` (`DeviceController` `refresh_guard` → `m_run_refresh`: close → scan → re-open, re-opening even if the scan raises). Shares the launcher's write gate (`threading.RLock`) with `SettingsApplyService` (replace/reset/import), so routing writes, refresh and reconnect never interleave across request threads. `m_retry_failed` is the reconnect pass. `m_shutdown` (launcher `m_stop`) closes both sinks under the gate and turns every later apply/retry into a no-op, so nothing re-opens during teardown. Supplies the virtual classifier to `DeviceController` (AEC list filtering) |
| `ReconnectSupervisor` | `src/audio/reconnect_supervisor/` | Daemon thread (`output-reconnect`) started after the saved routing is applied: runs `OutputRoutingService.m_retry_failed` every 2 s; the wait doubles up to 30 s after any pass that attempted a reconnect (a flapping device backs off) and resets after a quiet pass. Re-opens sinks whose open failed or whose device stopped the stream; never retries recording devices or missing devices. Keeps its thread reference until the thread exits, so `m_start` never runs a second thread beside one that is still finishing |
| `InputReconnectPass` | `src/audio/input_reconnect_pass/` | Microphone watchdog and reconnect (`KD-017`), run by a second `ReconnectSupervisor` thread (`input-reconnect`). Two passes without a new processed block stop the engine with `AudioEngineStatus.INPUT_LOST`; while lost, each pass refreshes PortAudio through `OutputRoutingService.m_run_refresh`, finds the mic by name and restarts the engine on its new index. Constants in `InputReconnectConstants` (`src/audio/input_reconnect_constants/`). PortAudio is re-initialised only while no stream is open (`PortAudioLibrary.LOCK`, `SoundDeviceManagedStream.s_HasOpenStream`); otherwise the refresh is refused. An engine start fails when the microphone stream does not start, and a failed change of the engine whose old microphone does not start again either ends in `INPUT_LOST`, so this pass keeps trying. An engine whose start failed (status `ERROR`, `m_is_start_owed()`; no microphone at the start of the app) is started by the same pass or by a device refresh: on the saved microphone, else on the default one. A stop ends that. While the microphone is lost its old number may belong to another one, so the pass is the one that reopens it (`AudioEngineService.m_reopen_input`): `m_start` is refused with `MSG_WAITING_FOR_INPUT`, and a changed config is kept for the reopening (`ReconfigureOutcome.WAITING`) unless it names another microphone the user has just chosen |
| `SolvedWarningCleaner` | `src/app/solved_warning_cleaner/` | Runs after every pass of the microphone reconnect: takes the start warnings about the sound and the microphone out of `settings_status.warnings` once they are no longer true |

### Single-Writer Node Command Path (`INodeCommandExecutor`)

Live DSP state has exactly **one writer**: the DSP worker thread. Control threads never mutate a node parameter, the graph edges, the audition selection, or a calibration in place — they hand a closure to an executor and wait for its `ServiceResult`, following the real-time rule "communicate with the audio context through queues, never shared locks" (dossier [`docs/dsp_research/limiter_node_validation.md`](./docs/dsp_research/limiter_node_validation.md)). This removed the `KD-004` race where an HTTP-thread limiter `lookahead` / `holdMs` / `reactionMode` or AEC `tailMs` write resized window and partition arrays mid-block and silently killed the worker thread while the engine kept reporting `RUNNING`.

| Class | File | Responsibility |
| :--- | :--- | :--- |
| `INodeCommandExecutor` | `src/audio/i_node_command_executor/i_node_command_executor.py` | `m_execute(command, timeout_s=None) -> ServiceResult[T]` contract (DIP seam for every control-plane writer) |
| `WorkerCommandExecutor` | `src/audio/worker_command_executor/worker_command_executor.py` | `queue.SimpleQueue` hand-off plus `m_drain()`, `m_attach_worker()` / `m_detach_worker()` / `m_is_attached_worker()`, `m_run_exclusive()` (lifecycle mutation serialized with inline commands), `m_post()` (queue without waiting; runs at the latest when the worker detaches, `KD-026`). A timed-out command re-checks for a worker inside the inline lock (`KD-033`) |
| `PendingCommand` | `src/audio/pending_command/pending_command.py` | One queued command: one-shot non-blocking claim token, result slot, completion `Event` |
| `CommandExecutorConstants` | `src/audio/command_executor_constants/command_executor_constants.py` | `DEFAULT_TIMEOUT_S = 0.25`, `CLAIMED_GRACE_S = 2.0`, and the timeout / detached diagnostics messages |

- **The worker never blocks**: `m_drain()` uses `get_nowait()` plus `PendingCommand.m_try_claim()` (a `threading.Lock` acquired with `blocking=False` and never released, so exactly one side owns the command), and it is called at the top of *every* loop iteration — before each processed block and on idle iterations. Only the submitting HTTP thread waits, and only on the command's own `Event`.
- **Timeouts**: a submitter waits `DEFAULT_TIMEOUT_S = 0.25 s` unless it passes its own bound. An unclaimed command is then cancelled (`MSG_TIMEOUT`); a command the worker already claimed gets `CLAIMED_GRACE_S = 2.0 s` more before the submitter gives up with `MSG_STILL_RUNNING`. `SettingsRuntimeHydrator.m_hydrate_runtime` bounds *every* executor call with `StateStoreConstants.NODE_APPLY_TIMEOUT_S = 2.0 s`.
- **Ownership epoch guard**: `m_attach_worker()` runs before the worker thread starts and `m_detach_worker(worker)` compares thread identity, so a stale worker that outlives the `m_stop()` join (`STOP_JOIN_TIMEOUT_S = 2.0 s`) cannot detach a successor. The worker detaches itself in the loop's `finally`. Whoever detaches drains the queue only when no other thread can still be mutating DSP state (it is the worker itself, or the worker has exited); otherwise queued commands are failed with `MSG_DETACHED`, so no submitter keeps waiting and no two threads touch the nodes.
- **Stuck worker (M12 review, 2026-12-14)**: a worker still alive after the join stays attached and keeps the only write access to DSP state. `m_stop()` returns `MSG_WORKER_STUCK` with status `ERROR` (`INPUT_LOST` is kept, so the mic reconnect watcher retries), and `m_start()` / `m_reconfigure()` refuse until it has exited; it then detaches itself and drains. A worker that never returns from a block needs an app restart (before this change the engine started a second worker beside it). `m_stop()` also stops node worker threads through `m_run_exclusive`, and a detaching worker drains only if no new worker attached while it waited for the lock.
- **Inline lock (M12 review, 2026-12-13)**: with no worker attached, `m_execute()` runs the command under one re-entrant inline lock (re-checking attachment after acquiring it). `m_attach_worker()`, the detach drain and `m_run_exclusive(command)` take the same lock, and `AudioEngineService` runs its buffer / node sample-rate reallocation through `m_run_exclusive`, so an HTTP command can never overlap a lifecycle reset and a new worker never takes over mid-command. Lock order, outermost first: write gate (the launcher's `RLock` around engine starts and changes, routing, settings, profile, preset, refresh and reconnect writes) → settings changes (`m_hold_changes`, see *Who changes what*) → engine lifecycle `RLock` → inline lock → loopback `RLock`; and settings changes → settings store lock → settings file lock. Stream open and close and PortAudio re-initialisation also take `PortAudioLibrary.LOCK`, inside the gate or the engine lock. Commands must never take the lifecycle lock.
- **Executor resolution** (`GraphApiWiring`, `SettingsRuntimeHydrator`): the controllers get `engine.m_get_command_executor()`; tests may give a `WorkerCommandExecutor` without a worker, which runs commands in place. Commands run inline automatically while the engine is stopped or when the caller *is* the worker.
- **Writers routed through the executor**: `NodeController.m_update_node` (apply *and* rollback) and `m_calibrate_gate`, `GraphController.m_update_edges`, `AuditionController.m_set_audition`, `GlobalSettingsApplyService.m_apply` (`PUT /api/global` device-name / app-mode propagation), and each step of `SettingsRuntimeHydrator.m_hydrate_runtime` (edges, node params/modes/bypass, audition + shadow-pool reset, resolved input-device name). A node that already has the settings of the document runs on, and one with other settings takes them without a reset; only a node that lacks a saved value, refuses one or was left out after faults starts from its defaults (`SavedNodeSettingsApplier`).
- **Still done on HTTP threads (audited in Task 12-003, `KD-004`, no change)**: reads (`GET /api/nodes/<id>`, telemetry snapshots), `AudioEngineService.m_reconfigure` (it stops the worker before `AudioPipelineService.m_update_sample_rate` and the buffers change), `m_consume_calibration_result` (thread of `CalibrationSaver`), and loopback arming (`SpeakerCaptureSwitch.m_sync`).

### Who changes what: two locks, one order

Two locks keep changes from overwriting each other. Both are taken by control threads only, never by an audio callback or the DSP worker. Whoever needs both takes the write gate first; a thread that holds only the settings changes never asks for the gate, so they cannot block each other for good.

- **Write gate** (`DeviceRoutingParts.m_write_lock`): everything that opens, closes or renumbers a sound device, and everything that replaces the whole settings document. A pass that looks for a lost microphone holds it for seconds.
- **Settings changes** (`ISettingsDocumentStore.m_hold_changes`): held from the moment a change becomes live until it is saved. `m_update_document` takes it by itself, so a writer without a live copy needs nothing more. Reading never waits for it.

| Writer | Write gate | Settings changes |
| :--- | :---: | :---: |
| Import, replace, reset, usage profile (`SettingsApplyService`) | yes | live and save |
| Microphone, buffer size, app mode (`GlobalSettingsApplyService.m_apply`) | yes | live and save |
| Monitor and Record, which start the engine; the start of the app | yes | no |
| Output routing, equalizer presets | yes | save |
| Device refresh, reconnect of microphone and outputs (`InputReconnectPass`, `OutputRoutingService`) | yes | no, they only read |
| Node values, wires, Solo (`NodeController`, `GraphController`, `AuditionController`) | no | live and save |
| Layout, game warning, gate calibration (`SettingsLayoutUpdater`, `GameWarningActions`, `CalibrationSaver`) | no | save |

Sliders, wires and cards therefore go on while a microphone is missing, and wait only while a whole document is applied.

### Control-Write Ordering & Failure Semantics (Apply-Then-Persist)

Persisted settings are only ever written **after** the live nodes accepted the change, so the JSON document never describes a pipeline the engine refused to run. A change of the wires, a node, the audition or the global settings that is live but cannot be saved (disk full, file locked) stays live: the answer is a success with the reason in `data.warning`, the page shows it, and the store writes the change with the next save. A change that is not live yet when it is saved (replace, reset, output routing, "keep my settings") is taken back completely when the save fails: document, warnings and state are as before, and the answer is an error.

| Route | Order of operations | Failure behaviour |
| :--- | :--- | :--- |
| `PUT /api/nodes/<id>` | Snapshot → `m_apply_parameter_batch()` on the worker → `SpeakerCaptureSwitch.m_sync()` → persist (skipped when `"preview": true`). A speaker capture that did not start is named in `data.warning`; the change itself stays | The node itself takes a refused batch back inside `m_apply_parameter_batch()`, values only (no `m_clear_parameters()` / `m_reset()`, so filter and adaptive state survives); rejected batch → HTTP `400`, executor timeout → HTTP `500` |
| `PUT /api/global` | Engine `m_reconfigure()` → live node apply on the worker → persist document | A failed node apply reverts the reconfigure best-effort (`__m_revert_engine_config`) and leaves the persisted document untouched |
| `PUT /api/settings`, `POST /api/settings/reset` | Replace / reset document (what a `PUT` leaves out, a section or a part of `graph` and `layout`, is kept from the saved one; a document without `schema_version` counts as a current one, only a file from disk without it as the oldest) → `m_hydrate_runtime()` on the worker | Responds with `hydration.nodes_applied = false` + `warnings` and HTTP `500`; the document stays persisted so the client can retry |
| `POST /api/settings/import` | Tolerant merge onto the current document → `m_hydrate_runtime()` on the worker → **then** `m_store_document()` | **Stricter than `PUT /api/settings`:** if the worker refuses or times out, or the engine refuses the microphone, rate or buffer of the file (`hydration.engine_applied = false`), the saved document is made live again, nothing is persisted and the store revision is untouched (HTTP `500` **with the per-field report still in `data`**), so retrying is safe. If only the save fails, the settings are live and the answer says so (`live_applied = true`, `persisted = false`). A `schema_version` newer than `SettingsSchemaConstants.CURRENT_SCHEMA_VERSION` is the only whole-file refusal (HTTP `400`, nothing applied or persisted). Plan: [`docs/plans/_legacy/settings_export_import_plan.html`](./docs/plans/_legacy/settings_export_import_plan.html) |
| `GET /api/settings/export` | Read-only: `m_get_document_snapshot()` → `SettingsExportService.m_build_export_document()` | Never mutates, never dirties and never flushes the store (revision and save count are asserted unchanged). Answers `200` with the document *and* the server-built filename / `Content-Disposition` as **data**, because the answer goes out through `HttpAnswerSender.m_send_json()` with a fixed header set |

### Settings Transfer Microservices (Task 21-001A, `src/config/`)

Manual portability of the audio setup, built on the M03 settings stack rather than beside it. Four host-layer
modules, one responsibility each:

| Class group | File | Responsibility (and what it deliberately does *not* do) |
| :--- | :--- | :--- |
| `SettingsExportService`, `SettingsExportConstants` | `src/config/settings_export_service/`, `src/config/settings_export_constants/` | Projects `UserSettingsDocument.m_to_dict()` into a stamped, **audio-only** document (`global`, `nodes`, `eq_presets`, `graph.active_nodes+edges`, `layout.node_positions`), and renders the download filename (`SettingsController` builds the `Content-Disposition` header). Stateless, no file I/O, no HTTP. `ui`, `graph.audition`, `saved_at_iso` and the names and ids of sound devices are **never** emitted, and an import skips them, so this computer keeps its devices (`LOCAL_PARAMS`, `LOCAL_GLOBAL_FIELDS`). |
| `ImportAction`, `SettingsImportEntry`, `SettingsImportReport`, `ReportValueFormatter`, `ImportReportConstants`, `ImportReportJsonKeys` | `src/config/settings_import_report/`, `settings_import_entry/`, `report_value_formatter/`, `import_report_constants/`, `import_report_json_keys/` | The report vocabulary the GUI renders: one entry per examined field (`path`/`action`/`from`/`to`/`reason`), per-action counts, notes, bounded to `MAX_REPORT_ENTRIES = 200` while still counting what it dropped. Performs no merge, clamp or persistence work of its own. |
| `ImportFieldDomain`, `IImportFieldDomain`, `NumberRangeDomain`, `BooleanDomain`, `TextDomain`, `MemberDomain`, `ListDomain`, `SettingsValueDomainConstants`, `SettingsValueDomainResolver`, `ImportDomainMessages` | `src/config/settings_value_domain_resolver/`, `settings_value_domain_constants/`, `import_field_domain/`, `i_import_field_domain/`, `number_range_domain/`, `boolean_domain/`, `text_domain/`, `member_domain/`, `list_domain/`, `import_domain_messages/` | Maps a settings path to the value space **already owned** by a node or model, naming the constant instead of repeating the number (`GateConstants.MIN_THRESH_DB`, `BufferSizePreset`, `DspBaseConstants.MIN_SAMPLE_RATE`, `LevelStageConstants.MIN_CAP_DB`). Passthrough stub nodes (`anc_input`, `anc_filter`) publish no schema, so they get **type-only** domains derived from `DefaultSettingsFactory.DEFAULT_NODE_PARAMS`. Drift-guarded: all `DEFAULT_NODE_PARAMS` keys must resolve. |
| `TolerantSettingsLoader`, `SettingsImportService`, `SettingsImportConstants`, `ImportReportPaths`, `ImportClassification` | `src/config/settings_import_service/`, `tolerant_settings_loader/`, `settings_import_constants/`, `import_report_paths/`, `import_classification/` | Migrate (`SettingsSchemaMigrator`) → deep-merge onto the **current** document → per-field clamp / reject → report → hand the merged document to an injected callback. The loader is side-effect-free; the service never imports the repository, the graph or the worker. |

**The apply-then-persist boundary is a seam, not a dependency.** `SettingsImportService.m_import_payload(payload,
current_doc, apply_and_persist)` receives `SettingsApplyService.m_apply_imported_document` as its callback, so
`m_hydrate_runtime()` runs first and `PipelineStateStoreService.m_store_document()` second. `SettingsApplyService`
also replaces and resets the settings, after `SettingsGraphChecker` has compared a document with the live nodes.
`SettingsController` only translates HTTP; its `m_export_settings` and `m_import_settings` are registered as
`ApiRouteConstants.ROUTE_SETTINGS_EXPORT` and `ROUTE_SETTINGS_IMPORT` (`src/api/api_route_constants/`).

**404 comes from the code, not the wording.** `HttpStatusMapper.s_MapStatus` answers 404 for `StatusCode.NOT_FOUND`
only, which a service sets where an id or a file it was asked for does not exist. A missing part of a valid request (the
model file of a chosen detector) keeps `INVALID_PARAMETER`, 400. Test: `tests/test_api/test_http_status_mapper.py`.

### Node Bypass Without Clicks (Task 10-002)

Turning a node off or on is a 20 ms fade instead of a cut, and a node that comes back never replays old sound:

- **Changed wiring**: the new chain counts from the next block on. `WiringChangeFader` fades from the last sample of the old one over `GraphConstants.WIRING_FADE_MS` (5 ms), also to the silence of a cut path. It adds no delay and is never louder than the two sounds.
- **Gaps in the chain (`KD-024`)**: `IBypassTransition.m_force_resume()` makes the next block resume like after a bypass. `AudioNode.m_resume_after_gap()` calls it; `AudioPipelineService` does so for a node that is wired now and was not before, and `AuditionShadowPool` for a solo clone that was not rendered in the block before. A new or reset solo clone has `AudioNode.m_set_dry_start(True)`: if it has a delay, its first block is its input and the next one resumes, so the first Solo has no gap. The nodes of the voice chain do not use it. `speech_gate`, `input` and `output` also blend their bypass (`KD-023`).
- **Saved values**: `AudioNode.m_restore_parameter` is called when a saved value fails to apply. The default tries again; a node may keep a choice that is not available on this machine (speech gate backend, `KD-039`).
- **Strategy**: `AudioNode` owns an `IBypassTransition`. Each `m_process` call runs `m_begin_block(enabled)`, then, unless the answer is `PASSTHROUGH`, `m_process_core` and `m_finish_block(dry, wet)`. On `RESUME` it first calls the node's `m_prepare_resume()` and passes the returned warm-up to `m_start_warmup()`.
- **Implementations**: `HardBypassSwitch` (`src/dsp_core`, default, stateless), `BypassCrossfader` (`src/dsp_math`) and `FaultCoverCrossfader`, the same blend that also covers failed blocks (`m_cover_fault`, `KD-077`). The interface is in `dsp_core` because `AudioNode` drives it and `dsp_core` may import nothing; the blend is in `dsp_math` because it is a formula.
- **Opting in**: one line in the node's constructor, `self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate))`; the speech gate, which covers its own faults, takes `BypassCrossfader`. Today: `hpf`, `gate`, `comp`, `limiter`, `aec`, `denoise`, `eq`, and the three nodes named above. How to add a node: [`CONTRIBUTING.md`](./CONTRIBUTING.md).
- **Threading**: the transition runs only on the DSP worker. It allocates only if a block is larger than its 8192-sample buffer.

Behaviour: [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) §1.1. Reasons and measurements: [`m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md).

### Node Fault Containment, Circuit Breaker & Degraded Health

A misbehaving node costs at most one block of audio, never the worker thread:

- **Containment (`AudioNode.m_process`, `NodeBlockRunner` in `src/dsp_core/node_block_runner/node_block_runner.py`)**: `m_process()` is a template method; the runner of the node times and guards the subclass `m_process_core()` and owns its breaker and bypass strategy. An exception is recorded on the node's `NodeFaultState`, and a faulted block is reported as bypassed with `0` execution time.
- **Output of a faulted block**: the bypass strategy of the node passes its input to `m_fault_fallback()`. A node with `FaultCoverCrossfader` gets the input at its own delay (`ILatencyReportingNode`, `0` without one), and the step into and out of the fault is blended over `JOIN_MS = 10 ms` (`KD-077`). `m_fault_fallback()` is **fail-open pass-through** by default. Three nodes have their own: `PeakLimiterNode` gives a finite copy clamped to `LevelStageConstants.SAFETY_LIMIT = 1.0` (no lookahead, no gain smoothing), so a faulted limiter never passes unprotected peaks; `IoLevelNode` (Input, Output) gives the input with its gain setting and polarity, limited and never louder than that gain; `SpeechGateNode`, which covers its own faults (`BypassCrossfader`), gives its delayed input, or silence with fail-closed.
- **Per-node circuit breaker (`NodeFaultState`, `src/dsp_core/node_fault_state/node_fault_state.py`)**: trips after `NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT = 8` consecutive failed blocks (≈ `21 ms` at `128` samples / `48 kHz`), after which the node is auto-bypassed. There is no timer, because a deterministic fault only clears through a parameter change, an enable toggle, or an explicit reset: a changed `AudioNode.m_get_param_version()` re-arms the breaker to half-open (`consecutive = limit - 1`, so one further failure re-trips) and `m_reset()` closes it while cumulative totals and the last error are kept. The state is plain ints — written by the worker, read by the HTTP thread without locks.
- **Worker-level guard (`DspWorkerThread.__m_dsp_worker_loop`)**: an exception that escapes the nodes drops only the current block. `DspErrorTracker` counts it and keeps one bounded error line (`NodeFaultConstants.MAX_ERROR_TEXT_CHARS = 200` via `DspErrorText.s_Format`), and the worker sleeps `WORKER_IDLE_SLEEP_S = 0.5 ms`; the next clean block zeroes the consecutive count. Nothing is logged from the audio thread.
- **Aggregation & exposure**: `PipelineFaultSummary` (`src/dsp_graph/pipeline_fault_summary/pipeline_fault_summary.py`) folds every node's breaker into totals, newest error, tripped ids, and failing ids. `GET /api/state` returns `dsp_errors = {count, last_error}` — contained node failures **plus** whole blocks dropped by an uncontained exception — and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}`, where `degraded` means audio is still flowing with reduced processing. The webapp shows it as a health pill in the status bar and as badges on the node cards.

---

## 3. Lock-Free SPSC Ring Buffers

To avoid audio dropouts (glitches, pops, xruns), data moving between threads uses **Single-Producer Single-Consumer (SPSC)** ring buffers.

- In Python: `SpscRingBuffer` (`src/dsp_math/spsc_ring_buffer/`, which `src/audio` uses), a pre-allocated `numpy` array with one read and one write position and no locks.
- **Zero-Allocation in Loop**: Buffers are allocated once during audio initialization. No memory allocation occurs in the processing loop.

---

## 4. Visual Node Graph Canvas, HTTP Control API & DAG Architecture

The pipeline interface uses the interactive **Node Graph Canvas** of the Vue 3 workstation in [`frontend/webapp/`](./frontend/webapp) connected directly to the Python **HTTP Control API Server** (`src/api/`), visually reminiscent of Blender Geometry Nodes and DaVinci Resolve color trees. Complete UI/UX interactions, socket shapes, docking algorithms, and cable routing physics are specified in [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).

```
 [Mic Input] ─► [ANC Filter] ─► [Noise Gate] ─► [Echo Canc.] ─► [High Pass] ─► [Speech Gate] ─► [AI Denoise] ─► [Graphic EQ] ─► [Limiter] ─► [Compressor] ─► [Output]
      │              ▲               │               │              │               │                │                │             │              │             │
      │ [ANC Mic In] ┘               │               │              │               │                │                │             │              │             │
      ▼                              ▼               ▼              ▼               ▼                ▼                ▼             ▼              ▼             ▼
  (Audition                      (Audition       (Audition      (Audition       (Audition        (Audition        (Audition     (Audition      (Audition    (Master Out)
   Raw Mic)                      Gate Solo)      AEC Solo)      HighPass)      Speech Gate)      AI Solo)         EQ+RTA)       Limiter)      Comp Solo)
```

### Graph Components & Socket Architecture
1. **Geometric Pin Sockets & Signal Flow**:
   - **Input Sockets = Square ($\square$)**: `border-radius: 2px`. Represents a signal sink.
   - **Output Sockets = Circle ($\bigcirc$)**: `border-radius: 50%`. Represents a signal transmitter.
   - Distinct geometry enables immediate identification of signal direction anywhere on the canvas.
2. **Adaptive Multi-Edge Pin Docking**:
   - Pins dynamically dock to `LEFT`, `RIGHT`, `TOP`, or `BOTTOM` edges based on relative node displacement ($|\Delta y| \ge 90\text{px}$ & $|\Delta y| \ge |\Delta x| \times 0.38$ docks to closer vertical edge).
   - Horizontal forward connections dock `RIGHT` $\to$ `LEFT`; reverse connections swap sides cleanly (`LEFT` $\to$ `RIGHT`).
3. **Co-Edge Pin Separation & Anti-Collision**:
   - When multiple pins share the same card edge (e.g. Graphic EQ input + output on right, or ANC Filter dual inputs), they are allocated distinct slots:
     - 2 pins: Slot 1 at $28\%$, Slot 2 at $72\%$ (the gaps in pixels are in [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md) section 3.3).
     - 3 pins: Slots at $22\%$, $50\%$, $78\%$.
   - Prevents sockets and cables from ever stacking directly on top of each other.
4. **Multi-Input / Multi-Output Nodes (ANC Architecture)**: Planned (M17), not built. The `ANC Filter` is a passthrough stub.
   - In the design the **`ANC Filter`** is a 2-Input, 1-Output DSP node taking Input 1 (`pin-in-main`) from the primary microphone and Input 2 (`pin-in-anc`) from the secondary room noise reference mic.
   - Dynamic dependency guard: `ANC Filter` requires an active `ANC Mic Input` node in the DAG topology.
   - Both ANC nodes are locked until M17 builds them (see below); the diagram and this section describe the design.
5. **Topological Execution Graph**:
   - The audio graph is represented as a Directed Acyclic Graph (DAG).
   - Any link connection, disconnection, or rearrangement automatically re-computes the execution order via topological sort:
     $$\text{DAG} \rightarrow \text{Topological Order} \rightarrow [N_1, N_2, \dots, N_k]$$
   - Default graph (`DefaultSettingsFactory.DEFAULT_EDGE_CHAIN`) initializes with: $\text{Input} \rightarrow \text{Noise Gate} \rightarrow \text{Echo Cancellation} \rightarrow \text{High Pass} \rightarrow \text{Speech Gate} \rightarrow \text{AI Denoise} \rightarrow \text{Graphic EQ} \rightarrow \text{Limiter} \rightarrow \text{Compressor} \rightarrow \text{Output}$.
   - In every mode the passthrough stubs (`anc_input`, `anc_filter`) are locked (`RuntimeEnvironmentPolicy`): listed for the interface, not registered in the graph and refused by the API. A saved or imported file that names them loses them from the chain; the wiring is joined again around them and their stored values stay.
   - Under `--test-env` / `--implemented-only`, `denoise` is offered under **+ Add Filter** but not wired (`EnvironmentConstants.OPT_IN_NODES`), and the default chain becomes the implemented-only one: `input -> gate -> aec -> hpf -> speech_gate -> eq -> limiter -> comp -> output` (user-requested base flow, 2026-12-08, with `eq` since M14; the full workstation chain is `input -> gate -> aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp -> output`, with `denoise` directly after the speech gate since 2026-12-22. Before that: `comp` and `limiter` joined that chain in Schema V4 when M12 landed; `hpf` joined it when M10 landed on 2026-12-07 without a schema bump, so a fresh graph includes it while a saved V4 graph keeps its chain until `hpf` is added from **+ Add Filter**. `SettingsSchemaMigrator.V4_TEST_ENV_NODES` / `V4_TEST_ENV_EDGES` still describe the V3 → V4 upgrade target).

### 4.1 Basic vs. Advanced Mode Inheritance & Override Rules

The application provides two operational tiers: **Basic Mode** (safe, constrained macro-controls where users cannot mess up their audio) and **Advanced Mode** (full, deep control over low-level filter slopes, hysteresis, lookahead buffers, quantization precision, and frame hop sizes):

- **Global Scope (Settings page)**: When the user picks the mode on the Settings page and presses **OK**, it acts as a global master switch and applies to **all nodes across the entire pipeline**.
- **Local Scope (Individual Node Settings Dialog)**: If a user toggles the mode toggle inside an individual node's settings popup, that change applies **strictly and exclusively to that specific node instance**. Other nodes retain their existing individual or global mode configuration.

### 4.2 Hardware Report (`src/hardware`): Prototype (Task 21-007)

`HardwareReportService` reads processor, memory and graphics cards once per start on a thread of its own; neither the start nor the audio waits for it, and nothing leaves the computer. `GET /api/hardware` returns the parts, their classes, the tier and the warnings; `graphics` is `null` when nobody could look for cards, and `tier` is `null` when no part is known (the page says "Unknown"). The page shows them as **Your PC** and as the warning line in AI Denoise (`GUI_SPECIFICATION.md` section 6). Plan: [`m21_hardware_tier_plan.md`](./docs/plans/m21_hardware_tier_plan.md).

- **Tiers** (`PcTierJudge`): `budget` when processor, graphics and memory are all low, `high` when all three are high, else `mid`. A label only; it decides nothing. The class of a part comes from its name and the limits in `ChipLimitConstants`; graphics cards are ranked by AI inference.
- **Model fits** (`ModelFitJudge`): the speed AI Denoise measured when it loaded a model, else a guess from fast cores or card memory. Above 7 of 10 ms the model gets the warning `model_tight`, above 10 ms `model_too_slow`. Under 8 GB of memory the warning is `low_ram`. No warning changes or blocks a choice.
- **Only under Windows**: other systems report the number of threads, everything else is unknown and causes no warning.
- **Later**: Linux and macOS, a short processor test, a saved profile, simulated tiers and the other warnings of the plan.
- **AI Denoise device and model** (built, M16): chosen from what the computer really has (`InferenceDeviceCatalog`, `DenoiseHardwareAdvisor`), not from this tier; see `DSP_SPECIFICATION.md` section 4.

---

## 5. Audition & Monitoring Matrix (Interactive Solo Routing)

A signature capability of Simply Voice is the **Selection Audition Engine**: users can immediately hear and A/B test any part of the chain by simply clicking nodes in the graph editor.

### Audition Behavior Rules

| Selection State | Monitored Output Signal | Purpose |
| :--- | :--- | :--- |
| **Select `Input` Node** | The microphone after the `Input` node (its 5 Hz filter and gain); untouched is only `Microphone without filters` (chain mode without a node). | Immediate reference check / mic level check. |
| **Select `Output` Node** (Default) | Full graph processed output ($\text{All connected nodes}$). | Production output sent to virtual cable. |
| **Select a Single DSP Node** (e.g. `Noise Gate`) | $\text{Input} \rightarrow \text{Selected Node} \rightarrow \text{Monitor}$ | **Solo Audition**: Hear *only* the effect of that individual node in isolation. |
| **Shift-Click Multi-Selection** (e.g. `Gate` + `AI Denoise`) | $\text{Input} \rightarrow \text{Selected Nodes (in graph order)} \rightarrow \text{Monitor}$ | Audition sub-chains (e.g. test Gate + Denoise combo before adding EQ). |

### Real-Time Routing & WASAPI Loopback Reference Transport
- The DSP worker maintains two output targets:
  1. **Virtual Cable Output**: Always streams the complete Master Output graph to Discord/OBS/Games without interruption.
  2. **Local Monitor (Headphones)**: Streams the dynamically auditioned node or sub-chain with zero pops or clicks.
- If headphone monitoring is disabled, the audition state directly switches the preview to the active audition sub-graph.
- The clones for a new selection are built on the control thread (`AudioPipelineService.m_switch_audition`), which can load a detector model; only then does the DSP worker switch and crossfade, and the clones heard until then play the fade-out. Selecting and building clones reads the nodes from the compiled plan, without the graph's lock. When a clone cannot be built, the monitor plays the master output; the failure is reported once and the build is not tried again before a setting of the node changes or the selection is prepared again. An engine start resets the clones and restarts their worker threads with those of the graph nodes.
- **Far-End Speaker Loopback (`LoopbackReferenceService` + `IReferenceAwareNode`)**:
  - `src/audio/loopback_reference_service/loopback_reference_service.py` captures shared-mode Windows speaker audio via pure-`ctypes` Core Audio COM (`AUDCLNT_STREAMFLAGS_LOOPBACK`), applies ITU 6ch/8ch virtual-surround mono mixdown without stereo level dilution, resamples to $48\text{ kHz}$, and writes into an SPSC ring buffer trimmed strictly on the consumer thread (zero-filling non-blockingly when speakers are silent or disabled).
  - A lost capture (speaker unplugged or changed, another real speaker becoming the Windows default while `default` is chosen) is reopened by `LoopbackCaptureLink`, with a wait growing from 0.5 s to 5 s. While `default` is chosen it never captures a virtual cable, also not at the start; the status names the `reason`, also when a speaker does not answer in time; until then the state is `opening`. The echo canceller's live card shows it (`workstation/speakerCapture.ts`). A capture that Windows does not end holds up the next one for 10 s at most (`HELD_WAIT_MAX_S`).
  - `EngineBlockProcessor.m_process_block()` executes a **single non-blocking pop** per audio block and passes `far_end_reference` to `AudioPipelineService`, which broadcasts the same array cleanly to Master and `AuditionShadowPool` clones of `IReferenceAwareNode` (`EchoCancellationNode`).
  - `BrowserAudioMonitorPlayer` (`frontend/webapp/src/audio/BrowserAudioMonitorPlayer.ts`) uses a $48\text{ kHz}$ `AudioContext` + inline `MonitorRingProcessor` `AudioWorklet` circular ring buffer (with `AudioBufferSourceNode` fallback) for click-free continuous playback even on $96\text{ kHz}$ Windows audio devices.
  - REST endpoints: `GET /api/devices` exposes `playback_outputs`, `POST /api/audio/loopback` switches/toggles the loopback target (for scripts; the webapp sends only the node change), `PUT /api/nodes/<id>` executes atomic `m_apply_parameter_batch()` updates preserving shadow DSP filter states via in-place `m_sync_from()`, and `SpeakerCaptureSwitch.m_sync()` auto-arms capture iff `aec.m_is_loopback_required()` is true.

---

## 6. Telemetry & Per-Node Benchmarking

Each node execution is wrapped in a high-resolution timing harness:

$$\Delta t_{\text{node}} = t_{\text{end}} - t_{\text{start}} \quad (\text{via } \texttt{time.perf\_counter\_ns()})$$

The collector publishes a `PipelineTelemetryPacket` every `TelemetryConstants.EMIT_INTERVAL_MS` (the field names are the constants of `PipelineTelemetryKeys`):
- `timestamp_ns`: Monotonic time of the packet.
- `total_dsp_us`: Processing time of the block.
- `deadline_us`: Time the block may take ($T_{\text{deadline}} = \frac{N_{\text{samples}}}{f_s}$).
- `headroom_pct`: Share of the deadline that is left, `0` to `100`.
- `input_peak_dbfs`, `input_rms_dbfs`, `output_peak_dbfs`, `output_rms_dbfs`: The four levels of the pipeline.
- `node_metrics`: Mapping of node id to that node's execution time, levels (the loudest since the packet before), bypass state and own metrics.
- `overrun_count`, `underrun_count`: Cumulative counts of the ring buffers.
- `deadline_miss_count`: Cumulative count of blocks whose DSP time exceeded their deadline (spikes between the 10 Hz trace samples are therefore never lost).
- `max_dsp_us`: Slowest block of the last one to two seconds (tumbling 1 s windows, current and previous).
- `audition_label`: What the monitor plays.

---

## 6a. Live Telemetry Stream (M04, Server-Sent Events)

`GET /api/telemetry/stream` pushes the newest `PipelineTelemetryPacket` (the unchanged `/api/telemetry/snapshot` dictionary) at 30 Hz while a page is open, inside a versioned envelope `{"v":1,"seq","t_ns","data":{...}}` (the live spectrum has its own stream, section 6b).

- **Publisher**: `TelemetryStreamService` runs one daemon thread; it reads the collector through the read-only `ITelemetryPacketSource` (a non-consuming peek, so it coexists with the snapshot endpoint), skips duplicate `timestamp_ns`, serializes once (`SsePacketSerializer`) and broadcasts through `SseClientRegistry` into per-client `SseClientChannel` queues (capacity 2, drop-oldest, never blocking the publisher).
- **Clients**: one handler thread per connection (max 8, the 9th gets HTTP 503), `: ping` keep-alive every 15 s, 5 s socket write timeout drops stalled clients; `HttpControlServerService.m_stop` stops the stream first, which wakes every blocked handler.
- **Security**: no response of the server sends an `Access-Control-` header (`KD-014`), every `/api/*` route, the monitor stream and the recording downloads are checked by `HostOriginGuard`, and for the SSE streams: `HostOriginGuard` (allowed hostnames: `localhost`, `127.0.0.1`, `::1` and the configured `--http-host`) answers 403 for any other `Host`, an `Origin` that is another site or has another scheme or port than the server itself (a page of another local web server), or a `Sec-Fetch-Site` that is not the own page (so a LAN IP or machine name is refused unless it is the configured `--http-host`; the launcher prints a note when bound to all interfaces). The guard also protects `/api/debug/*`. Every answer carries `Content-Security-Policy: frame-ancestors 'none'` and `X-Content-Type-Options: nosniff`, so no other page can show the app in a frame.
- **Webapp**: `TelemetryStreamClient` opens one `EventSource` per page, closes it while the tab is hidden, applies packets at most once per animation frame, and falls back to the 160 ms snapshot poll after 3 errors (or at once when the server refuses the stream), retrying every 10 s.

---

## 6b. Live Spectrum (M15)

The data path of the live spectrum behind the equalizer curve:

```
audio thread
  -> AudioTapFanOut
  -> SpectrumTap (two ring buffers)
  -> SpectrumAnalyzerService (reads the tap through ISpectrumAudioReader)
  -> SpectrumStreamService
  -> GET /api/spectrum/stream
  -> second canvas behind the equalizer curve
```

- **Before**: the block offered just before `eq` in the same pass. No lookup in the graph, always aligned, safe while rewiring.
- **Fan-out**: the set of armed listeners is fixed at the start of a block, or a debug capture armed mid-block would start without `raw`. Each listener has its own `try`.
- **Ring buffers**: they drop the newest data when full. The reader takes equal amounts from both, keeps its own history, and flushes both after an overrun, a rate change or a start. `m_reset` is never called while armed.
- **Start and stop**: one lock around viewer count and thread, never taken by the thread; the old thread is joined before a new one starts.
- **Messages**: `{"v":1,"seq":n,"active":true,"freqs_hz":[...],"before_db":[...],"after_db":[...]}`. Frequencies are in every message, since a slow or second viewer would miss a single one. Both sides are always sent. Messages continue while inactive, so a closed popup is noticed at once.
- **Stale**: after the longer of 0.25 s and two blocks: a block can last 1 s at 8 kHz.
- **Failure**: when the picture cannot be computed, no message is sent and the error is logged once; it is not shown as silence.
- **Shared by all streams**: `BaseSseStreamService` and `SseStreamConstants` hold the headers, timing and queue size.

---

## 6c. Logging and Debug Probes (Task 4-003)

Two logging lanes, one log. Nothing in `src/` used `logging` before this task.

| Layer | API | Rules |
| :--- | :--- | :--- |
| Host (`src/api`, `src/audio`, `src/config`, `src/app`, `src/hardware`, `main.py`) | `RuntimeLog.s_Debug / s_Info / s_Warning / s_Error / s_Critical` (static, `src/diagnostics`) | Never from audio callbacks or `m_process` (short lock, allocates). |
| DSP libraries, control paths (parameter changes, reset, design maths, workers, CLI) | `DspLog.s_Debug..s_Critical` (`src/dsp_core`) forwarding to an `IDspLogSink` installed by the host (`RuntimeLogDspSink`), silent without a sink | A call that lands on the marked real-time thread is parked and delivered by the drain, without a stack. |
| DSP libraries, audio path (`m_process`, `m_process_core`, the callbacks of the audio engine and everything they call) | `DspLog.s_RtEvent(code, slot, first_value, second_value)` / `s_RtException(slot, exc)` into a preallocated ring (`DspEventRing`) | No locks, formatting or allocation; `tests/architecture/test_rt_logging_rule.py` (`RtLogCallScanner`) fails the build otherwise. |

`RuntimeLog` keeps entries in RAM (`RuntimeLogBuffer`, main list plus a staging list while a write runs), writes them in the standard logging text layout every 10 s from a daemon thread (`RuntimeLogFileWriter`, `debug_probes/logs/run-<utc>.log`, 10 MB x 5, created lazily), sorts each batch by time added, and makes the final push at graceful exit (`ApplicationLauncher.m_stop`, last). Without `--dev` only DEBUG, ERROR and CRITICAL are kept (with call stacks); `--dev` keeps everything and enables `/api/debug` status, log tail and mark. `EngineStatusProbe` (every 250 ms) and `DspEventDrain` turn audio-thread problems (node exceptions with full tracebacks, breaker trips, scratch reallocations, gate and speech-gate open/close edges) into log entries, each stamped with the time the event happened (not the drain time), rate-limited per (event, node). The probe also logs the engine and audio-device baseline at start (`engine baseline`, `audio devices`, `output sink <name>`), device changes, every output-sink underrun / overrun / hard skip / state change of the `HardwareOutputBus`, ring overruns and DSP deadline misses (count, worst block, headroom). Log timestamps carry the UTC offset (`2026-12-10 16:52:29.116+0100`) so they line up with the UTC `t` of the trace and the manifests, and the boot entry lists the library versions. Capture manifests include 30 s of log before the request and every capture writes a completion entry. `message`, `category` (and `component` for `DspLog`) are positional-only, so any field name is accepted except `exc`. With `--dev` or `--telemetry`, `ProcessLoadProbe` adds the process CPU share and garbage-collector pauses (a pause above 2 ms is logged because it can cause a deadline miss) and every trace line carries a `load` block.

`--telemetry` is **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**: it adds a 10 Hz telemetry trace and agent-requested bit-exact float32 captures (`DebugSampleCaptureService`, an `IAudioTapSink` offered the master-chain outputs; one allocation-free slice copy per tapped node while a capture is armed). Captures are your voice and room, stored unencrypted in the untracked `debug_probes/samples/`. See `CONTRIBUTING.md` (debugging with probes) and `docs/plans/m04_003_debug_probes_plan.md`.

---

## 6d. Visual Equalizer (M14)

`src/dsp_nodes/eq` designs nothing on the audio thread, and the browser computes no curve:

1. `EqNode` checks a parameter batch for consistency and hands the newest settings to `EqDesignWorker`. Its thread is
   a `WorkerThread`; when no thread is running, the caller designs.
2. `EqDesigner` draws the chosen curve (`dsp_math` interpolators) and fits bells and shelves to it
   (`EqGainFitter`, `EqSectionDesigner`); `EqRemovalDesigner` adds elliptic band-stops for removed bands.
3. `EqDesignSlot` publishes the design; `EqFilterBank` crossfades to it over 20 ms. The A/B audition copy
   reads the same slot.
4. `IResponseCurveNode.m_get_response_curve` reports the drawn and actual lines as a `ResponseCurve` (`EqResponseReporter` computes and
   keeps the newest report), which the API turns into JSON and adds to the node state as `response`.
5. A bypass fades through `FaultCoverCrossfader`, like in the other nodes.

**Preset library (Task 14-002).** `EqPresetCatalog` holds the built-in curves. Own presets and hidden built-in ones are in the section `eq_presets` of the settings file (schema 8). `EqPresetSectionReader` reads that section for loading and for import, `EqCurveImportRules` keeps an imported equalizer curve and its preset name together, `EqPresetRules` checks names and curves, and `EqPresetLibraryService` makes and saves every change in one step. `EqPresetController` serves it:

| Route | Action |
| :--- | :--- |
| `GET /api/eq/presets` | List the built-in and own presets |
| `POST /api/eq/presets` | Save a curve under a name |
| `PUT /api/eq/presets/<id>` | Rename an own preset, hide or show any preset except Flat |
| `DELETE /api/eq/presets/<id>` | Delete an own preset |

**Damaged settings.** Presets that cannot be read are left out, and the file is copied to `settings.damaged-presets.json`. A saved curve whose lists do not fit together starts flat with a warning, and the file is copied to `settings.damaged-equalizer.json`. Before a start removes a value that its node refuses, or replaces a wiring that the graph refuses, the file is copied to `settings.damaged-settings.json`, unless such a copy of it exists; a warning names the copy.

---

## 7. Virtual Audio Device Integration (Windows POC)

Built today (Task 21-002A): Simply Voice finds the virtual inputs that are already installed (`VirtualCableDetector`, section 2) and streams the processed `Hardware Microphone` audio into the one the user chooses. No output is chosen until then (`OutputRoutingSettings`). The user sets the matching virtual device (for VB-Audio Cable: `CABLE Output`) as the microphone in Discord / OBS / games.

### Automated Bundling Strategy: Planned (M21), not built
To satisfy the requirement that users should **not need to manually download or configure external software**:
1. **Bundled Driver Installer**: Package VB-Audio Cable's official silent driver setup executable (`VBCABLE_Setup_x64.exe -i -h`).
2. **Auto-Detection**: On startup the app looks for `"CABLE Input (VB-Audio Virtual Cable)"`.
   - If it is found, it is selected as the default output destination.
   - If not, a single-click "Install Virtual Audio Driver" button runs the bundled installer elevated (`runas`).

---

## 8. Multi-Instance Nodes & Custom Programmable Node API: Planned (M18, M19), not built

Today each node exists once, and `src/scripting` holds only a package description. The design:

### Multi-Instance Node Spawning
- Users are not restricted to a fixed single instance of each effect. Any number of existing nodes (e.g., two separate Graphic EQs, pre- and post-compressors, or multiple gates) can be spawned from the canvas context menu or toolbar.
- Each node receives a unique `node_id` (e.g., `eq_01`, `eq_02`) with isolated filter state histories and its own dedicated Node Settings Editor view.

### Custom Programmable Node API (`src/scripting/`)
Power users can write custom Python DSP nodes directly inside the application:
- **DSP Primitives Exposure**: User scripts receive access to pre-built, real-time safe DSP building blocks (`BiquadFilter`, `EnvelopeFollower`, `DelayLine`, `RfftAnalyzer`, `LevelDetector`).
- **Declarative UI Controls**: Scripts can declare UI controls in `setup(ctx)` (e.g. `ctx.add_slider("drive_db", 0.0, 24.0, 6.0)`), which automatically populate the node's Settings Editor tab.
- **Fault Isolation**: If a user script throws an exception or outputs `NaN`/`Inf`, the `CustomScriptNode` wrapper catches it, logs the traceback to the script console, and automatically falls back to clean audio passthrough without crashing the audio thread.

---

## 9. Model Context Protocol (MCP) Connector (`src/mcp/`): Planned (M20), not built

`src/mcp` holds only a package description. In the design Simply Voice has a built-in **MCP Server** that allows external AI assistants (Claude, Cursor, Antigravity, etc.) to inspect and control the audio pipeline in real time:
- **Tools**:
  - Graph manipulation: `get_graph_topology`, `spawn_node`, `remove_node`, `connect_nodes`, `set_audition_selection`.
  - Parameter tuning: `get_node_parameters`, `set_node_parameter`.
  - Live Scripting: `create_or_update_script_node` (lets an agent write custom DSP algorithms on the fly).
- **Resources / Telemetry**:
  - Live voice RTA spectrum summary, RMS/Peak levels, ambient noise floor profile, compressor gain reduction, and per-node microsecond latency.
- **Thread Safety**: All MCP tool invocations push lock-free command messages to the graph/UI controller queue, never blocking the real-time audio thread.

---

## 10. DSP Library Set & Dependency Rules

The DSP code is organised as a layered set of libraries so every formula and contract has exactly one home.

| Library | Responsibility | May import |
| :--- | :--- | :--- |
| `src/dsp_core` | Contracts (`AudioNode` with its guarded `m_process()` template + `m_apply_parameter_batch()`, `ServiceResult`, `StatusCode`, `TextEnum` (options read from text), `FloatParamSpec`, bypass contract `IBypassTransition` / `BypassAction` / `HardBypassSwitch`, capability interfaces `ICalibratable` / `ILoopbackConsumer` / `IReferenceAwareNode`), fault containment (`NodeFaultState`, `NodeFaultConstants`, `DspErrorText`), `NodeRegistry`, `NodeIds`, `NodeMeta` | nothing |
| `src/common` | General helpers without any audio in them: `WorkerThread` (one background thread that can be stopped and started without ever running twice; use it for every new background loop), `PeriodicWorker` (a `WorkerThread` that runs one step per interval), `FixedRateLoop` (a thread body that keeps a rate), `RuntimeEnvironmentMode` (full or test environment, in `enums.py`), `JsonNumber` (strict numbers from requests and files), `PresetCatalog` (preset lookup), `AtomicFileWriter`, `FileDigest`, `FileDigestCache`, `VerifiedFileFetcher` (download with a pinned SHA-256), `VisibleCommandRunner` and `ServiceActionCli` for the tools, `NodeIdNormalizer`, `RepositoryRoot`, `UtcClock` (the current time as text), `UrlPath` (the path of a request URL as routes match it) | `dsp_core` |
| `src/win32` | Windows calls through ctypes: `ComMethodCaller`, `GuidStruct`, `WindowsComApartmentScope`, `ProcessHandle`, `ProcessPowerThrottling`, `ProcessPriorityClass`, `AudioThreadPriority`, `ForegroundWindow`, `GlobalHotkeyListener`, `WindowMessage`, the DXGI and D3DKMT structures, `GraphicsKernel`, `NamedEvent`. Importing it is safe on every system | `dsp_core` |
| `src/dsp_math` | Constants, dB and time-constant conversion, `SampleSanitizer`, `LevelMeter`, `OnePoleSmoother`, `OnePoleRmsFollower`, `PeakLevelFollower`, smoothers and filters, FFT/STFT, resampler, `SubWindowMinimum`, `ScratchBuffer`, `ScratchBufferSet`, `SlidingWindowMin`, `CascadedBoxSmoother`, `TruePeakOversampler`, `KWeightingLoudnessMeter`, high-pass design and click-free time-varying filtering (`HighPassSosDesigner`, `SmoothedHighPassCascade`, `HighPassSlopeCrossfader`, `ParametricCrossfader` with a linear or raised-cosine curve), `SwitchableSosFilter` (base of the detector filters in the gate and compressor), click-free node bypass (`BypassCrossfader`), and parts for heavy filters: `DryWetMixer` (click-free mix when the processed signal comes late), `SilenceSleepController` (rest while only silence arrives), `LateHopMonitor` (compute times and misses). For the equalizer: curve interpolators (`ICurveInterpolator`, `CurveInterpolatorFactory`), `EqGainFitter`, `EqSectionDesigner`, `SosResponseEvaluator`. For dynamics: `SoftKneeCurve` (soft-knee gain reduction). For the spectrum: `BandPowerAnalyzer`, `BlendedBandAnalyzer`, `DecayBallistics` | `dsp_core` |
| `src/dsp_output_controls` | `GainStage`, `CeilingCap`, `HeadroomMeter`, `SafetyLimiter` (`ILevelStage`), `FaultFallbackStage` | `dsp_core`, `dsp_math` |
| `src/dsp_inference` | Model inference shared by nodes: `OnnxSessionHost` (CPU or DirectML), pinned model files (`ModelAssetCatalog`, `ModelAssetLocator`, `PinnedModelFetcher`), graphics adapter detection (`GpuAdapterProbe`), and the separate Inworld process (`HopChannelParent` in the app and `HopChannelChild` in the process, on one `HopChannelMemory`; `InworldHopHandler`, `InworldRuntimeLocator` with `IInworldRuntimeLocator` and `InworldRuntimeState`; `DelayedHopHandler` holds what the CUDA and Mac handlers share). It must load without SciPy, because the Inworld process has none, so `dsp_math` is out of bounds | `dsp_core`, `common`, `win32` |
| `src/dsp_nodes` | Node implementations and `DefaultNodeCatalog` (the single node list) | `dsp_core`, `dsp_math`, `dsp_output_controls`, `dsp_inference`, `common`, `win32` |
| `src/dsp_graph` | DAG compilation and pipeline execution with audition, plus `PipelineFaultSummary` node fault aggregation | `dsp_core`, `dsp_math` |
| `src/dsp_cli` | Offline runner: `py src/dsp_nodes/<node>/__init__.py -i in.wav -o out.wav -p settings.json [-r ref.wav]` | `dsp_core`, `dsp_math`, `dsp_nodes` |
| host (`src/api`, `src/app`, `src/audio`, `src/config`, `src/diagnostics`, `src/hardware`, `src/visualizer`, `main.py`) | HTTP API, device I/O, settings, telemetry, composition root | any library, but never concrete node classes |

**Separate Inworld process (M16).** The optional Inworld engine needs PyTorch and third-party GPU kernels, so it lives in its own environment (`.venv-inworld`, installed by `run.ps1 install-inworld`) and its own process. The app exchanges one 480-sample hop at a time over shared memory and two named events; a late or dead child is a failed hop, never a stalled audio thread. The process exits when the app does. It opens the NVIDIA card the user chose, not simply the first one.

**Devices for noise removal (M16).** `InferenceDeviceCatalog` (`src/dsp_inference`) lists the processor, every graphics card by a stable identity, an Intel NPU and the graphics part of a Mac. `DenoiseModelMatrix` holds the allowed model and device pairs. `onnxruntime-directml` stays the normal package; `run.ps1 install-npu` replaces it with `onnxruntime-windowsml` and lets Windows download Intel's part. On a Mac, Inworld runs through MLX on one thread of the app (`MlxInworldEngine`), because the shared-memory channel of the child process needs Windows; `py tools/inworld_runtime/__init__.py install` puts hash-checked files into `assets/models/inworld-mlx/`.

**State of a gate before a node (M16).** While the pipeline walks the chain, `ChainExecutor` (`src/dsp_graph`) passes the state of the nearest `IGateStateSource` and the delay in between to each `IUpstreamGateAware` node, without allocating. AI Denoise uses it to sleep while nobody speaks.

**Access to the settings.** `PipelineStateStoreService` guards the one settings document. A class that only looks at it takes `ISettingsReader`, one that changes it takes `ISettingsDocumentStore`, whose only write is `m_update_document`, and `m_hold_changes` keeps other writers out of a change that is live first; the changes themselves are functions of `SettingsDocumentEditor`. Only the start and stop of the app and the classes that replace the whole document take the store itself.

**Settings files across versions.** `SettingsSchemaMigrator` runs one `ISettingsUpgradeStep` class per schema version (`SettingsUpgradeV0` to `V7`, `CanvasLayoutUpgrader`, `SettingsUpgradeV9` to `V11`); each holds its own old values, and a released step is not changed again. `LocalJsonSettingsRepository` writes atomically and rotates `settings.json.bak`; its `SettingsFileLoader` finds the file to start with (settings file, backup, copies, defaults). When an older file is upgraded, whichever of them it is, the loader first keeps an untouched copy as `settings.v<schema>.json` (a second one gets the time in its name), because the rotating backup is overwritten by the second save. If that copy fails, it is tried again before each save, and the backup with the old text is not replaced until it is made. A file with a newer schema is renamed to `settings.v<schema>.json`, and the last file this version can read is used. Before a file is replaced or loaded with defaults for a part of it, the repository keeps it: a corrupt one as `settings.json.corrupt.<time>`, one with unusable parts as `settings.damaged-*.json`, one that another running copy has changed as `settings.changed-outside.json`. A settings file (or, when it is needed, its backup) that cannot be read, for example because another program holds it, is not treated as corrupt: the read is repeated, then the load or the save fails and every file stays as it is. After a failed load `PipelineStateStoreService` runs with the defaults and refuses every save until the next start. A backup with unusable content is renamed like the settings file before the defaults are used. `settings_status.notice` tells the page, which shows it once. The settings folder is `%LOCALAPPDATA%\SimplyVoice` on Windows and `~/.SimplyVoice` on Linux and macOS (`SettingsPathResolver`). A start with an empty one first copies the folder an earlier version used (`SettingsFolderMigrator`): outside Windows the operating system's `SimplyVoice` folder, else the folder of the former name `ResonantAudio`. The old folder is only read, and a failed copy removes what it wrote, keeps the run on the old folder and is logged. `--config-dir` and `SIMPLY_VOICE_CONFIG_DIR` get no copy.

**First-start question (M16).** `UsageProfileCatalog` and `UsageProfileService` (`src/config`) build a complete chain for eight ready-made setups; a node that is changed afterwards turns the saved choice into `SKIPPED`, which the page shows as "Custom" (`SettingsDocumentEditor.s_ChangeNode`). `ProfileController` serves `GET /api/profiles` and `POST /api/profiles/apply`; the profile passes the same checks as an imported settings file and is applied as one change. Sound devices and the chosen model and device stay.

**Card places (schema 9).** `CanvasLayoutConstants` holds the grid. `CanvasLayoutUpgrader` moves the cards of older settings apart for the larger cards. A layout that would overlap or be wider than the default window goes on the grid in signal order by `CanvasLayoutArranger`, which `UsageProfileService` uses too.

**One denoise model per session (M16).** `DenoiseSupervisor` (`src/app`) runs one non-daemon thread for the life of `main.py`. Every 2 s it asks the denoise node through `IFixedModelNode` what runs, shows the game-start warning (`GameWarningService`; a native window on its own thread, because Tk takes the focus from the game and can end the process), and restarts the whole app through `AppRestartService` (save, stop, start the same command line, leave) when the saved model or device is not the one that is loaded; the restart waits while a recording or a model download runs, or while that cannot be told; the status then says so. The game warning appears only while a demanding model runs on the card that the game uses. The thread is not a daemon because the main thread ends before the new process has started. `GET /api/state` carries `instance` (the process id), so an open page notices the restart and reloads its settings.

**Rules enforced by tests** (`tests/architecture/`): the import table above; no node package importing another node package (only `io_common` is shared, by `mic_input`, `virtual_output` and `passthrough`); nothing under `src/` importing `tools`, `tests`, `installer` or `main`; one class per file; unchanged public names of every node package; and host code importing no node class, no module that holds one and no whole node package. Other imports from node packages are not checked: API, app, settings and hardware code still import constants, parameter and telemetry keys, presets, enums and some helper classes from them, until the split into layers (`KD-079`). Nodes are built through `NodeRegistry`, and capability interfaces say what a node can do (`LoopbackTargetResolver` decides loopback capture; `ICalibratable` powers `/api/nodes/gate/calibrate`).

**Adding a node** touches the catalog, the settings and the web app: the checklist is in [`CONTRIBUTING.md`](./CONTRIBUTING.md#add-a-node).

**Testing layers**: unit tests per class, golden vectors (`tests/golden`; the cases are in `tests/golden/golden_vector_suite/`; add new ones with `python -m tests.golden.golden_recorder_cli --append`, and regenerate with `--record` only on an intentional behaviour change), per-library smoke tests (`pytest -m smoke`), integration smokes (`pytest -m integration`), architecture guards, HTTP API tests, and a GUI contract test (`tests/test_api/test_gui_contract.py`) asserting every `/api/...` path used by `frontend/webapp/src` is served by the backend.

---

## 11. Directory Structure

```
simply-voice/
├── README.md
├── GUI_SPECIFICATION.md
├── ARCHITECTURE.md
├── DSP_SPECIFICATION.md
├── POC_DEVELOPMENT_PLAN.md
├── MANUAL_TESTING_PLAN.md      # Hardware test cases + --test-env guide
├── KNOWN_DEFECTS.md            # Defect register (KD-, potential PD-) & deferred improvements
├── CHANGELOG.md
├── AGENTS.md                   # Binding agent/architecture rules
├── CONTRIBUTING.md
├── BACKLOG.md                  # Finished work whose manual tests were deferred
├── LICENSE                     # AGPL-3.0-or-later
├── LICENSING.md
├── THIRD_PARTY_NOTICES.md
├── requirements*.txt           # what to install: runtime, dev, pip, Intel NPU, Inworld (NVIDIA), Inworld (Mac, -mlx)
├── requirements*.lock          # the same at exact versions and checksums; setup, Docker and CI install from these
├── setup.ps1 / setup.sh        # programs, .venv, dependencies, model downloads, built pages
├── setup_parts/                # Sourced by them: what is missing, menu, package managers, Docker guide, new PATH
├── run.ps1 / run.sh            # Start (after a check of the web interface), restart, status and logs
├── requirements_hash.ps1 / .sh # Shared by the setup and run scripts: did the installed requirements change?
├── stop.ps1 / stop.sh
├── pyproject.toml              # Ruff / Pyrefly / pytest config
├── Dockerfile                  # webapp (Node.js) and base -> test / runtime stages; docs-deck (page, data, nginx)
├── docker-compose.yml          # app, app-test-env, tests, sca, docs-deck services
├── docker-compose.wslg.yml     # opt-in WSLg PulseAudio bridge (PULSE_SERVER + /mnt/wslg)
├── .github/workflows/tests.yml # CI: lint, Windows py3.12–3.14 required (3.15 + Ubuntu informational), docs drift, frontend
├── .githooks/                  # pre-commit gate, switched on by setup --dev
├── docker/                     # entrypoint, health check, PulseAudio settings, saving the chosen devices, web server of the deck
├── main.py                     # Entry point (starts the audio engine and the HTTP server)
├── frontend/
│   ├── shared/                 # @simply-voice/shared: Stylus tokens/mixins/base, axios HttpClient, shared Ra* SFCs
│   ├── webapp/                 # Vue 3 + Vite + TS + Stylus workstation UI + A/B review -> dist/ (HTTP static root, not in git)
│   └── docs-deck/              # 6-page Vue 3 architecture/UML/CFG/module deck -> docs/plans/; the Milestone page has
│                               #   a Plan tab rendering docs/deck_data/plans/<milestone>.json
├── docs/
│   ├── plans/                  # Plan documents (*.md), _legacy/ HTML decks; built, not in git: index.html, assets/, deck_data/
│   ├── deck_data/              # phases/milestones JSON, plans/<id>.json; generated, not in git: UML/module bundles, CFGs
│   ├── dsp_research/           # Research grounding (DOIs/URLs) required before a DSP plan
│   ├── releases/               # Release notes
│   ├── USER_STORIES.md         # Who the app is for
│   └── reviews/                # Code/plan review briefings
├── tools/
│   ├── docs_extractor/         # Strict-Python AST + per-function CFG extractor -> docs/deck_data/ (--bundles for the builder, --verify CI gate)
│   ├── frontend_builder/       # Builds the web interface and the docs deck when their sources changed (setup, start, CI)
│   ├── check_frontend_standards/ # NPM check:standards bridge
│   ├── model_fetcher/          # Command line of the explicit model downloads (ModelFetcherCli)
│   ├── lock_renewer/           # Writes requirements*.lock (exact versions and checksums) from the requirements*.txt files
│   ├── inworld_runtime/        # Installs the optional Inworld runtime (CUDA on Windows, MLX on a Mac)
│   ├── npu_runtime/            # Installs the optional Windows ML runtime for an Intel NPU
│   ├── runtime_install/        # Steps those installers share (RuntimeInstallSteps)
│   ├── run_probe/              # What run.sh asks of the running app (RunProbe)
│   └── stop_request/           # How run.ps1 asks the running app to end (StopRequest)
├── assets/models/              # Downloaded models (Silero VAD, denoise models; not committed)
├── tests/                      # unit, golden vectors, smoke, integration, architecture, API tests
│   ├── golden/                 # Deterministic golden-vector baseline (npz) and recorder
│   ├── smoke/                  # Per-library smoke tests on tests/samples/speaker_1_clean_48k.wav
│   ├── integration/            # Pipeline, CLI-chain equivalence, app-settings acceptance
│   ├── architecture/           # Standards validator: layering, one class per file, naming, returns, line limits
│   ├── validation/             # Real models and recordings, run by pytest -q; test_gate_labeled_corpus.py fails without the Silero model.
│   │                           #   Opt-in: the live Inworld test (RA_LIVE_GPU=1), the channel speed check (RA_SPEED_CHECK=1),
│   │                           #   what the real Windows says about the computer (RA_REAL_HARDWARE=1)
│   ├── support/                # Shared helpers (sample audio loader, API harnesses)
│   └── test_*/                 # Per-library unit tests (dsp_core, dsp_math, dsp_output_controls, dsp_graph, dsp_cli, ...)
├── installer/                  # Packaging placeholder (M21)
└── src/
    ├── __init__.py
    ├── enums.py                # PackageStatus, used by the package descriptors
    ├── app_metadata/           # AppMetadata: name and version of the application
    ├── package_info_base/      # PackageInfoBase: base of the package descriptors
    ├── version_constants/      # VersionConstants: the release version
    ├── api/                    # one class per directory: HttpControlServerService, SimplyVoiceHttpRequestHandler, ApiRouter, controllers (also denoise, model and profile), ModelDownloadService, SSE/stream services, HostOriginGuard, DebugController
    │   api_package_info, api_response_keys, api_route, api_route_constants, api_router, audio_stream_constants, audition_controller,
    │   base_api_controller, base_sse_stream_service, calibration_saver, calibration_saver_constants, controller_constants, deadline_socket_reader, debug_controller,
    │   debug_route_constants, denoise_controller, device_controller, engine_control_controller, engine_state_report, environment_report, eq_preset_controller, eq_preset_report, event_stream_responder, global_settings_controller, graph_controller,
    │   graph_topology_serializer, hardware_controller, health_controller, host_origin_guard, http_answer_sender,
    │   http_control_server_service, http_handler_dependencies, http_server_constants, http_status_mapper, i_recording_file_resolver,
    │   i_sse_stream_service, mime_type_catalog, model_controller,
    │   model_download_constants, model_download_record, model_download_service, model_download_source, monitor_stream_responder, node_controller, node_update_request, output_routing_constants, output_routing_controller,
    │   profile_controller, recording_audio_responder, recording_controller, request_body_reader, request_gate, simply_voice_http_request_handler, settings_controller,
    │   settings_layout_updater, socket_peer_probe, speaker_capture_switch, spectrum_stream_constants, spectrum_stream_service,
    │   sse_client_channel, sse_client_registry, sse_packet_serializer, sse_stream_constants, static_asset_service, telemetry_controller,
    │   telemetry_stream_constants, telemetry_stream_packet_keys, telemetry_stream_service, vad_health_reporter,
    │   vad_hook_broadcaster_service, vad_hook_constants, vad_hook_controller, wire_json_encoder
    ├── audio/                  # one class per directory: engine, devices, streams, loopback, recorder, hardware output bus, Float32WavFileWriter (debug captures)
    │   audio_device_info, audio_engine_config, audio_engine_constants, audio_engine_json_keys, audio_engine_service,
    │   audio_package_info, browser_audio_stream_service, browser_stream_constants,
    │   input_reconnect_constants, input_reconnect_pass, interrupted_take_restorer, reconnect_constants, reconnect_supervisor,
    │   command_executor_constants, device_constants, device_discovery_service, device_json_keys,
    │   drift_corrected_output_feed, dsp_error_tracker, dsp_worker_thread, dual_track_recorder_service, engine_block_processor, engine_config_change, float32_wav_file_writer, hardware_output_bus, hardware_output_stream_service,
    │   i_audio_backend_provider, i_audio_stream_factory, i_loopback_stream, i_loopback_stream_factory,
    │   i_managed_audio_stream, i_monitor_block_sink, i_node_command_executor, i_output_block_sink, i_reference_block_source, i_take_block_sink, loopback_device_info,
    │   loopback_capture_link, loopback_client_handles, loopback_clock_synchronizer, loopback_diagnostics, loopback_json_keys, loopback_packet,
    │   loopback_reference_service, loopback_sync_constants, loopback_target, loopback_target_controller, loopback_target_resolver,
    │   master_output_constants, microphone_link, output_cut_fader, output_sink_json_keys, output_sink_status, packet_timing_snapshot, pending_command,
    │   port_audio_library, recorder_constants, recording_library, recording_manifest, recording_manifest_keys, running_take,
    │   sound_device_backend_provider, sound_device_managed_stream, sound_device_stream_factory, take_finisher, track_level_accumulator, track_levels,
    │   virtual_cable_constants, virtual_cable_detector, wasapi_audio_client, wasapi_com_vtable_caller,
    │   wasapi_loopback_constants, wasapi_loopback_enumerator,
    │   wasapi_loopback_stream, wasapi_loopback_stream_factory, wasapi_mix_format, wasapi_prop_variant_struct,
    │   wasapi_property_key_struct, wasapi_render_endpoint,
    │   wasapi_silent_render_keeper, wav_track_writer, wave_format_ex_struct, wave_format_extensible_struct,
    │   worker_command_executor
    ├── dsp_core/               # one class per directory: contracts (AudioNode, ServiceResult, capability interfaces), NodeRegistry,
    │                           #   the fault circuit breaker, node bypass and the logging lanes and debug tap of section 6c (depends on nothing)
    │   audio_node, audio_node_constants, calibration_result, decoded_dsp_event, denoise_status, denoise_status_keys, display_decimals_constants, dsp_base_constants, dsp_component_registry, dsp_deferred_log_queue, dsp_error_text, dsp_event,
    │   dsp_event_catalog, dsp_event_ring, dsp_log, dsp_log_entry, float_param_spec, hard_bypass_switch,
    │   i_async_worker_node, i_audio_tap_sink, i_bypass_transition, i_calibratable, i_deferrable_design_node, i_denoise_status_source, i_echo_reduction_source,
    │   i_dsp_log_sink, i_fixed_model_node, i_gate_state_source, i_latency_reporting_node, i_linked_parameter_node, i_loopback_consumer,
    │   i_node_factory, i_node_parameter_rules, i_reference_aware_node, i_response_curve_node, response_curve, i_upstream_gate_aware, i_voice_activity_source, i_voice_model_host, i_prepared_design_node, i_prepared_voice_detector,
    │   model_speed_result, node_block_runner, node_fault_constants, node_fault_state, node_ids, node_meta, node_parameter_store, node_registry, node_registry_constants,
    │   node_telemetry, power_of_two, removed_settings_constants, sample_rate_range, service_result, service_result_keys, settings_version_constants, telemetry_keys, time_unit_constants, vad_status, vad_status_keys,
    │   voice_activity_event
    ├── dsp_math/               # one class per directory: the single source of DSP math: constants and conversions, level meter and
    │                           #   smoothing, filters, FFT/STFT, resampling and drift control, ring buffer, dynamics, bypass fade,
    │                           #   equalizer and spectrum maths (depends on dsp_core)
    │   audio_format_adapter, audio_hop_framer, b_spline_interpolator, band_power_analyzer, biquad_designer,
    │   biquad_sos_cascade, blended_band_analyzer, bypass_crossfader, cascaded_box_smoother, catmull_rom_interpolator,
    │   circular_arc_interpolator, circular_delay_line, clock_drift_constants, clock_drift_controller,
    │   consumer_phase_fill_estimator, curve_interpolator_factory, curve_knots, dc_blocker_filter, decay_ballistics, decoupled_gain_envelope,
    │   drift_pi_loop, dry_wet_mixer, dsp_constants, dsp_primitive_constants, dsp_unit_converter, dsp_value_validator,
    │   eq_gain_fitter, eq_section_designer, fading_delay_line, fault_cover_crossfader, fft_engine, fill_level_drift_controller, gap_level_holder, handle_spline_interpolator,
    │   high_pass_slope_crossfader, high_pass_sos_designer, i_curve_interpolator, i_value_glide, k_weighting_loudness_meter,
    │   k_weighting_sos_designer, late_hop_monitor, level_meter, mono_hop_framer,
    │   monotone_spline_interpolator, one_pole_rms_follower, one_pole_smoother, packet_timing_dll, parameter_smoother, parametric_crossfader, peak_level_follower,
    │   polyline_interpolator, polyphase_interpolator, polyphase_kernel_designer, program_release_envelope, resampled_hop_source, resampler_constants, ring_buffer_constants, ring_buffer_keys, ring_buffer_metrics, ring_copy,
    │   sample_fifo, sample_sanitizer, scratch_buffer, scratch_buffer_set, silence_sleep_controller, sliding_window_min, smoothed_high_pass_cascade, soft_knee_curve, soft_start_glide,
    │   sos_response_evaluator, spsc_ring_buffer, step_declicker, stft_frame_processor, streaming_resampler, sub_window_minimum,
    │   surround_downmix_constants, surround_downmixer,
    │   switchable_sos_filter, true_peak_oversampler, variable_rate_resampler, window_factory
    ├── dsp_inference/          # one class per directory: Model inference shared by nodes (section 10); no dsp_math, loads without SciPy
    │   delayed_hop_handler, gpu_adapter_info, gpu_adapter_probe, gpu_bus_locator, gpu_scheduling_priority,
    │   hop_channel_child, hop_channel_memory, hop_channel_parent, i_hop_handler, i_inworld_runtime_locator, inference_constants, inference_device_catalog,
    │   inference_device_info, inworld_child_main, inworld_child_process, inworld_hop_handler, inworld_runtime_locator,
    │   inworld_runtime_probe, inworld_runtime_state, mlx_hop_handler, mlx_runtime_locator, model_asset_catalog,
    │   model_asset_locator, model_asset_spec, npu_probe, onnx_session_host, pinned_model_fetcher,
    │   windows_ml_catalog
    ├── common/                 # one class per directory: General helpers without audio: threads, files, downloads, tool commands
    │   atomic_file_writer, file_digest, file_digest_cache, fixed_rate_loop, json_number, node_id_normalizer, periodic_worker, preset_catalog, repository_root,
    │   service_action_cli, url_path, utc_clock, verified_file_fetcher, visible_command_runner, worker_thread
    ├── win32/                  # one class per directory: Windows calls through ctypes; safe to import on every system
    │   audio_thread_priority, com_guard_constants, com_method_caller, com_task_memory, d3dkmt_open_adapter_struct,
    │   d3dkmt_query_adapter_struct, dxgi_adapter_desc_struct, foreground_window, global_hotkey_listener,
    │   computer_facts, graphics_kernel, guid_struct, memory_status_ex_struct, named_event, process_handle, process_power_throttling, process_priority_class, windows_com_apartment_scope
    ├── dsp_output_controls/    # one class per directory: level stages behind ILevelStage: gain, ceiling cap, headroom meter and safety limiter
    │   ceiling_cap, fault_fallback_stage, gain_stage, gain_stage_config, geometry_fade_sequencer, headroom_meter, i_level_stage,
    │   level_stage_constants, limiter_geometry_coordinator, limiter_scratch_bank, safety_limiter,
    │   safety_limiter_constants, smoothed_level_target
    ├── dsp_nodes/              # One package per node; each __init__.py is directly runnable (offline CLI); one class per sub-directory
    │   ├── aec/            # aec_constants, aec_param_keys, aec_parameter_config, aec_scratch_bank,
    │   │                          aec_settings, aec_telemetry_keys, bulk_delay_estimator, closed_loop_howl_suppressor,
    │   │                          delay_lock_supervisor, double_talk_detector, echo_cancellation_node,
    │   │                          echo_hop_processor, echo_hop_reading, gcc_phat_search, late_reverb_suppressor,
    │   │                          pbfdaf_echo_canceller, residual_echo_suppressor, shadow_weight_adapter,
    │   │                          spectral_post_filter_service, stationary_psd_tracker
    │   ├── gate/           # ambient_noise_floor_tracker, gate_block_processor, gate_block_reading, gate_constants,
    │   │                          gate_level_detector, gate_param_keys, gate_parameter_config,
    │   │                          gate_scratch_bank, gate_settings, gate_sidechain_filter, gate_telemetry_keys,
    │   │                          noise_gate_node, noise_gate_state_machine, room_noise_calibrator, start_noise_floor
    │   ├── compressor/     # compressor_ballistics_smoother, compressor_constants, compressor_engine,
    │   │                          compressor_level_detector, compressor_macro_mapper, compressor_node, compressor_param_keys,
    │   │                          compressor_parameter_config, compressor_preset_catalog, compressor_scratch_bank,
    │   │                          compressor_sidechain_filter, compressor_telemetry_keys,
    │   │                          effective_compressor_profile, upward_boost_computer, compressor_block_reading,
    │   │                          compressor_telemetry_publisher
    │   ├── limiter/        # limiter_constants, limiter_param_keys,
    │   │                          limiter_telemetry_keys, limiter_timing, limiter_parameter_config,
    │   │                          peak_limiter_node
    │   ├── highpass/       # high_pass_filter_node, hpf_constants, hpf_param_keys, hpf_parameter_config,
    │   │                          hpf_telemetry_keys
    │   ├── speech_gate/    detector_runner_host, detector_supply, gate_detector_settings, gate_fade_envelope, gate_output_stage, gate_scratch_buffers, heuristic_vad_runner, i_vad_runner_factory,
    │   │                          silero_vad_runner, speech_decision_engine, speech_delay_line, speech_gate_block_reading, speech_gate_constants, speech_gate_control,
    │   │                          speech_gate_event_ring, speech_gate_node, speech_gate_param_keys,
    │   │                          speech_gate_parameter_config, speech_gate_preset_catalog, speech_gate_state_machine,
    │   │                          speech_gate_status_reporter, speech_gate_telemetry_keys, speech_level_gate, speech_probability_smoother,
    │   │                          vad_edge_publisher, vad_inference_worker, vad_model_runner,
    │   │                          vad_runner_factory, prepared_detector_runner
    │   ├── mic_input/      # mic_input_node
    │   ├── virtual_output/ # virtual_output_node
    │   ├── io_common/      # io_level_node, io_node_constants, io_node_param_keys, io_node_telemetry_keys
    │   ├── passthrough/    # passthrough_audio_node, passthrough_constants
    │   ├── class_node_factory/, default_node_catalog/, catalog_entry/, node_parameter_rules/   # the single list of nodes (NodeRegistry entries)
    │   ├── denoise/        aligned_output_ring, denoise_constants, denoise_engine, denoise_engine_choice, denoise_engine_factory,
    │   │                          denoise_engine_loader, denoise_engine_planner, denoise_engine_qualifier,
    │   │                          denoise_engine_switch,
    │   │                          denoise_hardware_advisor, denoise_hop_runner, denoise_inference_worker, denoise_model_facts,
    │   │                          denoise_model_matrix,
    │   │                          denoise_node, denoise_output_check, denoise_param_keys, denoise_parameter_config,
    │   │                          denoise_preset_catalog, denoise_preview_copies, denoise_priority_controller,
    │   │                          denoise_rate_change, denoise_rest_controller,
    │   │                          denoise_speed_budget, denoise_speed_check, denoise_status_reporter, denoise_stream_aligner,
    │   │                          denoise_telemetry_keys, denoise_worker_lifecycle, dpdf_net_engine, engine_restart_limiter, fast_enhancer_engine,
    │   │                          i_denoise_engine_factory, i_denoise_engine_planner, inworld_engine, mlx_inworld_engine, onnx_hop_engine,
    │   │                          paired_hop_engine
    │   ├── eq/             # eq_band_layout, eq_constants, eq_design, eq_design_slot, eq_design_worker, eq_designer,
    │   │                          eq_filter_bank, eq_node, eq_param_keys, eq_parameter_config, eq_parameter_rules, eq_preset_catalog,
    │   │                          eq_removal_designer, eq_response_reporter, eq_settings, eq_voice_preset
    │   └── (planned: anc_input/, anc_filter/, custom_node/)
    ├── dsp_graph/              # one class per directory: the DAG (Kahn sort), pipeline execution with audition and crossfade, the
    │                           #   per-node circuit-breaker roll-up for /api/state and one audio tap for several listeners
    │   audio_graph_service, audio_pipeline_service, audio_tap_fan_out, audition_constants, audition_renderer, audition_selection,
    │   audition_shadow_pool, chain_delay, chain_executor, chain_membership_tracker, compiled_execution_plan, dsp_package_info, execution_plan_compiler, filter_message, graph_constants, graph_edge, graph_json_keys, i_node_graph_view,
    │   node_worker_supervisor, pipeline_block_output, pipeline_fault_summary, shadow_slot, voice_model_reloader, prepared_voice_model, shadow_clone_table, wiring_change_fader
    ├── dsp_cli/                # one class per directory: offline per-node runner (arguments, settings loader, WAV I/O, block renderer,
    │                           #   report writer)
    │   audio_clip, cli_argument_parser, cli_constants, cli_dsp_log_sink, cli_report_keys,
    │   cli_report_writer, cli_request, configured_node_factory, level_summary, node_cli_runner, node_settings, node_settings_loader,
    │   offline_block_renderer, render_result, wav_file_io
    ├── diagnostics/            # one class per directory: runtime log, probes, telemetry trace and debug captures (section 6c;
    │                           #   docs/plans/m04_003_debug_probes_plan.md; --telemetry is use-at-your-own-risk)
    │   api_action_logger, debug_directory_resolver, debug_retention_policy, debug_sample_capture_service,
    │   debug_sample_manifest, debug_sample_manifest_keys, debug_sample_store, deadline_watcher, device_facts_watcher,
    │   diagnostics_constants, diagnostics_options, diagnostics_package_info, dsp_event_drain, engine_state_watcher,
    │   engine_status_probe, first_error_log, i_engine_status_view, i_probe_watcher, logged_failure,
    │   output_sink_watcher, process_load_probe, process_load_sample, process_load_watcher,
    │   ring_watcher, runtime_log, runtime_log_buffer, runtime_log_dsp_sink, runtime_log_file_writer,
    │   runtime_log_flush_worker, runtime_log_formatter, runtime_log_record, runtime_log_tail_reader, telemetry_trace_recorder,
    │   unhandled_exception_hooks
    ├── hardware/               # one class per directory: parts of the computer, their tier and models that are too heavy (section 4.2)
    │   chip_limit, chip_limit_constants, hardware_constants, hardware_fact_reader, hardware_facts, hardware_package_info,
    │   hardware_report, hardware_report_builder, hardware_report_keys, hardware_report_service, hardware_warning,
    │   model_fit_judge, model_fit_result, pc_tier_judge, processor_facts
    ├── scripting/, mcp/        # placeholders that hold only package information (planned: sandbox API, MCP server):
    │                           #   scripting_package_info/, mcp_package_info/
    ├── app/                    # one class per directory: composition root, API wiring, start reports, denoise supervisor, app restart, game warning
    │   app_launch_options, app_package_info, app_restart_constants, app_restart_service, application_launcher,
    │   cli_argument_parser_service, console_notice, core_api_wiring, default_pipeline_catalog, denoise_api_wiring,
    │   denoise_node_lookup, denoise_status_publisher, denoise_supervisor, device_routing_parts,
    │   diagnostics_bootstrapper, game_activity_probe, game_warning_actions, game_warning_button, game_warning_constants,
    │   game_warning_message_handler, game_warning_painter, game_warning_policy, game_warning_service,
    │   game_warning_theme_constants,
    │   game_warning_window, graph_api_wiring, hardware_api_wiring, i_game_warning_window, launcher_constants, launch_storage_factory, main_entry_point,
    │   model_change_restarter, node_delay_estimate, node_delay_estimator, part_stopper, process_priority, real_time_preparer, running_game_detector, saved_settings_applier, settings_api_wiring, settings_parts, solved_warning_cleaner, sound_parts, spectrum_bootstrapper, speech_gate_api_wiring, start_failure_reporter, start_sequence,
    │   stop_signal_listener, voice_delay_reporter
    ├── config/                 # one class per directory:
    │   boolean_domain, canvas_layout_arranger, canvas_layout_constants, canvas_layout_upgrader, config_package_info, debounced_flush_timer, default_document_source, default_settings_factory, environment_constants, environment_json_keys,
    │   eq_curve_import_rules, eq_own_preset, eq_preset_library_constants, eq_preset_library_model, eq_preset_library_service,
    │   eq_preset_rules, eq_preset_section_reader,
    │   global_settings_model, global_settings_patch, graph_edge_parser, graph_edge_parser_constants, i_import_field_domain, i_settings_document_store, i_settings_reader, i_settings_repository, i_settings_upgrade_step, import_classification, import_domain_messages,
    │   import_field_domain, import_report_constants, import_report_json_keys, import_report_paths, import_value_classifier, list_domain, member_domain, number_range_domain, text_domain,
    │   in_memory_settings_repository, local_json_settings_repository, node_position2_d, node_settings_model,
    │   global_settings_apply_service, global_update_outcome, global_update_request, present_microphone, resolved_input_device, numeric_clamp_helper, output_routing_service, output_routing_settings, parsed_settings, pipeline_state_store_service, report_value_formatter, saved_eq_preset, saved_microphone_match,
    │   removed_detector_replacer, runtime_environment_policy, saved_input_device_resolver, saved_node_settings_applier, saved_parameter_cleaner, settings_answer_builder, settings_apply_service, settings_document_editor, settings_document_reader, settings_export_constants, settings_export_service, settings_file_content, settings_file_loader, settings_file_probe, settings_file_reader, settings_folder_migrator, settings_global_merger, settings_graph_checker, settings_graph_merger,
    │   settings_import_constants, settings_import_entry, settings_import_report, settings_import_service,
    │   settings_json_keys, settings_layout_merger, settings_load_outcome, settings_node_merger, settings_node_rules, settings_path_resolver, settings_runtime_hydrator,
    │   settings_save_outcome, settings_schema_constants, settings_schema_migrator, settings_sync_status, settings_upgrade_helper, settings_upgrade_v0, settings_upgrade_v1, settings_upgrade_v2, settings_upgrade_v3, settings_upgrade_v4, settings_upgrade_v5, settings_upgrade_v6, settings_upgrade_v7, settings_upgrade_v9, settings_upgrade_v10, settings_upgrade_v11, settings_value_domain_constants,
    │   settings_value_domain_resolver, settings_version_archive, state_store_constants, state_store_json_keys,
    │   storage_constants, tolerant_settings_loader, ui_window_settings, usage_profile_catalog,
    │   usage_profile_entry, usage_profile_service, user_settings_document
    └── visualizer/             # dsp_load_tracker, i_spectrum_audio_reader, i_spectrum_source, i_telemetry_packet_source, meter_ballistics_calculator, pipeline_telemetry_keys, pipeline_telemetry_packet, spectrum_analyzer_service, spectrum_constants, spectrum_frame, spectrum_tap, telemetry_collector_service, telemetry_constants, visualizer_package_info
```

> **Enforced Structure (2026 Standards Overhaul)**: Every class across `src/`, `tools/`, and `tests/support/` lives in its own `<class_snake_case>/<class_snake_case>.py` package (`500` lines hard / `250` soft), uses Extended Hungarian notation (`s_Upper`, `c_Upper`, `m_snake`, `__m_snake`), returns explicit non-`None` typed outputs, and enforces `docstring` + `try...except...finally` guards. Frontend code strictly allows `vue`, `lodash`/`lodash-es` and `axios`, with `.ra-*` / `.is-*` / `.has-*` BEM Stylus classes (`#id` selectors forbidden in `.styl`). Validated continuously by `tests/architecture/` (`test_dependencies.py`, `test_module_layout.py`, `test_standards.py`, `test_docs_sync.py`).

---

### Built pages (`tools/frontend_builder/`)

The web interface and the documentation deck are build outputs: git ignores them, and setup, every start, CI and the Docker image make them from the sources.

| Class | Job |
| :--- | :--- |
| `BuildTarget` | What one build reads and writes: `s_Webapp()` and `s_Deck()` |
| `SourceFingerprint` | SHA-256 over names and contents of the sources; line endings and leftovers of editors do not count, so Windows and Linux agree |
| `BuildStamp` | `build-stamp.json` inside the build: that fingerprint and the files of the build. A missing file counts as a change |
| `NodeTools`, `NpmPackages` | Node.js of the version in `frontend/webapp/package.json`; `npm ci` only for a new `package-lock.json` or another kind of computer, never through a link |
| `OutputSwap` | The new build is made in `frontend/.build/` and renamed into place; a failed or interrupted swap puts the old build back |
| `BuildLock` | A lock of the operating system: two starts at once build once, and a crash leaves no lock behind |
| `FrontendBuilder`, `FrontendBuilderCli` | Exit code 0: ready, 1: no build at all (the start stops and names the setup command), 3: failed, the earlier build is used (the start warns and goes on) |

The check of the web interface needs only Python's standard library and takes well under a second. The deck also depends on every Python source, because its diagrams come from them; `run` refreshes it at the lowest priority after the app answers.

## 12. Cross-Reference Documentation

- For interactive UI components, geometric pin sockets, adaptive docking, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For mathematical formulations, transfer functions, and algorithms: see [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md).
- For development milestones and implementation checklists: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).
- For known hardware defects & deferred improvements: see [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- For the M09 + stabilization review handoff notes: see [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md).
- For agent pair-programming rules: see [`AGENTS.md`](./AGENTS.md).
