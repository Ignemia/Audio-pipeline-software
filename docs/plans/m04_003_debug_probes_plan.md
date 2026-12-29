# M04 Task 4-003 Plan v1.2: Developer Debug Probes (Static Runtime Log, DSP-Layer Logging & Agent-Requested Sample Capture)

> **Status: Implemented 2026-12-10** (automated gate green; manual Test Case 24 pending on hardware). Approved as v1.2 (agent_memory 20261210-020/021/023). See Deviations.
>
> **Parent plan**: [`m04_telemetry_stream_plan.md`](./m04_telemetry_stream_plan.md) v3.0. Built after M04 S5; reuses `HostOriginGuard`, `ITelemetryPacketSource` and the handler ClassVar injection from S1-S4.
>
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m04&tab=plan` (data: `docs/deck_data/plans/m04_t4003.json`).

## 0. Requirement Recap
User, 2026-12-10: *"add logging into a runtime file and agent request sample collection into an untracked directory ... if I as the developer/user start the application with `--dev` and/or `--telemetry` agent can get specialized runtime logs of actions and record samples used for debugging"*. Logging design (user, revised): *"a single static logging class / module that will have severities as public static methods ... when the flag --dev is not triggered it will only output errors and debug level logs (including callstacks) ... If the flag is present we just log everything in standard logging format with asynchronous dump and clear for memory every 10s ... Last log push will be at the graceful exit"*. Telemetry: *"well documented as 'safety not guaranteed' and 'use at your own risk'"*.

Today the app has no logging at all (no `logging` import in `src/`; only `print` in the launcher; HTTP request logging is suppressed by `log_message`). An agent debugging a live issue cannot see which actions the user took, what the engine did, or what each node actually output.

| Mode | Kept | Written |
|---|---|---|
| no flags | DEBUG, ERROR, CRITICAL (with call stacks) | every 10 s and at exit, only if something was logged |
| `--dev` | every severity | same, plus `/api/debug` status/tail/mark (tail and mark force a sync) |
| `--telemetry` | adds the 10 Hz trace and on-request captures | **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK** |

Layout on disk (untracked):
```
debug_probes/
  logs/run-<ts>.log[.1-.4]       # RuntimeLog, standard text format, 10 MB x 5
  telemetry/run-<ts>.jsonl       # --telemetry, 10 Hz
  samples/<ts>-<label>/{raw.wav, gate.wav, ..., manifest.json}   # --telemetry, on request
```
Example entries:
```
2026-12-10 21:04:05.123+0100 INFO     [http-7] NODE src.api.simply_voice_http_request_handler:118 __m_handle_api_dispatch - PUT /api/nodes/gate 200 (1.8 ms) | body={"thresh": -30.0}
2026-12-10 21:04:07.990+0100 ERROR    [dsp-health] ENGINE src.diagnostics.engine_status_probe:96 m_poll_once - new DSP error in node 'gate' | count=3 last='ValueError: ...'
    File "src/diagnostics/engine_status_probe/engine_status_probe.py", line 96, in m_poll_once
    ...
```
Usage from any host-layer class: `RuntimeLog.s_Error("Failed to open input stream", RuntimeEventCategory.DEVICE, exc=exc, device=name)`.

Agent API (only with a flag; loopback/same-origin only): `GET /api/debug/status`, `GET /api/debug/log/tail[/<lines>]`, `POST /api/debug/mark {note}` (`--dev`); `POST /api/debug/samples {taps, seconds, label}`, `GET /api/debug/samples[/<capture_id>]` (`--telemetry`).

**DSP libraries (v1.2).** The libraries may not import `src/diagnostics`, so they get their own facade in `dsp_core`, two lanes:

| Where | Call | Path to the log |
|---|---|---|
| control paths (set_parameter, reset, sample-rate change, design maths, calibration, workers, CLI) | `DspLog.s_Warning("HPF design clamped Q", "highpass", q=q, fs=fs)` | installed sink -> `RuntimeLog` (same filter) |
| inside `m_process` (audio thread) | `DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, old, new)`; node exceptions automatically via `AudioNode` | preallocated ring -> drain every 250 ms -> `RuntimeLog` |

Example: `2026-12-10 21:05:01.250+0100 ERROR    [dsp-health] DSP gate - exception in m_process (failure #1) | node=gate` followed by the full traceback from the node.

## 1. Execution & Threading Model
- Any host thread: RuntimeLog.s_* captures the stack (when needed) outside the lock, then one short lock to stamp and append to RAM. Never from the audio callback.
- Log flush thread (always): wakes every 10 s (earlier at 20 000 records or on CRITICAL), drains main while new entries go to staging, sorts, formats, writes, clears, moves staging back. s_Shutdown performs the last push.
- Audio thread: one `m_is_armed()` bool read per block; when a capture is armed, a slice copy per tapped node into preallocated arrays.
- Engine status probe thread (always, 4 Hz): diffs engine getters; DSP errors always logged, transitions only with --dev.
- Trace thread (`--telemetry`, 10 Hz) and capture writer thread (`--telemetry`, polls every 50 ms).
- HTTP handler threads: time API dispatches and log them; serve `/api/debug/*`.
- DSP worker thread: marks itself real-time once per block; may call only s_RtEvent / s_RtException (enforced by RtLogCallScanner); lane-B calls that reach it anyway are parked.
- Drain: runs inside the engine status probe thread every 250 ms and on every RuntimeLog sync/shutdown, so DSP entries reach the file with the next 10 s sync.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `DiagnosticsConstants` | constants | **new** | diagnostics | `src/diagnostics/diagnostics_constants/diagnostics_constants.py` |
| `RuntimeEventCategory` | enum | **new** | diagnostics | `src/diagnostics/enums.py` |
| `SampleCaptureState` | enum | **new** | diagnostics | `src/diagnostics/enums.py` |
| `RuntimeLogSeverity` | enum | **new** | diagnostics | `src/diagnostics/enums.py` |
| `RuntimeLog` | class | **new** | diagnostics | `src/diagnostics/runtime_log/runtime_log.py` |
| `RuntimeLogRecord` | class | **new** | diagnostics | `src/diagnostics/runtime_log_record/runtime_log_record.py` |
| `RuntimeLogBuffer` | class | **new** | diagnostics | `src/diagnostics/runtime_log_buffer/runtime_log_buffer.py` |
| `RuntimeLogFormatter` | class | **new** | diagnostics | `src/diagnostics/runtime_log_formatter/runtime_log_formatter.py` |
| `RuntimeLogFileWriter` | class | **new** | diagnostics | `src/diagnostics/runtime_log_file_writer/runtime_log_file_writer.py` |
| `DspLogSeverity` | enum | **new** | dsp_core | `src/dsp_core/enums.py` |
| `IDspLogSink` | interface | **new** | dsp_core | `src/dsp_core/i_dsp_log_sink/i_dsp_log_sink.py` |
| `DspComponentRegistry` | class | **new** | dsp_core | `src/dsp_core/dsp_component_registry/dsp_component_registry.py` |
| `DspLog` | class | **new** | dsp_core | `src/dsp_core/dsp_log/dsp_log.py` |
| `DebugDirectoryResolver` | class | **new** | diagnostics | `src/diagnostics/debug_directory_resolver/debug_directory_resolver.py` |
| `DiagnosticsOptions` | class | **new** | diagnostics | `src/diagnostics/diagnostics_options/diagnostics_options.py` |
| `RuntimeEventCategorizer` | class | **new** | diagnostics | `src/diagnostics/runtime_event_categorizer/runtime_event_categorizer.py` |
| `RuntimeLogTailReader` | class | **new** | diagnostics | `src/diagnostics/runtime_log_tail_reader/runtime_log_tail_reader.py` |
| `IEngineStatusView` | interface | **new** | diagnostics | `src/diagnostics/i_engine_status_view/i_engine_status_view.py` |
| `EngineStatusProbe` | class | **new** | diagnostics | `src/diagnostics/engine_status_probe/engine_status_probe.py` |
| `TelemetryTraceRecorder` | class | **new** | diagnostics | `src/diagnostics/telemetry_trace_recorder/telemetry_trace_recorder.py` |
| `IAudioTapSink` | interface | **new** | dsp_core | `src/dsp_core/i_audio_tap_sink/i_audio_tap_sink.py` |
| `AudioPipelineService` | class | edit | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `DspEventCode` | enum | **new** | dsp_core | `src/dsp_core/enums.py` |
| `DspEventCatalog` | constants | **new** | dsp_core | `src/dsp_core/dsp_event_catalog/dsp_event_catalog.py` |
| `DspEventRing` | class | **new** | dsp_core | `src/dsp_core/dsp_event_ring/dsp_event_ring.py` |
| `DspObjectRing` | class | **new** | dsp_core | `src/dsp_core/dsp_object_ring/dsp_object_ring.py` |
| `AudioNode` | class | edit | dsp_core | `src/dsp_core/audio_node/audio_node.py` |
| `ScratchBuffer` | class | edit | dsp_math | `src/dsp_math/scratch_buffer/scratch_buffer.py` |
| `RuntimeLogDspSink` | class | **new** | diagnostics | `src/diagnostics/runtime_log_dsp_sink/runtime_log_dsp_sink.py` |
| `DspEventDrain` | class | **new** | diagnostics | `src/diagnostics/dsp_event_drain/dsp_event_drain.py` |
| `CliDspLogSink` | class | **new** | dsp_cli | `src/dsp_cli/cli_dsp_log_sink/cli_dsp_log_sink.py` |
| `RtLogCallScanner` | class | **new** | architecture | `tests/architecture/standards_validator/rt_log_call_scanner/rt_log_call_scanner.py` |
| `Float32WavFileWriter` | class | **new** | audio | `src/audio/float32_wav_file_writer/float32_wav_file_writer.py` |
| `DebugSampleManifest` | class | **new** | diagnostics | `src/diagnostics/debug_sample_manifest/debug_sample_manifest.py` |
| `DebugRetentionPolicy` | class | **new** | diagnostics | `src/diagnostics/debug_retention_policy/debug_retention_policy.py` |
| `DebugSampleCaptureService` | class | **new** | diagnostics | `src/diagnostics/debug_sample_capture_service/debug_sample_capture_service.py` |
| `DebugController` | class | **new** | api | `src/api/debug_controller/debug_controller.py` |
| `SimplyVoiceHttpRequestHandler` | class | edit | api | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py` |
| `AppLaunchOptions` | class | edit | app | `src/app/app_launch_options/app_launch_options.py` |
| `CliArgumentParserService` | class | edit | app | `src/app/cli_argument_parser_service/cli_argument_parser_service.py` |
| `DiagnosticsBootstrapper` | class | **new** | app | `src/app/diagnostics_bootstrapper/diagnostics_bootstrapper.py` |
| `ApplicationLauncher` | class | edit | app | `src/app/application_launcher/application_launcher.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class DiagnosticsConstants
  class RuntimeEventCategory
  class SampleCaptureState
  class RuntimeLogSeverity
  class RuntimeLog
  class RuntimeLogRecord
  class RuntimeLogBuffer
  class RuntimeLogFormatter
  class RuntimeLogFileWriter
  class DspLogSeverity
  class IDspLogSink
  class DspComponentRegistry
  class DspLog
  class DebugDirectoryResolver
  class DiagnosticsOptions
  class RuntimeEventCategorizer
  class RuntimeLogTailReader
  class IEngineStatusView
  class EngineStatusProbe
  class TelemetryTraceRecorder
  class IAudioTapSink
  class AudioPipelineService
  class DspEventCode
  class DspEventCatalog
  class DspEventRing
  class DspObjectRing
  class AudioNode
  class ScratchBuffer
  class RuntimeLogDspSink
  class DspEventDrain
  class CliDspLogSink
  class RtLogCallScanner
  class Float32WavFileWriter
  class DebugSampleManifest
  class DebugRetentionPolicy
  class DebugSampleCaptureService
  class DebugController
  class SimplyVoiceHttpRequestHandler
  class AppLaunchOptions
  class CliArgumentParserService
  class DiagnosticsBootstrapper
  class ApplicationLauncher
  IAudioTapSink <|.. DebugSampleCaptureService
  AudioPipelineService ..> IAudioTapSink
  EngineStatusProbe ..> IEngineStatusView
  DebugSampleCaptureService ..> Float32WavFileWriter
  DebugSampleCaptureService *-- DebugSampleManifest
  DebugSampleCaptureService ..> DebugRetentionPolicy
  DebugSampleCaptureService ..> TelemetryTraceRecorder
  DebugSampleCaptureService ..> RuntimeLogTailReader
  DebugController ..> DebugSampleCaptureService
  DebugController ..> RuntimeLogTailReader
  SimplyVoiceHttpRequestHandler ..> RuntimeEventCategorizer
  DebugSampleManifest ..> SampleCaptureState
  DebugDirectoryResolver ..> DiagnosticsConstants
  DiagnosticsBootstrapper *-- DiagnosticsOptions
  DiagnosticsBootstrapper ..> DebugDirectoryResolver
  DiagnosticsBootstrapper *-- EngineStatusProbe
  DiagnosticsBootstrapper *-- TelemetryTraceRecorder
  DiagnosticsBootstrapper *-- DebugSampleCaptureService
  DiagnosticsBootstrapper *-- DebugController
  DiagnosticsBootstrapper ..> AppLaunchOptions
  CliArgumentParserService ..> AppLaunchOptions
  ApplicationLauncher *-- DiagnosticsBootstrapper
  RuntimeLog *-- RuntimeLogBuffer
  RuntimeLog ..> RuntimeLogFormatter
  RuntimeLog *-- RuntimeLogFileWriter
  RuntimeLog ..> RuntimeLogSeverity
  RuntimeLog ..> RuntimeEventCategory
  RuntimeLogBuffer *-- RuntimeLogRecord
  RuntimeLogFormatter ..> RuntimeLogRecord
  SimplyVoiceHttpRequestHandler ..> RuntimeLog
  EngineStatusProbe ..> RuntimeLog
  DebugController ..> RuntimeLog
  DebugSampleCaptureService ..> RuntimeLog
  DiagnosticsBootstrapper ..> RuntimeLog
  DspLog ..> IDspLogSink
  DspLog *-- DspEventRing
  DspLog *-- DspObjectRing
  DspLog *-- DspComponentRegistry
  DspLog ..> DspLogSeverity
  DspLog ..> DspEventCode
  DspEventCatalog ..> DspEventCode
  AudioNode ..> DspLog
  ScratchBuffer ..> DspLog
  AudioPipelineService ..> DspLog
  IDspLogSink <|.. RuntimeLogDspSink
  RuntimeLogDspSink ..> RuntimeLog
  IDspLogSink <|.. CliDspLogSink
  CliDspLogSink ..> DspEventCatalog
  DspEventDrain ..> DspLog
  DspEventDrain ..> DspEventCatalog
  DspEventDrain ..> RuntimeLog
  EngineStatusProbe ..> DspEventDrain
  DiagnosticsBootstrapper *-- RuntimeLogDspSink
  DiagnosticsBootstrapper *-- DspEventDrain
```

## 4. Signatures

### `DiagnosticsConstants` (new, diagnostics)
Flags, directory names, caps and rates of the debug probes.

- FLAG_DEV = '--dev', FLAG_TELEMETRY = '--telemetry', FLAG_DEBUG_DIR = '--debug-dir'
- ENV_DEBUG_DIR = 'SIMPLY_VOICE_DEBUG_DIR', DEFAULT_DIR_NAME = 'debug_probes'
- LOGS_SUBDIR = 'logs', TELEMETRY_SUBDIR = 'telemetry', SAMPLES_SUBDIR = 'samples'
- TRACE_RATE_HZ = 10.0, TRACE_MAX_BYTES = 52_428_800, TRACE_RECENT_CAPACITY = 3100 (was 300; capture limit plus 10 s, `KD-035`)
- CAPTURE_MIN_SECONDS = 1.0, CAPTURE_MAX_SECONDS = 300.0 (was 30.0), CAPTURE_MAX_TAPS = 8, CAPTURE_RAW_TAP_ID = 'raw', CAPTURE_TIMEOUT_MARGIN_S = 5.0, CAPTURE_POLL_S = 0.05
- SAMPLES_MAX_TOTAL_BYTES = 524_288_000, TAIL_DEFAULT_LINES = 200, TAIL_MAX_LINES = 2000, ENGINE_PROBE_INTERVAL_S = 0.25
- UNLOGGED_GET_ROUTES = ('/api/telemetry/snapshot', '/api/telemetry/stream/status', '/api/debug/status', '/api/debug/log/tail')
- FLUSH_INTERVAL_S = 10.0, BUFFER_CAPACITY = 100_000, EARLY_FLUSH_THRESHOLD = 20_000, STACK_MAX_FRAMES = 16
- LOG_MAX_BYTES = 10_485_760, LOG_BACKUP_COUNT = 4 (5 files), FIELD_MAX_CHARS = 4096
- TELEMETRY_RISK_NOTICE = 'EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK' (console banner, --help, /api/debug/status, every manifest)
- RT_EVENT_MAX_PER_S = 10 per (code, slot)

### `RuntimeEventCategory` (new, diagnostics)
StrEnum of action-log categories.

- GENERAL, LIFECYCLE, API, SETTINGS, GRAPH, NODE, AUDITION, DEVICE, ENGINE, RECORDING, PROBE, DSP

### `SampleCaptureState` (new, diagnostics)
StrEnum of a capture's lifecycle.

- ARMED, WRITING, DONE, FAILED

### `RuntimeLogSeverity` (new, diagnostics)
IntEnum with the stdlib logging values: DEBUG = 10, INFO = 20, WARNING = 30, ERROR = 40, CRITICAL = 50.

- ALWAYS_ON (no --dev) = {DEBUG, ERROR, CRITICAL}; --dev = every severity

### `RuntimeLog` (new, diagnostics)
The single static logging facade every host-layer class calls (no instances, no injection). Without --dev only DEBUG, ERROR and CRITICAL are kept, each with a call stack; INFO and WARNING return immediately. With --dev every severity is kept. Records live in RAM (RuntimeLogBuffer) and a daemon thread writes them every 10 s in the standard logging text format; the final write happens in s_Shutdown at graceful exit. Never call it from audio callbacks or m_process (it takes a short lock and allocates).

- __c_dev_mode: bool
- __c_buffer: RuntimeLogBuffer
- __c_writer: RuntimeLogFileWriter | None
- __c_flush_thread: threading.Thread | None
- __c_wake: threading.Event
- __c_stop: threading.Event
- `s_Debug(message: str, category: RuntimeEventCategory = RuntimeEventCategory.GENERAL, **fields: object) -> bool`: Always kept; records the caller's stack (max STACK_MAX_FRAMES).
- `s_Info(message: str, category: RuntimeEventCategory = RuntimeEventCategory.GENERAL, **fields: object) -> bool`: Kept only with --dev.
- `s_Warning(message: str, category: RuntimeEventCategory = RuntimeEventCategory.GENERAL, **fields: object) -> bool`: Kept only with --dev.
- `s_Error(message: str, category: RuntimeEventCategory = RuntimeEventCategory.GENERAL, exc: BaseException | None = None, **fields: object) -> bool`: Always kept; traceback of exc, else the caller's stack.
- `s_Critical(message: str, category: RuntimeEventCategory = RuntimeEventCategory.GENERAL, exc: BaseException | None = None, **fields: object) -> bool`: Always kept; also wakes the flush thread at once.
- `s_IsEnabled(severity: RuntimeLogSeverity) -> bool`: Cheap check so callers can skip building expensive messages.
- `s_Configure(dev_mode: bool, logs_dir: Path, flush_interval_s: float = FLUSH_INTERVAL_S) -> ServiceResult[Path]`: Called first by the launcher; before it every call returns False and keeps nothing.
- `s_Start() -> bool`: Start the flush thread, install sys.excepthook / threading.excepthook (unhandled exceptions -> s_Critical), register atexit safety net.
- `s_Flush() -> ServiceResult[int]`: Synchronous write of everything buffered (log tail, mark, capture manifests, shutdown); returns records written.
- `s_Shutdown() -> ServiceResult[int]`: Stop the thread, final flush, restore hooks; called last in ApplicationLauncher.m_stop (graceful exit).
- `s_GetStatusDict() -> dict[str, object]`: dev_mode, log path, buffered, staged, dropped, last flush time.
- `c_FlushLoop() -> bool`: Thread body: wait(FLUSH_INTERVAL_S or early wake) -> drain -> sort -> format -> write -> end drain.

### `RuntimeLogRecord` (new, diagnostics)
One immutable log entry (__slots__). seq and both timestamps are stamped inside the buffer lock, so buffer order equals time order.

- seq: int
- wall_ns: int (time.time_ns)
- mono_ns: int (time.perf_counter_ns)
- severity: RuntimeLogSeverity
- category: RuntimeEventCategory
- thread_name: str
- location: str (module:line function)
- message: str
- fields: dict[str, object]
- stack: tuple[str, ...]
- `m_sort_key() -> tuple[int, int]`: (mono_ns, seq).

### `RuntimeLogBuffer` (new, diagnostics)
RAM storage with the user's staging scheme: a main list and a temporary staging list behind one short lock. While a write is in progress new records go to staging; when the write succeeds the written records are cleared and staging becomes the new main list; when it fails the batch is kept for the next sync. Output batches are sorted by time added.

- main: list[RuntimeLogRecord]
- staging: list[RuntimeLogRecord]
- writing: bool
- capacity: int
- dropped: int
- `m_append(severity, category, thread_name, location, message, fields, stack) -> bool`: Stamp seq/wall_ns/mono_ns under the lock; append to staging when writing else main; at capacity drop DEBUG/INFO/WARNING (count) but always accept ERROR/CRITICAL; returns True when the early-flush threshold is reached.
- `m_begin_drain() -> list[RuntimeLogRecord]`: writing = True; return main sorted by m_sort_key (main stays in RAM until the write succeeds).
- `m_end_drain(written_ok: bool) -> int`: OK: main = staging, staging = []; failed: main = batch + staging (retry next sync); writing = False; returns records cleared.
- `m_get_counts() -> tuple[int, int, int]`: (buffered, staged, dropped) for status.

### `RuntimeLogFormatter` (new, diagnostics)
Standard logging text layout (same field order as logging's '%(asctime)s %(levelname)-8s [%(threadName)s] %(name)s: %(message)s'), plus category, location and key=value fields; stack lines follow indented by four spaces.

- LINE = '{asctime}.{msecs:03d} {levelname:<8} [{thread}] {category} {location} - {message}{fields}'
- `s_FormatRecord(record: RuntimeLogRecord) -> str`: One record (multi-line when it has a stack).
- `s_FormatBatch(records: Sequence[RuntimeLogRecord]) -> str`: Records joined with newlines.

### `RuntimeLogFileWriter` (new, diagnostics)
Appends formatted batches to logs/run-<UTC yyyymmdd-HHMMSS>.log. The file is created lazily on the first non-empty batch (a clean run without --dev creates nothing). Rotates at LOG_MAX_BYTES to run-<ts>.1.log ... keeping LOG_BACKUP_COUNT parts; flush + os.fsync after each batch.

- `m_configure(logs_dir: Path, run_stamp: str) -> bool`: No filesystem access yet.
- `m_write_batch(text: str) -> ServiceResult[int]`: Create on first use, append, rotate, fsync; bytes written.
- `m_get_path() -> Path | None`: Current part, None before the first write.

### `DspLogSeverity` (new, dsp_core)
IntEnum mirroring RuntimeLogSeverity (DEBUG 10 ... CRITICAL 50) so the DSP libraries never import the host package.

- DEBUG, INFO, WARNING, ERROR, CRITICAL

### `IDspLogSink` (new, dsp_core)
Port the application (or the offline CLI) installs to receive DSP-library log entries.

- `m_is_enabled(severity: DspLogSeverity) -> bool`: Lets DspLog skip building messages that would be filtered.
- `m_write(severity: DspLogSeverity, component: str, message: str, exc: BaseException | None, fields: Mapping[str, object], stack_skip: int) -> bool`: Deliver one entry; stack_skip drops the DspLog frames from captured stacks.

### `DspComponentRegistry` (new, dsp_core)
Maps component names (node ids, 'dsp_graph', 'scratch') to small int slots for real-time events. Registration happens on control threads (node construction); lookups by slot happen on the drain thread. Shadow clones share their node id's slot.

- MAX_COMPONENTS = 256
- `m_register(name: str) -> int`: Existing or new slot; -1 when full.
- `m_get_name(slot: int) -> str`: '?' for unknown slots.

### `DspLog` (new, dsp_core)
Static logging facade for every DSP library (dsp_core, dsp_math, dsp_output_controls, dsp_nodes, dsp_graph, dsp_cli). Lane B: s_Debug..s_Critical forward to the installed IDspLogSink (no sink -> no-op, so libraries stay silent when used standalone). When called on the thread marked real-time (e.g. a parameter command applied between blocks), the entry is not forwarded there: the message is kept in a bounded `DspDeferredLogQueue` and forwarded later, without a stack (V3). Lane C: s_RtEvent / s_RtException write into preallocated rings and never lock, format or create arrays.

- __c_sink: IDspLogSink | None = None
- __c_rt_thread_ident: int = 0
- __c_events: DspEventRing
- __c_objects: DspObjectRing
- __c_components: DspComponentRegistry
- `s_Debug(message: str, component: str = '', **fields: object) -> bool`: Lane B.
- `s_Info(message: str, component: str = '', **fields: object) -> bool`: Lane B.
- `s_Warning(message: str, component: str = '', **fields: object) -> bool`: Lane B.
- `s_Error(message: str, component: str = '', exc: BaseException | None = None, **fields: object) -> bool`: Lane B.
- `s_Critical(message: str, component: str = '', exc: BaseException | None = None, **fields: object) -> bool`: Lane B.
- `s_IsEnabled(severity: DspLogSeverity) -> bool`: False without a sink.
- `s_InstallSink(sink: IDspLogSink | None) -> bool`: Called once by DiagnosticsBootstrapper or the CLI; None uninstalls.
- `s_RegisterComponent(name: str) -> int`: Slot for lane C (AudioNode.__init__ registers its node id).
- `s_MarkRealtimeThread() -> bool`: Called at the top of AudioPipelineService.m_process_block; one get_ident() compare per block.
- `s_RtEvent(code: DspEventCode, slot: int, a: float = 0.0, b: float = 0.0) -> bool`: Lane C: one record into DspEventRing; False (and counted) when full.
- `s_RtException(slot: int, exc: BaseException) -> bool`: Lane C: keeps a reference to the caught exception in DspObjectRing plus a NODE_EXCEPTION event; the traceback is formatted later on the drain thread.
- `s_GetEventRing() -> DspEventRing`: Consumer access for the drain.
- `s_GetObjectRing() -> DspObjectRing`: Consumer access for the drain.
- `s_GetComponents() -> DspComponentRegistry`: Slot -> name for the drain.

### `DebugDirectoryResolver` (new, diagnostics)
Resolves the probe root with the same priority as SettingsPathResolver: --debug-dir > SIMPLY_VOICE_DEBUG_DIR > <repo>/debug_probes; logs/ is created lazily by RuntimeLogFileWriter on the first write; telemetry/ and samples/ only with --telemetry.

- `s_Resolve(cli_dir: Path | None, env: Mapping[str, str], repo_root: Path) -> Path`: Pick the root; no filesystem access.
- `s_EnsureLayout(root: Path) -> ServiceResult[Path]`: mkdir the three subdirectories; ERROR result if not writable.

### `DiagnosticsOptions` (new, diagnostics)
Immutable probe switches derived from AppLaunchOptions.

- dev_enabled: bool
- telemetry_enabled: bool
- root_dir: Path
- `m_is_dev_enabled() -> bool`: --dev given.
- `m_is_telemetry_enabled() -> bool`: --telemetry given.
- `m_is_any_enabled() -> bool`: Either flag.
- `m_get_root_dir() -> Path`: Resolved probe root.
- `m_to_status_dict() -> dict[str, object]`: For GET /api/debug/status.

### `RuntimeEventCategorizer` (new, diagnostics)
Maps an API path to a category: /api/settings, /api/layout, /api/global -> SETTINGS; /api/nodes -> NODE; /api/graph -> GRAPH; /api/audition -> AUDITION; /api/devices, /api/output-routing, /api/monitor -> DEVICE; /api/recordings -> RECORDING; /api/debug -> PROBE; else API.

- `s_FromApiPath(path: str) -> RuntimeEventCategory`: Prefix table lookup.
- `s_IsLogged(method: str, path: str) -> bool`: False only for GETs on UNLOGGED_GET_ROUTES (polling noise).

### `RuntimeLogTailReader` (new, diagnostics)
Reads the newest lines of the text log backwards in 64 KB blocks (multi-line stack entries kept whole), never the whole file. Callers run RuntimeLog.s_Flush() first.

- `s_ReadTail(path: Path, lines: int, category: RuntimeEventCategory | None = None) -> ServiceResult[list[str]]`: Last N entries, optionally one category.
- `s_ReadWindow(path: Path, start_wall_ns: int, end_wall_ns: int, max_lines: int) -> ServiceResult[list[str]]`: Entries whose timestamp lies in the window (capture manifests).

### `IEngineStatusView` (new, diagnostics)
typing.Protocol over the engine's existing public getters, so AudioEngineService (498 lines) is not edited.

- `m_get_status() -> AudioEngineStatus`: 
- `m_get_config() -> AudioEngineConfig`: 
- `m_get_dsp_error_count() -> int`: 
- `m_get_last_dsp_error() -> str`: 
- `m_get_ring_metrics() -> dict[str, RingBufferMetrics]`: 
- `m_is_loopback_armed() -> bool`: 

### `EngineStatusProbe` (new, diagnostics)
Daemon thread (every 250 ms, always on, also without flags) diffing IEngineStatusView snapshots: new DSP errors -> RuntimeLog.s_Error (always written); status, config/device, loopback and ring overrun/underrun changes -> s_Info / s_Warning (written only with --dev). Gives audio-thread visibility with zero audio-thread code. Each poll also runs DspEventDrain.m_drain_once.

- `m_start() -> bool`: 
- `m_stop() -> bool`: Join within 1 s.
- `m_poll_once() -> int`: One diff pass; returns events logged (unit-testable without the thread).

### `TelemetryTraceRecorder` (new, diagnostics)
Daemon thread at 10 Hz reading ITelemetryPacketSource.m_pop_latest, skipping unchanged timestamp_ns, appending {t, mono_ns, data} lines to telemetry/run-<ts>.jsonl (stops writing at TRACE_MAX_BYTES and logs a PROBE warning) and keeping the last TRACE_RECENT_CAPACITY (3100) packets in a deque for capture manifests.

- `m_start() -> bool`: 
- `m_stop() -> bool`: 
- `m_poll_once(now_ns: int) -> bool`: One read/write pass (tests inject the clock).
- `m_get_recent_packets(since_mono_ns: int) -> list[dict[str, object]]`: Copy of buffered packets newer than the mark.
- `m_get_trace_path() -> Path | None`: 

### `IAudioTapSink` (new, dsp_core)
Audio-thread sink for post-node blocks. Implementations must not allocate, lock or block.

- `m_is_armed() -> bool`: Plain bool read; checked once per block before any per-node work.
- `m_offer(tap_id: str, block: np.ndarray) -> bool`: Copy into preallocated storage if tap_id is armed.

### `AudioPipelineService` (edit, dsp_graph)
Holds an `AudioTapFanOut` of tap sinks and passes it to Pipeline_Evaluate_Chain for the master chain only (never shadow/audition chains) while a sink is armed; offers raw_input as tap 'raw' first. Pipeline_Evaluate_Chain (utils.py) gains tap: IAudioTapSink | None = None and calls tap.m_offer(node.m_get_node_id(), signal) after each node when armed. m_process_block also calls DspLog.s_MarkRealtimeThread() first.

- __m_taps: AudioTapFanOut
- `m_add_tap_sink(sink: IAudioTapSink) -> bool`: Added at boot by DiagnosticsBootstrapper (and by SpectrumBootstrapper for M15).
- `m_remove_tap_sink(sink: IAudioTapSink) -> bool`: Stop offering audio to this sink.

### `DspEventCode` (new, dsp_core)
IntEnum of real-time event codes, append-only. Wired: NODE_EXCEPTION, NODE_TRIPPED, SCRATCH_REALLOCATED and the gate edge events. Nodes add codes when they adopt lane C (examples for later tasks: LIMITER_CEILING_HIT, AEC_DIVERGENCE_RESET, VAD_RESULT_LATE).

- NODE_EXCEPTION = 1, NODE_TRIPPED = 2, SCRATCH_REALLOCATED = 3, GATE_OPENED = 4, GATE_CLOSED = 5, SPEECH_GATE_OPENED = 6, SPEECH_GATE_CLOSED = 7

### `DspEventCatalog` (new, dsp_core)
Pure data next to the codes: code -> (DspLogSeverity, message template using a and b). Shared by the host drain and the CLI so both render events identically; a test requires an entry for every code.

- NODE_EXCEPTION: (ERROR, 'exception in m_process (failure #{a:.0f})')
- NODE_TRIPPED: (ERROR, 'circuit breaker tripped after {a:.0f} consecutive failures, node bypassed')
- SCRATCH_REALLOCATED: (INFO, 'scratch buffer grew {a:.0f} -> {b:.0f} samples on the audio thread')
- GATE_OPENED, GATE_CLOSED: (INFO, input level and open threshold)
- SPEECH_GATE_OPENED, SPEECH_GATE_CLOSED: (INFO, speech probability and input level)
- `s_Get(code: DspEventCode) -> tuple[DspLogSeverity, str]`: Unknown codes -> (WARNING, 'unknown DSP event {code}').

### `DspEventRing` (new, dsp_core)
Single-producer (the DSP worker thread) / single-consumer (the drain thread) ring of fixed-size numeric records in preallocated NumPy arrays; the producer writes the payload first and publishes by advancing the write index. No locks, no arrays created after construction.

- CAPACITY = 4096 (power of two)
- codes: int16[]
- slots: int16[]
- a: float64[]
- b: float64[]
- t_ns: int64[]
- write_index: int
- read_index: int
- dropped: int
- `m_push(code: int, slot: int, a: float, b: float, t_ns: int) -> bool`: Producer; full -> dropped += 1, False.
- `m_drain(max_items: int) -> list[tuple[int, int, float, float, int]]`: Consumer; allocates freely (host thread).
- `m_get_dropped() -> int`: 

### `DspObjectRing` (new, dsp_core)
Preallocated list of 256 object slots holding references the producer already owns (caught exceptions, deferred lane-B entries). Storing a reference does not create new objects; the consumer formats and clears the slot.

- CAPACITY = 256
- slots: list[object | None]
- `m_put(obj: object) -> int`: Producer; slot index or -1 when the slot is still occupied (dropped, counted).
- `m_take(index: int) -> object | None`: Consumer; returns and clears.

### `AudioNode` (edit, dsp_core)
__init__ registers its node id (m_log_slot). The existing except branch of m_process calls DspLog.s_RtException(self.m_log_slot, exc) and, when NodeFaultState.m_record_failure returns True, DspLog.s_RtEvent(NODE_TRIPPED, slot, consecutive). No change on the success path, so golden vectors stay byte-identical. File is 443 lines; about 8 added.

- m_log_slot: int

### `ScratchBuffer` (edit, dsp_math)
s_Ensure emits SCRATCH_REALLOCATED (old length, new length) on its existing allocate branch, turning hidden audio-thread allocations into visible warnings.


### `RuntimeLogDspSink` (new, diagnostics)
IDspLogSink adapter: forwards to RuntimeLog.s_* with category DSP and the component as a field, so the --dev severity filter applies unchanged.

- `m_is_enabled(severity: DspLogSeverity) -> bool`: RuntimeLog.s_IsEnabled of the mapped severity.
- `m_write(severity, component, message, exc, fields, stack_skip) -> bool`: Map and forward.

### `DspEventDrain` (new, diagnostics)
Called by EngineStatusProbe every 250 ms (and by RuntimeLog.s_Flush / s_Shutdown): drains both rings, renders events through DspEventCatalog and the component names, formats full tracebacks of parked exceptions, forwards deferred messages, rate-limits each (code, slot) to RT_EVENT_MAX_PER_S with one 'suppressed N similar events' line, and logs ring drops as WARNING.

- RT_EVENT_MAX_PER_S = 10
- `m_drain_once(now_ns: int) -> int`: Entries written to RuntimeLog.
- `m_get_counts() -> dict[str, int]`: drained, suppressed, dropped (for /api/debug/status).

### `CliDspLogSink` (new, dsp_cli)
Offline runner sink: prints lane-B entries to stderr (WARNING+ by default, everything with --verbose) and, after each rendered block, drains the rings through DspEventCatalog (the offline render is not real-time, so this is safe).

- `m_write(severity, component, message, exc, fields, stack_skip) -> bool`: 
- `m_drain_events() -> int`: Called by the block renderer after each block.

### `RtLogCallScanner` (new, architecture)
AST rule: inside m_process / m_process_core and every same-class method reachable from them through self.<method>() calls, calls to DspLog.s_Debug..s_Critical (and any RuntimeLog.s_*) are violations; only s_RtEvent / s_RtException are allowed.

- `m_scan_file(path: Path) -> list[str]`: Violation messages 'file:line method -> call'.

### `Float32WavFileWriter` (new, audio)
Writes mono IEEE-float WAV (format tag 3, fmt size 18, fact chunk) with struct, so captures are bit-exact (WavTrackWriter is PCM16 pairs).

- `s_Write(path: Path, samples: np.ndarray, sample_rate: int) -> ServiceResult[int]`: Atomic write via .tmp + replace; returns frames written.

### `DebugSampleManifest` (new, diagnostics)
Data record of one capture, persisted as manifest.json next to the WAVs.

- capture_id: str (<UTC ts>-<label slug>)
- label: str
- state: SampleCaptureState
- created_utc: str
- seconds: float
- sample_rate: int
- taps: tuple[str, ...]
- frames_written: dict[str, int]
- context: dict[str, object] (settings document, graph order, node params, engine config at request time)
- telemetry: list[dict[str, object]]
- log_excerpt: list[str]
- error: str
- warning: str = TELEMETRY_RISK_NOTICE
- `m_to_dict() -> dict[str, object]`: 
- `s_FromDict(data: Mapping[str, object]) -> ServiceResult[DebugSampleManifest]`: 

### `DebugRetentionPolicy` (new, diagnostics)
Keeps samples/ under SAMPLES_MAX_TOTAL_BYTES by deleting whole capture directories, oldest first, never the active one.

- `s_Enforce(samples_dir: Path, max_bytes: int, keep_id: str | None) -> ServiceResult[int]`: Returns bytes freed.

### `DebugSampleCaptureService` (new, diagnostics)
Single-flight on-request capture implementing IAudioTapSink. The control thread allocates one float32 array per tap (seconds x sample_rate), then sets the armed flag last; the audio thread copies slices into those arrays and flips a per-tap done flag; a writer thread polls every 50 ms, writes <tap>.wav + manifest.json, attaches recent telemetry and the log window (RuntimeLog.s_Flush, then RuntimeLogTailReader.s_ReadWindow), then enforces retention. Times out to FAILED after seconds + 5 s (engine stopped).

- armed: bool
- buffers: dict[str, np.ndarray]
- positions: dict[str, int]
- active: DebugSampleManifest | None
- `m_request_capture(taps: Sequence[str], seconds: float, label: str, known_taps: frozenset[str], sample_rate: int, context: dict[str, object]) -> ServiceResult[DebugSampleManifest]`: Validate (known tap ids incl. 'raw', 1-300 s (`CAPTURE_MIN_SECONDS` to `CAPTURE_MAX_SECONDS`), <= 8 taps, none active -> else WARNING/ERROR), allocate, arm.
- `m_is_armed() -> bool`: IAudioTapSink.
- `m_offer(tap_id: str, block: np.ndarray) -> bool`: IAudioTapSink; slice copy only.
- `m_get_capture(capture_id: str) -> ServiceResult[DebugSampleManifest]`: Active or on-disk manifest.
- `m_list_captures() -> list[DebugSampleManifest]`: Newest first, from samples/*/manifest.json.
- `m_start() -> bool`: Writer thread.
- `m_stop() -> bool`: Disarm, finish or fail the active capture, join.

### `DebugController` (new, api)
Registers /api/debug/* only for enabled probes (otherwise the router 404s). Builds capture context from PipelineStateStoreService.m_get_state_dict, the active plan's node ids and AudioEngineConfig.m_to_dict.

- `m_register_routes(router: ApiRouter) -> bool`: GET status (any flag); GET log/tail, GET log/tail/<lines>, POST mark (--dev); POST samples, GET samples, GET samples/<capture_id> (--telemetry).
- `m_get_status() -> ServiceResult[dict[str, object]]`: Flags, RuntimeLog.s_GetStatusDict(), trace path, active capture, samples bytes, allowed hosts, and telemetry_warning = TELEMETRY_RISK_NOTICE when --telemetry is on.
- `m_get_log_tail(lines: int) -> ServiceResult[dict[str, object]]`: RuntimeLog.s_Flush() first, then the tail (clamped to TAIL_MAX_LINES).
- `m_post_mark(payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: RuntimeLog.s_Info('mark: <note>', PROBE) then s_Flush (reproduction boundaries).
- `m_post_capture(payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: {taps, seconds, label} -> 202-style OK with capture_id.
- `m_list_captures() -> ServiceResult[dict[str, object]]`: 
- `m_get_capture(capture_id: str) -> ServiceResult[dict[str, object]]`: 

### `SimplyVoiceHttpRequestHandler` (edit, api)
__m_handle_api_dispatch times each dispatch and calls RuntimeLog.s_Info('<METHOD> <path> <status> (<ms> ms)', category=RuntimeEventCategorizer.s_FromApiPath(path), body=..., message=...) when s_IsLogged; any 5xx also goes to RuntimeLog.s_Error (always written). /api/debug/* goes through HostOriginGuard (403). No new ClassVar: the log is static.


### `AppLaunchOptions` (edit, app)
Adds dev_mode: bool = False, telemetry_trace: bool = False, debug_dir: Path | None = None and their getters.

- `m_is_dev_mode() -> bool`: 
- `m_is_telemetry_trace() -> bool`: 
- `m_get_debug_dir() -> Path | None`: 

### `CliArgumentParserService` (edit, app)
Adds long-only flags --dev (store_true; 'log every severity'), --telemetry (store_true; help text starts with '[EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK]') and --debug-dir PATH.


### `DiagnosticsBootstrapper` (new, app)
Builds and owns the probes from AppLaunchOptions so the launcher gains ~20 lines: RuntimeLog.s_Configure(dev_mode, logs_dir) + s_Start (always), EngineStatusProbe (always), and with --telemetry the trace recorder, capture service (added as a tap sink of the pipeline) and a multi-line stderr banner with TELEMETRY_RISK_NOTICE plus RuntimeLog.s_Warning; DebugController routes when any flag is set; boot facts (version, python, platform, flags, devices, http host/port) logged with s_Info. Installs RuntimeLogDspSink via DspLog.s_InstallSink and wires DspEventDrain into EngineStatusProbe (always on, like the log).

- `m_build(options: AppLaunchOptions, telemetry: ITelemetryPacketSource, engine: IEngineStatusView, pipeline: AudioPipelineService) -> ServiceResult[DiagnosticsOptions]`: Create objects; nothing on disk when no flag.
- `m_register_routes(router: ApiRouter, state_store: PipelineStateStoreService, guard: HostOriginGuard) -> bool`: 
- `m_start() -> bool`: Start probe threads; print one console line per active probe with its path.
- `m_stop() -> bool`: Stop capture, trace and probe; RuntimeLog.s_Shutdown() is the very last call (final log push).

### `ApplicationLauncher` (edit, app)
Constructs DiagnosticsBootstrapper first (so boot errors are logged), starts it in m_start and stops it last in m_stop, which also runs on SIGINT/SIGTERM via m_signal_handler; atexit is only the safety net.


## 5. Constants & Parameters
| Constant | Value | Unit | Rationale |
|---|---|---|---|
| FLUSH_INTERVAL_S | 10 | s | user |
| BUFFER_CAPACITY | 100 000 | records | RAM bound; only non-errors dropped |
| EARLY_FLUSH_THRESHOLD | 20 000 | records | bursts |
| STACK_MAX_FRAMES | 16 | frames | DEBUG/ERROR stacks |
| FIELD_MAX_CHARS | 4096 | chars | bounded entries |
| LOG_MAX_BYTES x files | 10 MB x 5 | - | D3 |
| TRACE_RATE_HZ | 10 | Hz | EBU minimum meter rate; small files |
| TRACE_MAX_BYTES | 50 MB | - | per run |
| CAPTURE seconds | 1-300 (was 1-30 until 2026-12-13) | s | D3 |
| CAPTURE_MAX_TAPS | 8 | taps | max ~46 MB RAM at 48 kHz |
| SAMPLES_MAX_TOTAL_BYTES | 500 MB | - | D3 |
| ENGINE_PROBE_INTERVAL_S | 0.25 | s | transitions visible within a quarter second |
| TAIL lines | 200 default / 2000 max | lines | bounded responses |
| DspEventRing CAPACITY | 4096 | events | ~1 s of worst-case bursts at 4 Hz drain |
| DspObjectRing CAPACITY | 256 | objects | exceptions and deferred messages |
| RT_EVENT_MAX_PER_S | 10 | per (code, node) | flood control |

## 6.1 Sequence: Log sync every 10 s with staging
```mermaid
sequenceDiagram
  participant SimplyVoiceHttpRequestHandler
  participant RuntimeLog
  participant RuntimeLogBuffer
  participant RuntimeLogFormatter
  participant RuntimeLogFileWriter
  SimplyVoiceHttpRequestHandler->>RuntimeLog: s_Info('PUT /api/nodes/gate 200 (1.8 ms)', NODE, body=...)
  Note over RuntimeLog: skipped without --dev
  RuntimeLog->>RuntimeLogBuffer: m_append(...)
  Note over RuntimeLogBuffer: stamp seq + time under lock -> main
  RuntimeLog->>RuntimeLogBuffer: m_begin_drain()
  Note over RuntimeLogBuffer: flush thread, every 10 s; writing = True
  SimplyVoiceHttpRequestHandler->>RuntimeLog: s_Error(...) during the write
  Note over RuntimeLog: goes to staging
  RuntimeLog->>RuntimeLogFormatter: s_FormatBatch(sorted batch)
  Note over RuntimeLogFormatter: time order
  RuntimeLog->>RuntimeLogFileWriter: m_write_batch(text)
  Note over RuntimeLogFileWriter: lazy create, rotate, fsync
  RuntimeLog->>RuntimeLogBuffer: m_end_drain(ok)
  Note over RuntimeLogBuffer: clear written; staging -> main
```

## 6.2 Sequence: The agent requests a capture
```mermaid
sequenceDiagram
  participant DebugController
  participant DebugSampleCaptureService
  participant AudioPipelineService
  participant Float32WavFileWriter
  participant TelemetryTraceRecorder
  participant RuntimeLogTailReader
  participant DebugRetentionPolicy
  DebugController->>DebugSampleCaptureService: m_request_capture(taps, seconds, label, known_taps, sr, context)
  Note over DebugSampleCaptureService: allocate, then arm
  AudioPipelineService->>DebugSampleCaptureService: m_offer(tap_id, block)
  Note over DebugSampleCaptureService: audio thread, slice copy
  DebugSampleCaptureService->>Float32WavFileWriter: s_Write(<tap>.wav)
  Note over Float32WavFileWriter: writer thread
  DebugSampleCaptureService->>TelemetryTraceRecorder: m_get_recent_packets(start_ns)
  DebugSampleCaptureService->>RuntimeLogTailReader: s_ReadWindow(log, start_wall_ns, end_wall_ns)
  Note over RuntimeLogTailReader: after RuntimeLog.s_Flush()
  DebugSampleCaptureService->>DebugRetentionPolicy: s_Enforce(samples_dir, 500 MB, keep_id)
```

## 6.3 Sequence: A node raises inside m_process (lane C)
```mermaid
sequenceDiagram
  participant AudioNode
  participant DspLog
  participant DspObjectRing
  participant DspEventRing
  participant EngineStatusProbe
  participant DspEventDrain
  participant RuntimeLog
  AudioNode->>DspLog: s_RtException(slot, exc)
  Note over DspLog: audio thread, existing except branch
  DspLog->>DspObjectRing: m_put(exc)
  Note over DspObjectRing: reference only
  DspLog->>DspEventRing: m_push(NODE_EXCEPTION, slot, failures, object index, t_ns)
  Note over DspEventRing: no lock, no format
  EngineStatusProbe->>DspEventDrain: m_drain_once(now)
  Note over DspEventDrain: every 250 ms
  DspEventDrain->>DspObjectRing: m_take(index)
  Note over DspObjectRing: format traceback here
  DspEventDrain->>RuntimeLog: s_Error('gate: exception in m_process ...', DSP, exc=exc)
  Note over RuntimeLog: rate-limited
```

## 7. Implementation Steps (bottom-up; tests first, full gate after every step)
| Step | Title | Layer | Files | Tests | Gate |
|---|---|---|---|---|---|
| D1 | Constants, enums, directory resolver, options, CLI flags, ignore files | diagnostics + app | `src/diagnostics/diagnostics_constants/diagnostics_constants.py`, `src/diagnostics/enums.py`, `src/diagnostics/debug_directory_resolver/debug_directory_resolver.py`, `src/diagnostics/diagnostics_options/diagnostics_options.py`, `src/app/app_launch_options/app_launch_options.py`, `src/app/cli_argument_parser_service/cli_argument_parser_service.py`, `.gitignore`, `.dockerignore`, `tests/architecture/standards_validator/standards_config/standards_config.py` | T-4003-01, T-4003-02 | `pytest tests/test_diagnostics tests/test_api/test_cli_argument_parser_service.py -q; pytest tests/architecture -q` |
| D2 | Static RuntimeLog: severity enum, record, RAM buffer with staging, formatter, lazy rotating writer, flush thread, exception hooks, categorizer, tail reader | diagnostics | `src/diagnostics/runtime_log/runtime_log.py`, `src/diagnostics/runtime_log_record/runtime_log_record.py`, `src/diagnostics/runtime_log_buffer/runtime_log_buffer.py`, `src/diagnostics/runtime_log_formatter/runtime_log_formatter.py`, `src/diagnostics/runtime_log_file_writer/runtime_log_file_writer.py`, `src/diagnostics/runtime_event_categorizer/runtime_event_categorizer.py`, `src/diagnostics/runtime_log_tail_reader/runtime_log_tail_reader.py` | T-4003-04, T-4003-05, T-4003-06, T-4003-19, T-4003-20, T-4003-21, T-4003-22, T-4003-23, T-4003-24 | `pytest tests/test_diagnostics -q` |
| D2b | DSP lane B: DspLogSeverity, IDspLogSink, DspComponentRegistry, DspLog (sink part + real-time deferral hook), RuntimeLogDspSink | dsp_core + diagnostics | `src/dsp_core/enums.py`, `src/dsp_core/i_dsp_log_sink/i_dsp_log_sink.py`, `src/dsp_core/dsp_component_registry/dsp_component_registry.py`, `src/dsp_core/dsp_log/dsp_log.py`, `src/diagnostics/runtime_log_dsp_sink/runtime_log_dsp_sink.py` | T-4003-26, T-4003-27 | `pytest tests/test_dsp_core tests/test_diagnostics -q; pytest tests/architecture -q` |
| D3 | Instrumentation: API action/5xx logging, engine status probe, bootstrapper + launcher (configure first, shutdown last) | api + diagnostics + app | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py`, `src/diagnostics/i_engine_status_view/i_engine_status_view.py`, `src/diagnostics/engine_status_probe/engine_status_probe.py`, `src/app/diagnostics_bootstrapper/diagnostics_bootstrapper.py`, `src/app/application_launcher/application_launcher.py` | T-4003-03, T-4003-07, T-4003-08 | `full gate; restart main.py` |
| D4 | Audio tap + capture: IAudioTapSink, pipeline hook, float WAV, manifest, retention, capture service | dsp_core + dsp_graph + audio + diagnostics | `src/dsp_core/i_audio_tap_sink/i_audio_tap_sink.py`, `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `src/dsp_graph/audio_pipeline_service/utils.py`, `src/audio/float32_wav_file_writer/float32_wav_file_writer.py`, `src/diagnostics/debug_sample_manifest/debug_sample_manifest.py`, `src/diagnostics/debug_retention_policy/debug_retention_policy.py`, `src/diagnostics/debug_sample_capture_service/debug_sample_capture_service.py` | T-4003-09, T-4003-10, T-4003-11, T-4003-12, T-4003-13, T-4003-17 | `full gate incl. golden vectors byte-identical` |
| D4b | DSP lane C: event codes + catalog, event/object rings, DspLog real-time methods, AudioNode + ScratchBuffer + pipeline hooks, DspEventDrain, CLI sink, architecture rule | dsp_core + dsp_math + dsp_graph + diagnostics + dsp_cli + architecture | `src/dsp_core/dsp_event_catalog/dsp_event_catalog.py`, `src/dsp_core/dsp_event_ring/dsp_event_ring.py`, `src/dsp_core/dsp_object_ring/dsp_object_ring.py`, `src/dsp_core/dsp_log/dsp_log.py`, `src/dsp_core/audio_node/audio_node.py`, `src/dsp_math/scratch_buffer/scratch_buffer.py`, `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `src/diagnostics/dsp_event_drain/dsp_event_drain.py`, `src/diagnostics/engine_status_probe/engine_status_probe.py`, `src/dsp_cli/cli_dsp_log_sink/cli_dsp_log_sink.py`, `tests/architecture/standards_validator/rt_log_call_scanner/rt_log_call_scanner.py` | T-4003-28, T-4003-29, T-4003-30, T-4003-31, T-4003-32, T-4003-33, T-4003-34, T-4003-35, T-4003-36 | `full gate incl. golden vectors byte-identical; restart main.py` |
| D5 | Telemetry trace + DebugController routes + capture/trace wiring + risk notice | diagnostics + api + app | `src/diagnostics/telemetry_trace_recorder/telemetry_trace_recorder.py`, `src/api/debug_controller/debug_controller.py`, `src/app/diagnostics_bootstrapper/diagnostics_bootstrapper.py`, `docker-compose.yml` | T-4003-14, T-4003-15, T-4003-16, T-4003-25 | `full gate; restart main.py with --dev --telemetry added only if the user runs it that way` |
| D6 | Docs sync with M04 S6 (CONTRIBUTING 'Debugging with probes', AGENTS.md agent workflow line, TC24) | docs | `CONTRIBUTING.md`, `AGENTS.md`, `ARCHITECTURE.md`, `MANUAL_TESTING_PLAN.md`, `POC_DEVELOPMENT_PLAN.md`, `CHANGELOG.md`, `README.md` | T-4003-18 | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all written)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-4003-01 | `tests/test_diagnostics/test_debug_directory_resolver.py` | `test_priority_cli_env_default` | --debug-dir beats the env var beats <repo>/debug_probes; s_EnsureLayout creates logs/telemetry/samples. |  |
| T-4003-02 | `tests/test_api/test_cli_argument_parser_service.py` | `test_dev_telemetry_debug_dir_flags_parse` | --dev, --telemetry, --debug-dir parse into AppLaunchOptions; defaults False/None; -h still means --http. |  |
| T-4003-03 | `tests/test_diagnostics/test_diagnostics_bootstrapper.py` | `test_no_flags_creates_nothing_on_a_clean_run` | Without flags and without errors: no files, no trace/capture threads, no tap sink, /api/debug/status 404; RuntimeLog configured with dev_mode False. | 0 files |
| T-4003-04 | `tests/test_diagnostics/test_runtime_log.py` | `test_without_dev_only_debug_error_critical_with_stacks` | s_Info/s_Warning return False and keep nothing; s_Debug keeps the caller stack; s_Error with exc keeps its traceback; s_Error without exc keeps the caller stack. |  |
| T-4003-05 | `tests/test_diagnostics/test_runtime_log.py` | `test_dev_keeps_every_severity_in_standard_format` | With dev_mode every severity is written; each entry matches the standard layout regex (time.ms, padded level, [thread], category, location, message, fields). |  |
| T-4003-06 | `tests/test_diagnostics/test_runtime_log.py` | `test_periodic_flush_writes_and_clears_ram` | Injected flush interval 0.05 s: records reach the file and buffered count returns to 0. | <= 2 intervals |
| T-4003-07 | `tests/test_diagnostics/test_api_action_logging.py` | `test_dev_logs_actions_with_category_and_body` | --dev: PUT /api/nodes/gate written as INFO NODE with body; snapshot polling never; without --dev the PUT is skipped but a forced 500 is written as ERROR. |  |
| T-4003-08 | `tests/test_diagnostics/test_engine_status_probe.py` | `test_errors_always_transitions_only_with_dev` | Fake IEngineStatusView: +1 DSP error -> ERROR in both modes; status change and +3 overruns -> INFO/WARNING only with --dev. |  |
| T-4003-09 | `tests/test_dsp_graph/test_pipeline_tap.py` | `test_tap_does_not_change_output_and_none_is_default` | Master output with an armed tap equals output without; tap None by default (golden vectors unchanged); shadow chains never offer. | bit-exact |
| T-4003-10 | `tests/test_diagnostics/test_debug_sample_capture_service.py` | `test_offer_allocates_nothing` | tracemalloc over 1000 m_offer calls of 256-frame blocks shows no growth attributable to the service. | 0 B |
| T-4003-11 | `tests/test_diagnostics/test_debug_sample_capture_service.py` | `test_capture_is_bit_exact_float32` | Known blocks offered for 'raw' and 'gate' -> WAVs read back with scipy.io.wavfile equal the input exactly; manifest DONE with frames. | bit-exact |
| T-4003-12 | `tests/test_diagnostics/test_debug_sample_capture_service.py` | `test_validation_single_flight_and_timeout` | Unknown tap, 0.5 s, `CAPTURE_MAX_SECONDS` + 1, 9 taps rejected; 2nd request while armed rejected; no offers -> FAILED after seconds + margin (patched short). |  |
| T-4003-13 | `tests/test_diagnostics/test_debug_retention_policy.py` | `test_deletes_oldest_first_and_keeps_active` | Over the cap: oldest directories removed until under it; keep_id survives. |  |
| T-4003-14 | `tests/test_diagnostics/test_telemetry_trace_recorder.py` | `test_10hz_dedupe_and_recent_buffer` | Fake source + clock: duplicate timestamp_ns skipped, lines valid JSON, m_get_recent_packets honours the mark, stops at TRACE_MAX_BYTES. |  |
| T-4003-15 | `tests/test_api/test_debug_controller_api.py` | `test_routes_gated_by_flag_and_host` | --dev only: status/tail/mark 200, samples 404; --telemetry only: samples 200, tail 404; foreign Host -> 403. |  |
| T-4003-16 | `tests/test_api/test_debug_controller_api.py` | `test_tail_flushes_and_mark_roundtrip` | POST mark then GET log/tail/5 returns the mark entry last without waiting for the 10 s sync. |  |
| T-4003-17 | `tests/test_audio/test_float32_wav_file_writer.py` | `test_header_float_tag_and_fact_chunk` | RIFF/WAVE, fmt tag 3, 32 bits, fact frame count; scipy reads float32. |  |
| T-4003-19 | `tests/test_diagnostics/test_runtime_log_buffer.py` | `test_records_during_write_are_staged_then_kept_in_time_order` | Blocked fake writer: appends during the write land in staging; after m_end_drain(True) they become main; the concatenated file output is strictly ordered by (mono_ns, seq) with no loss or duplicates (4 producer threads x 5000 records). | 0 lost, 0 dup |
| T-4003-20 | `tests/test_diagnostics/test_runtime_log_buffer.py` | `test_failed_write_keeps_batch_for_retry` | m_end_drain(False) keeps the batch ahead of staging; the next successful sync writes both once. |  |
| T-4003-21 | `tests/test_diagnostics/test_runtime_log_buffer.py` | `test_capacity_drops_non_errors_only` | At capacity DEBUG/INFO/WARNING are dropped and counted; ERROR/CRITICAL are still accepted; early-flush threshold wakes the thread. |  |
| T-4003-22 | `tests/test_diagnostics/test_runtime_log.py` | `test_shutdown_is_the_final_push` | s_Shutdown writes every buffered and staged record, stops the thread within 1 s, restores the exception hooks; later calls return False. | < 1 s |
| T-4003-23 | `tests/test_diagnostics/test_runtime_log.py` | `test_unhandled_thread_exception_logged_as_critical` | An exception escaping a worker thread is written as CRITICAL with its traceback after the next flush. |  |
| T-4003-24 | `tests/test_diagnostics/test_runtime_log_file_writer.py` | `test_lazy_create_and_rotation` | No file before the first non-empty batch; rotation at a 4 KB test cap keeps at most 5 parts. | <= 5 files |
| T-4003-25 | `tests/test_api/test_debug_controller_api.py` | `test_telemetry_risk_notice_in_status_and_capture_request` | With --telemetry: --help text, console banner, /api/debug/status telemetry_warning and every manifest carry 'EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK'. |  |
| T-4003-26 | `tests/test_dsp_core/test_dsp_log.py` | `test_no_sink_is_a_silent_noop` | Without a sink every lane-B call returns False and raises nothing; lane C still fills the rings (drained later or overwritten). |  |
| T-4003-27 | `tests/test_diagnostics/test_runtime_log_dsp_sink.py` | `test_dsp_entries_follow_runtime_log_filter` | Sink installed: DspLog.s_Info skipped without --dev, kept with it; s_Error keeps component, fields and the traceback; stacks start at the caller, not in DspLog. |  |
| T-4003-28 | `tests/test_dsp_core/test_dsp_event_ring.py` | `test_spsc_order_and_drop_count` | Producer and consumer threads, 100 000 events: order preserved, no loss while not full; when full, dropped equals the overflow exactly. | 0 lost |
| T-4003-29 | `tests/test_dsp_core/test_dsp_event_ring.py` | `test_push_creates_no_arrays` | tracemalloc over 10 000 s_RtEvent calls after warm-up: no NumPy allocations and no growth of the rings. | 0 arrays |
| T-4003-30 | `tests/test_diagnostics/test_dsp_event_drain.py` | `test_node_exception_reaches_log_with_full_traceback` | A test node raising in m_process_core: after one drain the log holds ERROR 'exception in m_process' with the node id and the traceback from the node frame; at the breaker limit a NODE_TRIPPED entry follows. |  |
| T-4003-31 | `tests/test_diagnostics/test_dsp_event_drain.py` | `test_rate_limit_and_suppressed_summary` | 10 000 identical events within 1 s produce at most 10 entries plus one 'suppressed' summary. | <= 11 entries |
| T-4003-32 | `tests/test_dsp_core/test_dsp_event_catalog.py` | `test_every_event_code_has_a_catalog_entry` | Every DspEventCode member has a severity and a template that formats with a and b. |  |
| T-4003-33 | `tests/test_dsp_core/test_dsp_log.py` | `test_lane_b_on_realtime_thread_is_deferred` | s_Warning called on the marked real-time thread never calls the sink on that thread; after a drain the sink receives it from the drain thread. |  |
| T-4003-34 | `tests/architecture/test_rt_logging_rule.py` | `test_no_blocking_log_calls_in_audio_path` | RtLogCallScanner flags a fixture with DspLog.s_Warning inside m_process (directly and via a self.* helper) and finds no violation in src/. | 0 in src |
| T-4003-35 | `tests/test_dsp_cli/test_cli_dsp_log_sink.py` | `test_cli_prints_lane_b_and_events` | Offline run with --verbose prints a lane-B warning and a SCRATCH_REALLOCATED event line to stderr. |  |
| T-4003-36 | `tests/test_dsp_math/test_scratch_buffer_event.py` | `test_growth_emits_scratch_reallocated` | s_Ensure growth pushes SCRATCH_REALLOCATED(old, new); the no-growth path pushes nothing. |  |
| T-4003-18 | `MANUAL_TESTING_PLAN.md` | `TC24 debug probes on live hardware` | Manual: start with --dev --telemetry (see the risk banner), change nodes, wait 10 s, read the log, request a capture of raw/gate/output, inspect trace and WAVs; restart without flags: a forced error still lands in the log, nothing else is written. A forced node exception (test env) appears as a DSP ERROR entry with traceback. |  |

## 9. Decisions
- **D1**: Flags (user, 2026-12-10, revised): logging is always on through the static RuntimeLog; --dev only widens it from DEBUG/ERROR/CRITICAL to every severity and enables /api/debug status/tail/mark. --telemetry = 10 Hz telemetry trace + on-request audio capture (agent's design, D10). Neither flag: a clean run writes nothing; errors and debug entries still go to the log. The M04 live stream is always on and unrelated to --telemetry.
- **D2**: Location (user): <repo>/debug_probes/ (git- and docker-ignored, Docker volume), overridable with --debug-dir or SIMPLY_VOICE_DEBUG_DIR; logs/ is created on the first written entry.
- **D3**: Caps (user): action log 10 MB x 5 files, samples 500 MB total (oldest capture deleted first), 30 s (raised to 300 s by the user on 2026-12-13, KD-018) and 8 taps per capture, one capture at a time; telemetry trace stops at 50 MB per run (agent addition). Logs and traces of older runs are deleted at the start: the newest 20 runs are kept (`DiagnosticsConstants.RUNS_KEPT`, `PD-002`).
- **D4**: Payloads (user): full parameter values are logged; everything stays local and the app holds no secrets. Free-text fields are truncated at 4096 chars.
- **D5**: Format (user, revised): the log uses the standard logging text layout (not JSON lines) with category, location, key=value fields and indented stacks; the telemetry trace stays JSON lines; captures are float32 WAV so they are bit-exact.
- **D6**: Audio-thread safety: RuntimeLog takes a lock and allocates, so it is never called from audio callbacks or m_process. Audio-side problems reach the log through EngineStatusProbe polling the engine's public getters. Captures use buffers allocated on the control thread; the audio thread only copies slices and flips flags; the writer thread polls.
- **D7**: Files near the 500-line limit are not edited: AudioEngineService (498) via the IEngineStatusView Protocol, PipelineStateStoreService (497) via API-boundary logging, ApplicationLauncher (409) via DiagnosticsBootstrapper.
- **D8**: Security: /api/debug/* uses the M04 HostOriginGuard (403 for foreign Host/Origin) and exists only when its flag is set.
- **D9**: Agent workflow: the agent reads debug_probes/logs/*.log and telemetry/*.jsonl, POSTs /api/debug/mark around a reproduction (forces a sync), GETs /api/debug/log/tail (forces a sync) and POSTs /api/debug/samples; D6 documents this in CONTRIBUTING.md and one line in AGENTS.md.
- **D10**: --telemetry is labelled 'EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK' (user, 2026-12-10): it puts code in the audio path (tap copies), can allocate ~46 MB per capture, writes audio of the user's voice and room unencrypted to disk, keeps a telemetry trace growing up to 50 MB per run, and has no real-time or privacy guarantee. The notice appears in --help, a stderr banner at start, a WARNING log entry, /api/debug/status, every capture manifest, README, CONTRIBUTING and TC24. It is a development tool, never for normal use or live broadcasts.
- **D11**: Log sync (user): RAM buffer written asynchronously every 10 s and then cleared; records arriving during a write are staged in a temporary list and moved back to the main list after the write; every batch is sorted by time added; the final push is s_Shutdown at graceful exit. Agent additions: seq/timestamps stamped inside the buffer lock (global order holds across syncs), a failed write keeps the batch for the next sync, a 100 000-record cap that drops only non-errors, an early sync at 20 000 records or on CRITICAL, and unhandled-exception hooks plus an atexit safety net.
- **D12**: DSP-layer logging (user, 2026-12-10, option B + C; supersedes v1.1 D12): return values stay the primary contract (option A). Lane B: a static DspLog facade in dsp_core with the same s_Debug..s_Critical API forwards control-path entries (parameter changes, reset, sample-rate changes, design maths, calibration, workers, model loading, CLI) to a sink the host installs; no sink means silence, so the libraries never depend on the app (Rust: the `log` crate pattern). Lane C: inside m_process only DspLog.s_RtEvent / s_RtException are allowed; they write numeric records and exception references into preallocated single-producer rings that a host thread drains every 250 ms, renders through DspEventCatalog, rate-limits and passes to RuntimeLog (Rust: a lock-free ring of enum events).
- **D13**: Enforcement: RtLogCallScanner (tests/architecture) fails the build when a lane-B or RuntimeLog call appears in m_process / m_process_core or a same-class helper they call. Lane-B calls that still land on the real-time thread at run time (commands applied between blocks) are parked and forwarded by the drain, without a stack.
- **D14**: Adoption: this task wires the generic events (node exceptions with full tracebacks, breaker trips, scratch reallocations, deferred messages) and the lane-B hooks; individual nodes add their own codes and lane-B calls incrementally in later tasks (append-only DspEventCode).

## 10. Implementation Notes From the Code Audit (2026-12-10)
- `ApiRouter.m_dispatch` drops query strings, so the tail length is a path parameter (`/api/debug/log/tail/<lines>`).
- `Pipeline_Evaluate_Chain` (`src/dsp_graph/audio_pipeline_service/utils.py`, 50 lines) is the single place every master-chain node runs, so the tap is one optional parameter there; `m_process_block` passes it only for the master chain.
- `WavTrackWriter` writes PCM16 raw/processed pairs, which is not bit-exact; captures get the new `Float32WavFileWriter` in `src/audio`.
- `AudioEngineService` (498 lines) already exposes `m_get_status`, `m_get_config`, `m_get_dsp_error_count`, `m_get_last_dsp_error`, `m_get_ring_metrics`, `m_is_loopback_armed`: enough for the probe without touching it.
- Capture context uses existing getters: `PipelineStateStoreService.m_get_state_dict()`, the active plan's ordered node ids, `AudioEngineConfig.m_to_dict()`.
- `src/diagnostics` is a new host-level package: add it to `STRICT_PYTHON_ROOTS`; `tests/architecture/dependency_rules` only restricts the DSP libraries, and `dsp_graph` -> `dsp_core` (IAudioTapSink) is already allowed.
- Docker: `.dockerignore` gets `debug_probes/`, `docker-compose.yml` gets a `./debug_probes:/app/debug_probes` volume so captures survive the container.
- `grep logging src/` finds nothing today, so RuntimeLog is the first logger; it does not use the stdlib `logging` module's handlers (the RAM/staging/sort behaviour is custom) but keeps its text layout.
- `ApplicationLauncher.m_signal_handler` already routes SIGINT/SIGTERM to `m_stop`, so placing `RuntimeLog.s_Shutdown()` last in `m_stop` covers Ctrl+C and service stops; `atexit` is the fallback, a hard kill loses at most the last 10 s.
- Existing `print` calls in the launcher stay (console UX); boot facts are additionally logged with `s_Info`.
- `AudioNode.m_process` (lines 389-409) already catches every exception and calls `NodeFaultState.m_record_failure`, which returns True exactly when the breaker trips; lane C hooks into that branch only, so the success path and golden vectors are unchanged.
- `NodeFaultState` keeps only `DspErrorText.s_Format(exc)`; the parked exception reference is what makes full tracebacks possible.
- `ScratchBuffer.s_Ensure` (dsp_math) is the one place hot-path buffers grow; its allocate branch becomes a SCRATCH_REALLOCATED warning.
- Parameter commands from `INodeCommandExecutor` are applied on the DSP worker between blocks, which is why lane B detects the real-time thread instead of trusting call sites.
- `dsp_core` may import NumPy but no other src package; DspLog, the rings and the catalog therefore live in dsp_core, the sinks in diagnostics and dsp_cli.

## 11. Risks
- Capture memory: 8 taps x 30 s x 48 kHz x 4 B is about 46 MB, allocated only on request and freed after writing. Since the 300 s cap (2026-12-13) a full 8-tap capture is about 460 MB, close to the 500 MB retention cap.
- A tap adds one memcpy per tapped node per block while armed; it is disarmed automatically when the capture completes.
- Local data exposure: logs contain device names and parameter values; the directory is untracked and loopback-only (D8).
- Hard kill (power loss, `taskkill /F`) loses up to 10 s of entries; CRITICAL entries trigger an immediate sync to narrow this for crashes that are caught.
- DEBUG entries are always written with stacks: noisy if added to hot paths. Guideline in CONTRIBUTING: DEBUG for rare diagnostic events only.
- --telemetry: see D10 (EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK).
- A single producer is assumed for DspEventRing: only the DSP worker thread may call s_RtEvent / s_RtException (async workers such as the speech-gate worker are not real-time and use lane B). A debug assertion on the producer thread id guards it in tests.
- Ring overflow during long faults loses events; drops are counted and logged as a WARNING so the loss is visible.

## 12. Sync After Implementation
Set this plan to `done` and its tests to `written`; regenerate deck bundles; document RuntimeLog and DspLog usage (which lane where, adding a DspEventCode) and the flags in `CONTRIBUTING.md` ('Logging and debugging with probes', incl. the DEBUG guideline and the telemetry risk notice), `README.md` (flags table with the warning), the package in `ARCHITECTURE.md`, TC24 in `MANUAL_TESTING_PLAN.md`, one agent-workflow line in `AGENTS.md`, and update `POC_DEVELOPMENT_PLAN.md` and `CHANGELOG.md`.

## Deviations (implementation 2026-12-10)
- **V1**: `DebugDirectoryResolver.s_EnsureLayout(root, subdirs)` creates only the requested subdirectories (`logs/` is created lazily by the writer); `DiagnosticsPackageInfo` was added and all constants are declared up front.
- **V2**: `RuntimeLogBuffer.m_append` returns the accepted flag; the early-sync condition is the separate `m_is_flush_due()`.
- **V3**: Lane-B real-time deferral uses a bounded queue (`DspDeferredLogQueue`, 256 entries) inside `DspLog`, drained by the RuntimeLog sync; there is no `DEFERRED_MESSAGE` event code, and a caught exception travels as the payload of its event.
- **V4**: `RuntimeLog.s_Write(severity, message, category, fields, exc, stack_skip)` is the single entry used by `s_Debug`..`s_Critical`, the DSP sink and the event drain (`stack_skip < 0` = no call stack).
- **V5**: Log files are `run-<utc>.log` (current) plus `.log.1`..`.log.4`; the tail reader walks rotated parts. `UNLOGGED_GET_ROUTES` also lists `/api/state`, and `/api/debug/log/tail/<n>` counts as polling.
- **V6**: `sys.excepthook` and `threading.excepthook` replacements chain to the previous hooks.
- **V7**: `ApiActionLogger` (extra class) keeps request logging out of the handler; 4xx are WARNING (dev only), 5xx always ERROR.
- **V8**: `DiagnosticsBootstrapper` API is `__init__(options, repo_root, env)`, `m_configure()` (launcher constructor, so boot errors are logged), `m_attach_engine`, `m_attach_probes`, `m_start`, `m_stop` (launcher `finally`, always last) instead of one `m_build`.
- **V9**: `IEngineStatusView` is a Protocol with abstract methods and `TYPE_CHECKING` imports (diagnostics never imports `src.audio` at run time).
- **V10**: `StandardsConfig.SUPPORTING_FILENAMES` gained `conftest.py`; `tests/conftest.py` points `SIMPLY_VOICE_DEBUG_DIR` at a temporary directory so the suite never writes into the repository.
- **V11**: `DebugSampleCaptureService` receives the WAV writer as an injected function, exposes `m_set_providers` and `m_poll_once`, and takes its limits as constructor parameters.
- **V12**: The input signal tap id is `DspBaseConstants.TAP_RAW_ID` (`raw`), offered once per armed block.
- **V13**: The real-time thread is marked by the engine's DSP worker loop (set at start, cleared in `finally`), not per block in `AudioPipelineService`; the engine file compacts one import to stay under 500 lines.
- **V14**: `DspLog.s_RtException` takes an extra `count` argument (failure number for the message).
- **V15**: The CLI sink prints ERROR and above by default and everything with the new `--verbose` flag (`CliRequest.m_verbose`); ring events are drained after the render.
- **V16**: `DspEventDrain` empties up to 16 x 1024 events per call, limits floods by event timestamps and gives the summary the event's severity.
- **V17**: Shutdown order: probes stop, `RuntimeLog.s_Shutdown()` (final push drains DSP events through the pre-flush hook and sink), then hook and sink are removed.
- **V18**: The `--telemetry` risk notice is logged as DEBUG (always kept) instead of WARNING (which needs `--dev`).
- **V19**: A capture request while one is active returns INVALID_PARAMETER (HTTP 400); the status mapper had no 409 then; it now answers 409 for `StatusCode.CONFLICT`, and this case still returns 400.
- **V20**: `DebugController` receives `known_taps`, `sample_rate` and `context` as callables, lists capture summaries, and returns the full manifest by id; the Host guard for `/api/debug/*` runs in the handler dispatch.
- **V21**: Debug routes exist only for active flags: status for either flag, log tail and mark with `--dev`, samples with `--telemetry`.
- **V22**: Known limitation: the final log push on a real SIGINT/SIGTERM is covered by unit tests and the launcher's `finally`, but was not exercised against a live process by the agent.
- **V23** (noted 2026-12-29): `DspObjectRing` and `RuntimeEventCategorizer`, named in the sections above, are not in the code. A caught exception travels as the payload of `DspEventRing.m_push`, lane-B entries of the real-time thread wait in `DspDeferredLogQueue`, and each `ApiRoute` carries its `RuntimeEventCategory`, which `ApiActionLogger` (V7) writes with the request.

## Quality fixes after the first live run (2026-12-10, user approval entry 20261210-026)

A review of the first real log, trace and capture (see `agent_memory` entry 20261210-026) found the following gaps for debugging faulty audio; all are implemented and tested:

1. **Output-side visibility**: `EngineStatusProbe` logs the `HardwareOutputBus` sinks (device, state, fill, drift) at start, every new underrun / overrun / hard skip as WARNING with device, fill and drift, and every sink state change (ERROR with the reason). Before this, glitches on the virtual-cable path left no trace.
2. **DSP deadline misses**: the telemetry packet gained `deadline_miss_count` (cumulative blocks slower than their deadline) and `max_dsp_us` (slowest block of the last one to two seconds), so spikes between the 10 Hz trace samples are no longer lost; the probe logs every new miss with the worst block, the deadline and the headroom.
3. **Gate edge events**: `NoiseGateNode` pushes `GATE_OPENED` / `GATE_CLOSED` real-time events (envelope and open threshold) on every open/close edge; they reach the log as INFO entries through the existing event drain, so onset clipping can be correlated with the exact time.
4. **UTC offset in log timestamps**: entries read `2026-12-10 16:52:29.116+0100`, so they line up with the UTC `t` of the trace and the manifests; `RuntimeLogTailReader` parses the offset exactly.
5. **Device and library facts**: the first probe poll logs `engine baseline` (status, configuration), `audio devices` (input device and host API, master / monitor output, buffer, sample rate) and `output sink <name>`; later device changes log `audio devices changed` with old and new values. The boot entry lists the numpy, scipy, sounddevice and onnxruntime versions.
6. **Capture context**: the manifest's log excerpt now starts 30 s before the request (`CAPTURE_LOG_PREROLL_S`) and every finished capture writes a log entry (`capture DONE: <id>`, ERROR with the reason when it failed).
7. **Less startup noise**: `SCRATCH_REALLOCATED` is INFO (dev only) and ignores the first allocation of an empty buffer.
8. **Reserved log field names (fixed, user entry 20261210-027)**: the probe's own output-sink call failed silently because a field was named `message`. `message`, `category` (`RuntimeLog.s_*`) and `message`, `component` (`DspLog.s_*`) are now positional-only parameters, so fields with those names are accepted; only `exc` stays a keyword parameter of the error/critical methods.

9. **Speech-gate edge events**: `SpeechGateNode` pushes `SPEECH_GATE_OPENED` / `SPEECH_GATE_CLOSED` (speech probability, input level) whenever its gate target changes, including the fail-open/closed decisions while the model warms up or faults.
10. **CPU / GC load probe**: `ProcessLoadProbe` (active with `--dev` or `--telemetry`) measures the process CPU share and every garbage-collector pause (a gc callback that only reads the clock). The status probe warns when a pause reaches 2 ms (`garbage collector paused all Python threads for X ms`, generation, count) and when the process exceeds 90 % of one core (once per episode); every trace line carries the `load` block (`cpu_pct`, `threads`, `gc_collections`, `gc_pauses`, `gc_max_pause_ms`, `gc_worst_gen`).
11. **Real event times**: audio-thread events are drained up to 250 ms after they happen; `RuntimeLog.s_Write(..., event_mono_ns=)` back-dates the entry (wall time and sort key) to the event's own `perf_counter_ns`, so edge events line up with captures and the trace. Entries back-dated into an already written batch can appear a few milliseconds out of order at a 10 s sync boundary.

Still open as possible follow-ups (append-only `DspEventCode` table): per-node edge events for other nodes (limiter ceiling hits, AEC divergence resets) and system-wide CPU load (needs `psutil`, which is not a dependency).

## References
- DP-1: [Python logging.handlers (QueueHandler, QueueListener, RotatingFileHandler)](https://docs.python.org/3/library/logging.handlers.html)
- DP-2: [Python Logging Cookbook: logging from multiple threads, queues](https://docs.python.org/3/howto/logging-cookbook.html)
- DP-3: [JSON Lines format](https://jsonlines.org/)
- DP-4: [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- DP-5: [McGill: WAVE file format specifications (IEEE float, fact chunk)](https://www-mmsp.ece.mcgill.ca/Documents/AudioFormats/WAVE/WAVE.html)
- DP-6: [Ross Bencina: Real-time audio programming 101 (time waits for nothing)](http://www.rossbencina.com/code/real-time-audio-programming-101-time-waits-for-nothing)
