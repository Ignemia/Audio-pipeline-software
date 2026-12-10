# M13 Plan v1.0: Speech Gate Health Block, Model Status & Explicit Model Download

> **Status: Plan review (not approved for implementation).** Completes the 13-001 residuals listed in plan v2.1 section 2.1 (health API, 'Download Silero model' action, golden vectors, manual test case).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13001d.json`).
> **Research**: [`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md) (Silero MIT licence, pinned fetch); local M13 dossier section 3d.

## 0. Requirement Recap
13-001 shipped the node but left four residuals: `vad_fault` and `model_loaded` exist only as per-node telemetry (the health controller returns only name, version, uptime and engine status), there is no way to fetch the model from the UI (the panel waits for 'the health/model API'), the heuristic runner has no golden vectors, and no manual test case covers the speech gate.

## 1. Execution & Threading Model
- Health read: HTTP thread reads the engine's aggregated telemetry snapshot (immutable values); no mutation on HTTP threads.
- Download: a daemon thread inside `ModelDownloadService`; only network I/O, never on the audio/DSP threads; the node picks up the model on its next runner (re)creation (geometry-change path) or restart.
- No allocation or blocking is added to `m_process`.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `ApiRouteConstants` | constants | **edit** | api | `src/api/api_route_constants/api_route_constants.py` |
| `ModelDownloadService` | class | **new** | api | `src/api/model_download_service/model_download_service.py` |
| `ModelDownloadState` | enum | **new** | api | `src/api/model_download_service/enums.py` |
| `ModelController` | class | **new** | api | `src/api/model_controller/model_controller.py` |
| `SileroModelFetcher` | class | **existing** | model_fetcher | `tools/model_fetcher/silero_model_fetcher/silero_model_fetcher.py` |
| `ModelAssetLocator` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/model_asset_locator/model_asset_locator.py` |
| `SpeechGateNode` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py` |
| `AudioEngineService` | class | **edit** | audio | `src/audio/audio_engine_service/audio_engine_service.py` |
| `HealthController` | class | **edit** | api | `src/api/health_controller/health_controller.py` |
| `SpeechGateModelApi` | class | **new** | webapp | `frontend/webapp/src/workstation/speechGateModelApi.ts` |
| `PanelSpeechGate` | class | **edit** | webapp | `frontend/webapp/src/components/panels/PanelSpeechGate.vue` |
| `GoldenVectorSuite` | class | **edit** | tests | `tests/golden/golden_vector_suite/golden_vector_suite.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class ApiRouteConstants
  class ModelDownloadService
  class ModelDownloadState
  class ModelController
  class SileroModelFetcher
  class ModelAssetLocator
  class SpeechGateNode
  class AudioEngineService
  class HealthController
  class SpeechGateModelApi
  class PanelSpeechGate
  class GoldenVectorSuite
  ModelController ..> ModelDownloadService
  ModelDownloadService ..> SileroModelFetcher
  ModelDownloadService ..> ModelDownloadState
  SileroModelFetcher ..> ModelAssetLocator
  HealthController ..> AudioEngineService
  AudioEngineService ..> SpeechGateNode
  ModelController ..> ApiRouteConstants
  PanelSpeechGate ..> SpeechGateModelApi
```

## 4. Signatures

### `ApiRouteConstants` (edit, api)
Adds ROUTE_MODEL_STATUS = '/api/models/silero' and ROUTE_MODEL_DOWNLOAD = '/api/models/silero/download'.


### `ModelDownloadService` (new, api)
Single-flight background download of the Silero model through SileroModelFetcher; never started implicitly (user decision 20261206-015).

- state: ModelDownloadState
- error: str
- `m_start() -> ServiceResult[bool]`: Start the download thread; ERROR result (HTTP 409) when one is already running.
- `m_get_status_dict() -> dict[str, object]`: state (idle/running/done/failed), present, sha256_ok, size_bytes, error, path.
- `m_is_running() -> bool`: True while the worker thread is alive.

### `ModelDownloadState` (new, api)
IDLE, RUNNING, DONE, FAILED.

- IDLE
- RUNNING
- DONE
- FAILED

### `ModelController` (new, api)
HTTP handlers for model status and download.

- `m_get_status(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: GET /api/models/silero.
- `m_post_download(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: POST /api/models/silero/download (explicit user action).

### `SileroModelFetcher` (existing, model_fetcher)
Existing: pinned URL + SHA-256, atomic write into git-ignored assets/models/, injected opener for tests.

- `m_fetch(dest_dir: Path) -> ServiceResult[str]`: Download + verify + atomic write; returns the file path.

### `AudioEngineService` (edit, audio)
Adds m_get_vad_health aggregating all speech_gate nodes (extends m_get_dsp_health).

- `m_get_vad_health() -> dict[str, object]`: {'nodes': [{'node_id', 'backend', 'model_loaded', 'vad_fault'}], 'any_fault': bool, 'model_present': bool}.

### `HealthController` (edit, api)
GET /api/health gains an additive `vad` block; status code and existing keys unchanged.

- `m_get_health(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Adds ApiResponseKeys.VAD.

### `SpeechGateModelApi` (new, webapp)
fetchModelStatus(), startModelDownload(), polling until done.

- `fetchModelStatus(): Promise<ModelStatus>`: GET /api/models/silero.
- `startModelDownload(): Promise<boolean>`: POST /api/models/silero/download.

### `PanelSpeechGate` (edit, webapp)
Shows 'Download Silero model' when model_loaded is false (status chip, progress, error); existing fault banner reads the health block.


### `GoldenVectorSuite` (edit, tests)
Appends heuristic-runner speech_gate vectors (SYNCHRONOUS mode, bit-exact); existing arrays unchanged (append-only).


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
  participant PanelSpeechGate
  participant SpeechGateModelApi
  participant ModelController
  participant ModelDownloadService
  participant SileroModelFetcher
  PanelSpeechGate->>SpeechGateModelApi: startModelDownload()
  SpeechGateModelApi->>ModelController: POST /api/models/silero/download
  ModelController->>ModelDownloadService: m_start()
  ModelDownloadService->>SileroModelFetcher: m_fetch(assets/models)
  SpeechGateModelApi->>ModelController: GET status (poll 1 s)
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Golden vectors for the heuristic runner (append-only) | tests | `tests/golden/golden_vector_suite/golden_vector_suite.py` | `pytest tests/test_golden -q` |
| S2 | AudioEngineService.m_get_vad_health and HealthController vad block | audio/api | `src/audio/audio_engine_service/audio_engine_service.py`, `src/api/health_controller/health_controller.py` | `pytest tests/test_api/test_m13_health_vad_api.py -q` |
| S3 | ModelDownloadState, ModelDownloadService (single-flight) | api | `src/api/model_download_service/model_download_service.py`, `src/api/model_download_service/enums.py` | `pytest tests/test_api/test_model_download_service.py -q` |
| S4 | ModelController, routes, router registration | api | `src/api/model_controller/model_controller.py`, `src/api/api_route_constants/api_route_constants.py` | `pytest tests/test_api/test_model_api.py -q` |
| S5 | Webapp download action and health-driven banner | webapp | `frontend/webapp/src/workstation/speechGateModelApi.ts`, `frontend/webapp/src/components/panels/PanelSpeechGate.vue` | `npm run check:standards; npm run typecheck; npm run build (in frontend/)` |
| S6 | Docs: GUI_SPECIFICATION 8.1, MANUAL_TESTING_PLAN TC21 (speech gate incl. T-LAT-1), ARCHITECTURE routes | docs | `MANUAL_TESTING_PLAN.md`, `GUI_SPECIFICATION.md`, `ARCHITECTURE.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all pending; tests are written before implementation)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-13001D-01 | `tests/test_api/test_m13_health_vad_api.py` | `test_health_vad_block_reports_missing_model` | GET /api/health includes vad.model_present false and any_fault false when the model file is absent; existing keys unchanged. |  |
| T-13001D-02 | `tests/test_api/test_m13_health_vad_api.py` | `test_health_vad_block_reports_fault` | A scripted faulting runner sets vad.any_fault true and the node entry vad_fault true. |  |
| T-13001D-03 | `tests/test_api/test_model_api.py` | `test_status_reports_present_sha_and_size` | GET /api/models/silero returns present, sha256_ok, size_bytes, state. |  |
| T-13001D-04 | `tests/test_api/test_model_download_service.py` | `test_second_start_while_running_is_rejected` | Second m_start returns ERROR (HTTP 409 at the API). |  |
| T-13001D-05 | `tests/test_api/test_model_download_service.py` | `test_download_success_with_injected_opener` | Fake opener (no network): file written atomically, SHA verified, state DONE. |  |
| T-13001D-06 | `tests/test_api/test_model_download_service.py` | `test_failure_leaves_no_partial_file` | Wrong SHA or opener error: state FAILED, error text set, no file in assets/models. |  |
| T-13001D-07 | `tests/test_golden/test_speech_gate_heuristic_golden.py` | `test_heuristic_runner_matches_golden_vectors` | SYNCHRONOUS heuristic speech_gate output equals the appended golden arrays; the original arrays are byte-identical. | bit-exact |
| T-13001D-08 | `MANUAL_TESTING_PLAN.md` | `TC21 speech gate (13-001/b/c) with real mic` | Manual: download button, fault banner, Basic presets, T-LAT-1 Silero onset latency, singing toggle note. |  |

## 9. Decisions & Open Questions
- **D1**: The model is downloaded only by an explicit user action (button or `python -m tools.model_fetcher`), never implicitly, never bundled (entry 20261206-015).
- **D2**: Download runs in a single-flight background thread; the UI polls status (1 s). No SSE needed.
- **D3**: The health block is additive: existing keys and HTTP 200 stay; a missing model is 'degraded', not a failure (the heuristic runner takes over, fail policy unchanged).
- **D4**: The pinned SHA-256 and URL live in the fetcher constants (one home); the API never accepts a URL from the client.
- **O1**: DECIDED 2026-12-10 (user): yes: show a one-time hint banner (no download) when the heuristic runner is active. *(Was open: show an automatic one-time hint (not a download) in the speech gate panel when the heuristic runner is active? Proposed yes (banner only).)*
- **O2**: DECIDED 2026-12-10 (user): deferred: the installer download step belongs to M21. *(Was open: add a CLI/setup-step in the installer plan (M21) that offers the download; deferred to M21.)*

## 10. Risks
- Network failure or upstream URL change: FAILED state with a clear error; model stays absent and the heuristic runner continues.
- Antivirus quarantine of the downloaded file: SHA verification happens before the atomic rename.
- Golden vectors must stay append-only (never re-record existing arrays).

## 11. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan's status to `done`, flip the tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`.
