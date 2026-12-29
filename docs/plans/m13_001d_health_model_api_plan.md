# M13 Plan v2.0 (as-built): Speech Gate Health Block, Model Status & Explicit Model Download

> **Status: done (as-built v2.0).** Implemented bottom-up (S1-S5); manual TC21 is deferred to `BACKLOG.md`. Deviations are listed in section 9 (D5-D8).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13001d.json`).
> **Research**: [`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md) (Silero MIT licence, pinned fetch); local M13 dossier section 3d.

## 0. Requirement Recap
13-001 shipped the node but left four residuals: `vad_fault` and `model_loaded` exist only as per-node telemetry (the health controller returns only name, version, uptime and engine status), there is no way to fetch the model from the UI (the panel waits for 'the health/model API'), the heuristic runner has no golden vectors, and no manual test case covers the speech gate.

## 1. Execution & Threading Model
- Health read: the HTTP thread asks each `IVoiceActivitySource` for its status (`VadHealthReporter` calls `m_get_vad_status()`, D5); no mutation on HTTP threads.
- Download: a daemon thread inside `ModelDownloadService`; only network I/O, never on the audio/DSP threads; after a download the detector is built on that thread and handed to the DSP thread, so no restart is needed (D6).
- No allocation or blocking is added to `m_process`.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `ApiRouteConstants` | class | **edit** | api | `src/api/api_route_constants/api_route_constants.py` |
| `HttpStatusMapper` | class | **edit** | api | `src/api/http_status_mapper/http_status_mapper.py` |
| `ModelDownloadService` | class | **new** | api | `src/api/model_download_service/model_download_service.py` |
| `ModelDownloadState` | enum | **new** | api | `src/api/model_download_record/enums.py` |
| `ModelController` | class | **new** | api | `src/api/model_controller/model_controller.py` |
| `VadHealthReporter` | class | **new** | api | `src/api/vad_health_reporter/vad_health_reporter.py` |
| `HealthController` | class | **edit** | api | `src/api/health_controller/health_controller.py` |
| `PinnedModelFetcher` (planned as `SileroModelFetcher`, which was removed) | class | **existing** | dsp_inference | `src/dsp_inference/pinned_model_fetcher/pinned_model_fetcher.py` |
| `ModelAssetLocator` | class | **existing** | dsp_inference | `src/dsp_inference/model_asset_locator/model_asset_locator.py` |
| `SpeechGateNode` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py` |
| `SpeechDecisionEngine` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_decision_engine/speech_decision_engine.py` |
| `AudioPipelineService` | class | **edit** | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `SpeechGateApiWiring` | class | **new** | app | `src/app/speech_gate_api_wiring/speech_gate_api_wiring.py` |
| `SpeechGateModelApi` | class | **new** | webapp | `frontend/webapp/src/workstation/modelsApi.ts` |
| `RaSpeechGateModelCard` | class | **new** | webapp | `frontend/webapp/src/components/panels/RaSpeechGateModelCard.vue` |
| `GoldenVectorSuite` | class | **edit** | tests | `tests/golden/golden_vector_suite/golden_vector_suite.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class ApiRouteConstants
  class HttpStatusMapper
  class ModelDownloadService
  class ModelDownloadState
  class ModelController
  class VadHealthReporter
  class IVoiceActivitySource
  class HealthController
  class PinnedModelFetcher
  class ModelAssetLocator
  class SpeechGateNode
  class SpeechDecisionEngine
  class AudioPipelineService
  class SpeechGateApiWiring
  class SpeechGateModelApi
  class RaSpeechGateModelCard
  class GoldenVectorSuite
  ModelController ..> ModelDownloadService
  ModelDownloadService ..> PinnedModelFetcher
  ModelDownloadService ..> ModelDownloadState
  ModelDownloadService ..> ModelAssetLocator
  ModelDownloadService ..> AudioPipelineService
  HealthController ..> VadHealthReporter
  VadHealthReporter ..> IVoiceActivitySource
  IVoiceActivitySource <|.. SpeechGateNode
  VadHealthReporter ..> ModelAssetLocator
  AudioPipelineService ..> SpeechGateNode
  SpeechGateNode ..> SpeechDecisionEngine
  SpeechGateApiWiring ..> ModelController
  RaSpeechGateModelCard ..> SpeechGateModelApi
```

## 4. Signatures

### `ApiRouteConstants` (edit, api)
Encapsulated route paths, status codes, body size limits, and error strings.


### `HttpStatusMapper` (edit, api)
Maps domain ServiceResult status codes & messages into HTTP status integers.

- `s_MapStatus(result: ServiceResult[dict[str, object]]) -> int`: Translate a ServiceResult into 200, 400, 404, 409, or 500.

### `ModelDownloadService` (new, api)
Never starts implicitly (user decision 20261206-015); the HTTP thread only reads state. It handles every model of `ModelAssetCatalog`, not only Silero.

- `m_start(model_id: str = ModelAssetId.SILERO.value) -> ServiceResult[bool]`: Start the download thread for one model; CONFLICT ('already running', HTTP 409) while any download is active.
- `m_is_running() -> bool`: Return True while the worker thread is alive.
- `m_join(timeout_s: float) -> bool`: Wait for the worker to finish (tests and shutdown); True when it has ended.
- `m_get_status_dict(model_id: str = ModelAssetId.SILERO.value) -> dict[str, object]`: Return state, present, sha256_ok, size_bytes, error, loaded and path of one model.

### `ModelDownloadState` (new, api)
IDLE, RUNNING, CANCELLING, DONE, FAILED (`src/api/model_download_record/enums.py`).


### `ModelController` (new, api)
Exposes GET /api/models, GET /api/models/<id> and POST /api/models/<id>/download.

- `m_register_routes(router: ApiRouter) -> bool`: Register the status and download routes.
- `m_get_status(params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Return state, present, sha256_ok, size_bytes, error and path.
- `m_post_download(params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Start the explicit background download (HTTP 409 while one is running).

### `VadHealthReporter` (new, api)
Aggregates backend, model_loaded and vad_fault of every primary speech gate node.

- `m_get_vad_dict() -> dict[str, object]`: Return nodes, any_fault and model_present (verified against the pinned SHA-256).

### `HealthController` (edit, api)
Exposes GET /api/health: app version, uptime, engine status and the speech gate vad block.

- `m_get_health(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Return server version, uptime in seconds, and engine status.

### `PinnedModelFetcher` (existing, dsp_inference; planned as `SileroModelFetcher`)
Saves the licence of one catalog model, then downloads the model beside it and verifies the SHA-256.

- `m_fetch(spec: ModelAssetSpec, dest_dir: str | Path) -> ServiceResult[str]`: Download, verify and atomically write; nothing is written on any error.

### `ModelAssetLocator` (existing, dsp_inference)
Path override or the git-ignored assets/models default, checked against the pin.

- `m_resolve(spec: ModelAssetSpec, override: str = '') -> ServiceResult[str]`: Return the verified absolute model path, or an error (missing / hash mismatch).

### `SpeechGateNode` (edit, dsp_nodes)
Gates delayed audio on speech; OBSERVE is a unity pass-through that only publishes.

- `m_get_vad_status() -> VadStatus`: Return the hook state merged with model_loaded / vad_fault telemetry.
- `m_prepare_vad_model(backend: str) -> IPreparedVoiceDetector | None` (of `IVoiceModelHost`): Off the DSP thread: load the detector when this node is configured for backend.
- `m_reload_vad_model(prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]` (of `IVoiceModelHost`): DSP thread: install the prepared detector (no restart).

### `SpeechDecisionEngine` (edit, dsp_nodes)
Owns the VAD runner and turns hop probabilities into a gate decision.

- `DetectorRunnerHost.m_prepare_runner(config: SpeechGateParameterConfig, backend: str) -> PreparedDetectorRunner | None`: Off the DSP thread: build the runner for backend (runner None = already running). Planned on this class, built on `DetectorRunnerHost`.
- `DetectorRunnerHost.m_reload_runner(config: SpeechGateParameterConfig, prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]`: DSP thread: install a prepared runner, never build one.

### `AudioPipelineService` (edit, dsp_graph)
Evaluates Master DAG chain and dynamic 4-mode Audition monitor output.

- `m_prepare_voice_models(backend: str) -> list[PreparedVoiceModel]`: Off the DSP thread: load a detector for every source configured for backend.
- `m_reload_voice_models(prepared: list[PreparedVoiceModel]) -> ServiceResult[bool]`: DSP thread: install prepared detectors; ERROR when none or any one did not load.

### `SpeechGateApiWiring` (new, app)
Binds the explicit model download (reloading detectors when done) and the hook routes.

- `s_ReloadDetectors(pipeline: AudioPipelineService, executor: INodeCommandExecutor) -> ServiceResult[bool]`: Load detectors on the calling thread, then swap them in on the DSP thread.
- `s_BuildDownloads(pipeline: AudioPipelineService, executor: INodeCommandExecutor, fetch_model: Callable[[Path], ServiceResult[str]] | None = None, model_path: str | None = None) -> ModelDownloadService`: Create the download of every catalog model, each fetched by `PinnedModelFetcher`.
- `s_BuildHook(pipeline: AudioPipelineService, engine: AudioEngineService) -> VadHookBroadcasterService`: Create the push hook over the live speech sources.
- `s_Register(router: ApiRouter, downloads: ModelDownloadService, hook: VadHookBroadcasterService) -> bool`: Register the model download routes and the /api/hooks/vad status and test routes.

### `SpeechGateModelApi` (new, webapp)
Reactive speechGateModel state with fetchModelStatus, startModelDownload and fetchHookClients (explicit download only).

- `fetchModelStatus() => Promise<boolean>`: GET /api/models/silero.
- `startModelDownload() => Promise<boolean>`: POST /api/models/silero/download (button only).
- `fetchHookClients() => Promise<boolean>`: GET /api/hooks/vad/status client count.

### `RaSpeechGateModelCard` (new, webapp)
Model status chip, hash-verified download button with progress/error and the push-to-talk hook client count; mounted in RaPanelSpeechGate.


### `GoldenVectorSuite` (edit, tests)
Appends the heuristic-runner speech_gate case (out__node_speech_gate_heuristic); existing arrays are untouched.

- `s_SpeechGateCases() -> dict[str, np.ndarray]`: Golden output of the SYNCHRONOUS speech_gate on the heuristic runner (append-only).

## 5. Constants & Parameters
| Constant | Value | Rationale |
|---|---|---|
| ROUTE_MODEL_STATUS | /api/models/silero | status |
| ROUTE_MODEL_DOWNLOAD | /api/models/silero/download | explicit POST |
| UI poll interval | 1000 ms | download progress |
| Pinned model SHA-256 | existing fetcher constant | integrity (never client-supplied) |

## 6. Sequence: Explicit model download from the panel
```mermaid
sequenceDiagram
  participant RaSpeechGateModelCard
  participant SpeechGateModelApi
  participant ModelController
  participant ModelDownloadService
  participant PinnedModelFetcher
  participant AudioPipelineService
  RaSpeechGateModelCard->>SpeechGateModelApi: startModelDownload()
  SpeechGateModelApi->>ModelController: POST /api/models/silero/download
  ModelController->>ModelDownloadService: m_start()
  ModelDownloadService->>PinnedModelFetcher: m_fetch(spec, dir)
  ModelDownloadService->>AudioPipelineService: m_reload_voice_models()
  SpeechGateModelApi->>ModelController: GET /api/models/silero
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Golden vectors for the heuristic runner (append-only) | tests | `tests/golden/golden_vector_suite/golden_vector_suite.py`, `tests/golden/golden_constants/golden_constants.py` | `pytest tests/test_golden -q` |
| S2 | IVoiceActivitySource.m_get_vad_status, VadHealthReporter and the HealthController vad block | api | `src/api/vad_health_reporter/vad_health_reporter.py`, `src/api/health_controller/health_controller.py`, `src/dsp_nodes/speech_gate/speech_gate_node/utils.py` | `pytest tests/test_api/test_m13_health_vad_api.py -q` |
| S3 | ModelDownloadState, ModelDownloadService (single-flight, reload hook), pinned model fetch | api | `src/api/model_download_service/model_download_service.py`, `src/api/model_download_record/enums.py`, `src/dsp_inference/pinned_model_fetcher/pinned_model_fetcher.py` | `pytest tests/test_api/test_model_download_service.py tests/test_dsp_inference/test_pinned_model_fetcher.py -q` |
| S4 | ModelController, routes, HTTP 409 mapping, runner reload chain, composition | api | `src/api/model_controller/model_controller.py`, `src/api/api_route_constants/api_route_constants.py`, `src/api/http_status_mapper/http_status_mapper.py`, `src/dsp_nodes/speech_gate/speech_decision_engine/speech_decision_engine.py`, `src/app/speech_gate_api_wiring/speech_gate_api_wiring.py` | `pytest tests/test_api/test_model_api.py tests/test_dsp/test_speech_gate_reload.py -q` |
| S5 | Webapp download card, health-driven banner and hook client count | webapp | `frontend/webapp/src/workstation/modelsApi.ts`, `frontend/webapp/src/workstation/speechHookApi.ts`, `frontend/webapp/src/components/panels/RaSpeechGateModelCard.vue`, `frontend/webapp/src/components/panels/RaPanelSpeechGate.vue` | `npm run check:standards; npm run typecheck; npm run build (in frontend/)` |
| S6 | Docs: GUI_SPECIFICATION 8.1, MANUAL_TESTING_PLAN TC21, ARCHITECTURE routes | docs | `MANUAL_TESTING_PLAN.md`, `GUI_SPECIFICATION.md`, `ARCHITECTURE.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (automated tests written and passing; not done: T-13001D-08)
| Id | File | Test | Verifies | Threshold | Status |
|---|---|---|---|---|---|
| T-13001D-01 | `tests/test_api/test_m13_health_vad_api.py` | `test_health_vad_block_reports_missing_model` | GET /api/health includes vad.model_present false and any_fault false with the speech_gate node listed; existing keys unchanged. |  | written |
| T-13001D-02 | `tests/test_api/test_m13_health_vad_api.py` | `test_health_vad_block_reports_fault` | A faulting source sets vad.any_fault and its node entry vad_fault. |  | written |
| T-13001D-03 | `tests/test_api/test_model_api.py` | `test_status_reports_present_sha_and_size` | GET /api/models/silero returns state, present, sha256_ok, size_bytes, error, path. |  | written |
| T-13001D-04 | `tests/test_api/test_model_download_service.py` | `test_second_start_while_running_is_rejected` | Second m_start returns 'already running' (HTTP 409 at the API: tests/test_api/test_model_api.py). |  | written |
| T-13001D-05 | `tests/test_api/test_model_download_service.py` | `test_download_success_with_injected_opener` | Fake opener (no network): file written atomically, state DONE. |  | written |
| T-13001D-06 | `tests/test_api/test_model_download_service.py` | `test_failure_leaves_no_partial_file` | Wrong SHA: state FAILED, error text set, no file in the model directory. |  | written |
| T-13001D-07 | `tests/test_golden/test_speech_gate_heuristic_golden.py` | `test_heuristic_runner_matches_golden_vectors` | SYNCHRONOUS heuristic speech_gate output equals the appended golden array; original arrays untouched (append-only archive). | bit-exact | written |
| T-13001D-08 | `MANUAL_TESTING_PLAN.md` | `TC21 speech gate (13-001/b/c/d) with real mic` | Manual: download button, fault banner, Basic presets, T-LAT-1 onset latency, singing toggle note (deferred to BACKLOG.md). |  | pending |
| T-13001D-09 | `tests/test_api/test_model_download_service.py` | `test_on_complete_runs_only_after_a_successful_download` | The detector reload hook fires once after success and never after a failure. |  | written |
| T-13001D-10 | `tests/test_api/test_model_api.py` | `test_download_is_explicit_single_flight_and_updates_status` | POST starts the worker; a second POST while running is 409; status ends DONE. |  | written |
| T-13001D-11 | `tests/test_dsp/test_speech_gate_reload.py` | `test_reload_installs_the_prepared_runner_without_building_again` | The DSP-side swap never builds; stale preparations, other backends and pinned runners are left alone; an unused model and a fallback detector are reported; a rejected runner keeps the working one. |  | written |
| T-13001D-12 | `tests/test_api/test_model_download_service.py` | `test_nothing_is_started_implicitly` | Constructing the service and reading its status never runs the fetcher (D1). |  | written |
| T-13001D-13 | `tests/test_api/test_model_download_service.py` | `test_failed_reload_is_reported_as_downloaded_but_not_loaded` | A fallback detector or a busy DSP thread gives state done, loaded false and the reason. |  | written |
| T-13001D-14 | `tests/test_dsp_inference/test_pinned_model_fetcher.py` | `test_licence_failure_installs_nothing_and_stays_retryable` | The licence is fetched first; no model is installed without it. |  | written |
| T-13001D-15 | `tests/test_api/test_model_download_wiring_and_security.py` | `test_detectors_are_built_off_the_dsp_thread` | Prepare runs on the download thread, only the swap goes to the executor; foreign Host/Origin cannot start a download. |  | written |
| T-13001D-16 | `tests/architecture/test_docker_runtime_imports.py` | `test_every_imported_repo_package_is_copied` | The Docker runtime stage copies every repo package that src or main.py imports. |  | written |

## 9. Decisions & Open Questions
- **D1**: The model is downloaded only by an explicit user action (button or `python tools/model_fetcher/__init__.py`), never implicitly, never bundled (entry 20261206-015).
- **D2**: Download runs in a single-flight background thread; the UI polls status (1 s). No SSE needed.
- **D3**: The health block is additive: existing keys and HTTP 200 stay; a missing model is 'degraded', not a failure (the heuristic runner takes over, fail policy unchanged).
- **D4**: The pinned SHA-256 and URL live in the fetcher constants (one home); the API never accepts a URL from the client.
- **D5**: AS-BUILT: the health aggregation lives in VadHealthReporter (new api class, fed by pipeline.m_get_voice_activity_sources) instead of AudioEngineService.m_get_vad_health, because the engine file is at its 500-line limit.
- **D6**: AS-BUILT: after a download only the gates set to Silero get a new detector, built on the download thread (gates already running it are skipped). The prepared runners travel inside the executor command, so the DSP thread only installs them, never builds, and refuses a preparation made stale by a settings change. The status reports `loaded`, or why not (no gate uses the model, or a fallback still runs). Injected (pinned) runners are never replaced.
- **D7**: AS-BUILT: `SpeechGateApiWiring` (`src/app`) builds the download of each catalog model from `PinnedModelFetcher` (`src/dsp_inference`; licence first, then the model) and gives it to `ModelDownloadService`. Nothing is injected from `tools/`, and the Docker runtime image does not copy `tools/model_fetcher`.
- **D8**: AS-BUILT: a second start returns StatusCode.CONFLICT, which HttpStatusMapper maps to HTTP 409.
- **O1**: DECIDED 2026-12-10 (user): yes: show a one-time hint banner (no download) when the heuristic runner is active. Built as the info text of RaSpeechGateModelCard plus the existing live-card banner.
- **O2**: DECIDED 2026-12-10 (user): deferred: the installer download step belongs to M21.

## 10. Risks
- Network failure or upstream URL change: FAILED state with a clear error; model stays absent and the heuristic runner continues.
- Antivirus quarantine of the downloaded file: SHA verification happens before the atomic rename.
- Golden vectors must stay append-only (never re-record existing arrays).

## 11. Sync After Implementation
Done: deck bundles regenerated (`py tools/docs_extractor/__init__.py`), tests `written`, `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md` updated.
