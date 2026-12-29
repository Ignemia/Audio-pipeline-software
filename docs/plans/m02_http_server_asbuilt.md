# M02 Plan v1.0: Embedded HTTP API Server & Static Host (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase1_implemented.html`](./_legacy/phase1_implemented.html) (left unedited) and git history (0c245a9, ac180ed). Deck data: `docs/deck_data/plans/m02.json` (Plan tab `#/milestone?m=m02&tab=plan`).

## 0. Recap
Stdlib ThreadingHTTPServer-based control server: request handler, route table/router, static asset serving with MIME catalog and path-traversal guard, base controller + health/engine controllers, application launcher and CLI parser. Now serves frontend/webapp/dist.

Tasks covered: `2-001/2-002`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `HttpControlServerService` | api | `src/api/http_control_server_service/http_control_server_service.py` |
| `SimplyVoiceHttpRequestHandler` | api | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py` |
| `ApiRouter` | api | `src/api/api_router/api_router.py` |
| `ApiRoute` | api | `src/api/api_route/api_route.py` |
| `StaticAssetService` | api | `src/api/static_asset_service/static_asset_service.py` |
| `MimeTypeCatalog` | api | `src/api/mime_type_catalog/mime_type_catalog.py` |
| `HttpStatusMapper` | api | `src/api/http_status_mapper/http_status_mapper.py` |
| `BaseApiController` | api | `src/api/base_api_controller/base_api_controller.py` |
| `HealthController` | api | `src/api/health_controller/health_controller.py` |
| `EngineControlController` | api | `src/api/engine_control_controller/engine_control_controller.py` |
| `ApplicationLauncher` | app | `src/app/application_launcher/application_launcher.py` |
| `CliArgumentParserService` | app | `src/app/cli_argument_parser_service/cli_argument_parser_service.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class HttpControlServerService
  class SimplyVoiceHttpRequestHandler
  class ApiRouter
  class ApiRoute
  class StaticAssetService
  class MimeTypeCatalog
  class HttpStatusMapper
  class BaseApiController
  class HealthController
  class EngineControlController
  class ApplicationLauncher
  class MainEntryPoint
  class CliArgumentParserService
  BaseApiController <|-- HealthController
  BaseApiController <|-- EngineControlController
  HttpControlServerService *-- SimplyVoiceHttpRequestHandler
  SimplyVoiceHttpRequestHandler ..> ApiRouter
  ApiRouter *-- ApiRoute
  SimplyVoiceHttpRequestHandler ..> StaticAssetService
  StaticAssetService ..> MimeTypeCatalog
  ApiRouter ..> HttpStatusMapper
  ApplicationLauncher ..> HttpControlServerService
  MainEntryPoint ..> CliArgumentParserService
  MainEntryPoint ..> ApplicationLauncher
```

## 3. Public Surface (first methods per class)

### `HttpControlServerService` (api)
Microservice managing embedded HTTP server lifecycle, socket binding, and daemon thread.

- `m_get_host() -> str` — Return server host IP.
- `m_get_port() -> int` — Return server listening port.
- `m_get_status() -> HttpServerStatus` — Return current server lifecycle status.
- `m_is_running() -> bool` — Return True if server is in RUNNING state.
- `m_get_server_url() -> str` — Return complete HTTP base URL.
- `m_get_static_service() -> StaticAssetService` — Return static asset service.
- `m_start() -> ServiceResult[bool]` — Bind port, configure handler, and launch server on a background daemon thread.
- `m_stop() -> ServiceResult[bool]` — Gracefully shut down server, abort active audio streams, and join daemon thread.

### `SimplyVoiceHttpRequestHandler` (api)
HTTP request handler routing requests to static files, REST endpoints, and live PCM stream.

- `m_send_bytes_response(status_code: int, content_type: str, data: bytes) -> bool` — Send a binary HTTP response with no-cache headers and no CORS header (`KD-014`).
- `m_send_json_response(status_code: int, payload: dict[str, object]) -> bool` — Send a JSON HTTP response.

### `ApiRouter` (api)
Central REST route registry and dispatcher returning (http_status, response_dict).

- `m_register_route(route: ApiRoute) -> bool` — Register an ApiRoute into the routing table.
- `m_get_routes() -> list[ApiRoute]` — Return shallow copy of registered ApiRoute entries.
- `m_get_route_count() -> int` — Return number of registered API routes.
- `m_has_path(clean_path: str) -> bool` — Return True if any registered route matches clean_path under any HTTP method.
- `m_dispatch(method: HttpMethod, raw_path: str, body_bytes: bytes=b'') -> tuple[int, dict[str, object]]` — Match route, parse JSON payload, invoke controller, and map result to HTTP status.

### `ApiRoute` (api)
Immutable route binding an HTTP verb, parameterized path regex, and controller callable.

- `m_get_method() -> HttpMethod` — Return HTTP verb.
- `m_get_template() -> str` — Return route template string.
- `m_matches_path(clean_path: str) -> bool` — Return True if clean_path matches this route's path regex regardless of verb.
- `m_match(method: HttpMethod, clean_path: str) -> dict[str, str] | None` — Return extracted path parameter dictionary if method and path match, else None.
- `m_invoke(path_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Execute bound controller handler and return its ServiceResult.

### `StaticAssetService` (api)
Resolves, sanitizes, and reads static assets safely within root_dir.

- `m_get_root_dir() -> Path` — Return the resolved root directory.
- `m_resolve_asset_path(url_path: str) -> Path | None` — Sanitize url_path and resolve to an absolute path within root_dir, or return None.
- `m_read_asset_bytes(asset_path: Path) -> bytes | None` — Read and return asset binary content, or None on error.
- `m_get_mime_type(asset_path: Path) -> str` — Return authoritative MIME type based on file suffix.
- `m_asset_exists(url_path: str) -> bool` — Check whether an asset exists without loading its contents.

### `MimeTypeCatalog` (api)
Authoritative mapping of file extensions to HTTP MIME types.

- `s_GetMimeForExtension(extension: str) -> str` — Return MIME Content-Type string for given extension (e.g. '.html').

### `HttpStatusMapper` (api)
Maps domain ServiceResult status codes & messages into HTTP status integers.

- `s_MapStatus(result: ServiceResult[dict[str, object]]) -> int` — Translate a ServiceResult into 200, 400, 404, 409, or 500.

### `BaseApiController` (api)
Abstract contract for domain REST controllers registering onto ApiRouter.

- `m_register_routes(router: ApiRouter) -> bool` — Bind all controller endpoints onto router.

### `HealthController` (api)
Exposes GET /api/health returning app version, uptime, and audio engine status, plus a `vad` block when a VAD reporter is bound.

- `m_register_routes(router: ApiRouter) -> bool` — Register GET /api/health.
- `m_get_health(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return server version, uptime in seconds, and engine status.

### `EngineControlController` (api)
Exposes GET /api/state, PUT /api/global, POST /api/monitor, POST /api/audio/loopback.

- `m_register_routes(router: ApiRouter) -> bool` — Register state, global settings, and monitoring toggle endpoints.
- `m_get_state(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return unified engine, graph, audition, monitor stream, recorder, and settings state.
- `m_apply_global_node_settings(dev_name: str | None, target_mode: NodeConfigMode | None) -> ServiceResult[bool]` — Apply input device name and app mode onto live nodes (runs on the DSP worker).
- `m_update_global(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Update global settings and reconfigure audio engine if stream settings changed.
- `m_set_monitor(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Enable or disable live in-browser monitoring; boots audio engine if needed.
- `m_set_loopback(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Switch or toggle speaker loopback capture target via POST /api/audio/loopback.

### `ApplicationLauncher` (app)
Application boot sequence manager, composition root, and signal lifecycle handler.

- `m_get_http_server() -> HttpControlServerService | None` — Return the HTTP server service instance if initiated.
- `m_get_audio_engine() -> AudioEngineService` — Return composed real-time AudioEngineService.
- `m_get_state_store() -> PipelineStateStoreService` — Return composed PipelineStateStoreService.
- `m_get_environment_policy() -> RuntimeEnvironmentPolicy` — Return active RuntimeEnvironmentPolicy.
- `m_is_running() -> bool` — Return True if application event loop is running.
- `m_start() -> ServiceResult[bool]` — Scan devices, hydrate saved user settings, apply output routing, start the audio engine and the HTTP control server.
- `m_stop() -> ServiceResult[bool]` — Gracefully stop recordings, audio engine, HTTP server, and flush settings.
- `m_signal_handler(signum: int, _frame: object) -> bool` — Handle POSIX/Windows interrupt signal by stopping cleanly.

### `CliArgumentParserService` (app)
Parses and validates CLI arguments into an AppLaunchOptions container.

- `s_ParseArguments(args: list[str]) -> ServiceResult[AppLaunchOptions]` — Parse raw argv strings into structured AppLaunchOptions.

## 4. Sequence
```mermaid
sequenceDiagram
  participant SimplyVoiceHttpRequestHandler
  participant ApiRouter
  participant HealthController
  participant StaticAssetService
  participant HttpStatusMapper
  SimplyVoiceHttpRequestHandler->>ApiRouter: match(method, path)
  ApiRouter->>HealthController: handle(request)
  SimplyVoiceHttpRequestHandler->>StaticAssetService: resolve(path)
  ApiRouter->>HttpStatusMapper: s_MapStatus(ServiceResult)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | ApiRoute / ApiRouter / HttpStatusMapper | api | `pytest tests/test_api/test_http_server_status_and_mime.py -q` |
| S2 | StaticAssetService + MimeTypeCatalog (path-traversal guard) | api | `pytest tests/test_api/test_static_asset_service.py -q` |
| S3 | Base/Health/Engine controllers and request handler | api | `pytest tests/test_api/test_server.py -q` |
| S4 | HttpControlServerService, CLI parser and launcher | api | `pytest tests/test_api/test_cli_argument_parser_service.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M02-01 | `tests/test_api/test_http_server_status_and_mime.py` | Status codes and MIME mapping |
| T-M02-02 | `tests/test_api/test_static_asset_service.py` | Static assets and traversal guard |
| T-M02-03 | `tests/test_api/test_server.py` | Server lifecycle and routes |
| T-M02-04 | `tests/test_api/test_cli_argument_parser_service.py` | CLI flags |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Stdlib http.server (ThreadingHTTPServer) is kept; no web framework (one class per directory, minimal dependencies).
- **D2**: Static root is frontend/webapp/dist (was design/mockup, archived to design/mockup_legacy).
- **D3**: Legacy flat files server.py/routes.py/controllers.py were split into per-class directories.

## 8. Research & References
- [RFC-9112] RFC 9112 HTTP/1.1: <https://www.rfc-editor.org/rfc/rfc9112>
- [PY-3] Python http.server: <https://docs.python.org/3/library/http.server.html>
