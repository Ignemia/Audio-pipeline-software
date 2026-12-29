# M04 Plan v3.0: Real-Time Telemetry SSE Stream (Tasks 4-001 server, 4-002 webapp)

> **Status: Implemented 2026-12-10** (automated gate green; manual Test Case 22 pending on hardware). Approved as v3.0 (agent_memory 20261210-020). See Deviations.
>
> **Companion plan**: Task 4-003 debug probes, [`m04_003_debug_probes_plan.md`](./m04_003_debug_probes_plan.md) (built after S5, docs synced together in S6/D6).
>
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m04&tab=plan` (data: `docs/deck_data/plans/m04.json`, `m04_t4003.json`).
>
> **Research**: [`../dsp_research/telemetry_streaming_and_metering.md`](../dsp_research/telemetry_streaming_and_metering.md) (WHATWG SSE, RFC 6202, EBU Tech 3341, rAF/Page Visibility, Python http.server).

## 0. Requirement Recap
The webapp polls `GET /api/telemetry/snapshot` every 160 ms (`TELEMETRY_POLL_MS`, about 6 Hz, below the EBU 10 Hz minimum for live meters) while the collector already produces a packet per 16.6 ms into a 32-packet drop-oldest queue. Goal: push packets at 30 Hz with bounded resources, keep the poll as fallback, and build the fan-out layer once for telemetry, the M13 hook and the debug routes.

**Task 4-001** server: `TelemetryStreamService` + shared SSE layer + `HostOriginGuard` + route + status endpoint.
**Task 4-002** webapp: `TelemetryStreamClient` + bridge fallback. *Scope correction (v3.0)*: the old task text (`mockup.js`, `Math.random()`) is obsolete; the Vue webapp already renders real snapshot telemetry by polling, so 4-002 switches the transport to the stream and keeps the poll as fallback. RTA stays out of scope (`rta: null` until M15; as built, M15 sends the spectrum on its own route and `rta` stays null).

## 1. Execution & Threading Model
- Audio thread: unchanged; `TelemetryCollectorService.m_collect_cycle` keeps the newest packet in one reference (planned with a drop-oldest queue, `TelemetrySpscQueue`, which was removed later).
- Publisher thread (daemon, 30 Hz): `m_get_latest()` (planned as `m_pop_latest`) is a non-consuming read, so it coexists with the snapshot endpoint; serializes once; `SseClientRegistry.m_broadcast` pushes into per-client channels without blocking.
- HTTP handler threads (ThreadingHTTPServer, one per SSE client): check `HostOriginGuard`, block on `SseClientChannel.m_pop(KEEPALIVE_S)`, write frames, send `: ping` every 15 s; socket timeout 5 s drops slow clients.
- Shutdown: `HttpControlServerService.m_stop` stops the stream service first (`m_close_all` wakes every blocked handler), then shuts the server down.
- No allocation or blocking is added to audio callbacks.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `ITelemetryPacketSource` | interface | **new** | visualizer | `src/visualizer/i_telemetry_packet_source/i_telemetry_packet_source.py` |
| `TelemetryCollectorService` | class | edit | visualizer | `src/visualizer/telemetry_collector_service/telemetry_collector_service.py` |
| `PipelineTelemetryPacket` | class | existing | visualizer | `src/visualizer/pipeline_telemetry_packet/pipeline_telemetry_packet.py` |
| `TelemetryStreamConstants` | constants | **new** | api | `src/api/telemetry_stream_constants/telemetry_stream_constants.py` |
| `TelemetryStreamPacketKeys` | constants | **new** | api | `src/api/telemetry_stream_packet_keys/telemetry_stream_packet_keys.py` |
| `SsePacketSerializer` | class | **new** | api | `src/api/sse_packet_serializer/sse_packet_serializer.py` |
| `SseClientChannel` | class | **new** | api | `src/api/sse_client_channel/sse_client_channel.py` |
| `SseClientRegistry` | class | **new** | api | `src/api/sse_client_registry/sse_client_registry.py` |
| `TelemetryStreamService` | class | **new** | api | `src/api/telemetry_stream_service/telemetry_stream_service.py` |
| `HostOriginGuard` | class | **new** | api | `src/api/host_origin_guard/host_origin_guard.py` |
| `SimplyVoiceHttpRequestHandler` | class | edit | api | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py` |
| `HttpControlServerService` | class | edit | api | `src/api/http_control_server_service/http_control_server_service.py` |
| `TelemetryController` | class | edit | api | `src/api/telemetry_controller/telemetry_controller.py` |
| `ApplicationLauncher` | class | edit | app | `src/app/application_launcher/application_launcher.py` |
| `TelemetryStreamClient` | class | **new** | webapp | `frontend/webapp/src/workstation/telemetryStreamClient.ts` |
| `WsBridge` | class | edit | webapp | `frontend/webapp/src/workstation/wsBridge.ts` |

## 3. Class Diagram
```mermaid
classDiagram
  class ITelemetryPacketSource
  class TelemetryCollectorService
  class PipelineTelemetryPacket
  class TelemetryStreamConstants
  class TelemetryStreamPacketKeys
  class SsePacketSerializer
  class SseClientChannel
  class SseClientRegistry
  class TelemetryStreamService
  class HostOriginGuard
  class SimplyVoiceHttpRequestHandler
  class HttpControlServerService
  class TelemetryController
  class ApplicationLauncher
  class TelemetryStreamClient
  class WsBridge
  ITelemetryPacketSource <|.. TelemetryCollectorService
  TelemetryStreamService ..> ITelemetryPacketSource
  TelemetryStreamService *-- SseClientRegistry
  TelemetryStreamService ..> SsePacketSerializer
  TelemetryStreamService ..> TelemetryStreamConstants
  SsePacketSerializer ..> TelemetryStreamPacketKeys
  SsePacketSerializer ..> PipelineTelemetryPacket
  SseClientRegistry *-- SseClientChannel
  SimplyVoiceHttpRequestHandler ..> TelemetryStreamService
  HttpControlServerService *-- TelemetryStreamService
  TelemetryController ..> TelemetryStreamService
  WsBridge *-- TelemetryStreamClient
  SimplyVoiceHttpRequestHandler ..> HostOriginGuard
  HttpControlServerService ..> HostOriginGuard
  ApplicationLauncher *-- TelemetryStreamService
  ApplicationLauncher *-- HostOriginGuard
```

## 4. Signatures

### `ITelemetryPacketSource` (new, visualizer)
Read-only source of the newest telemetry packet (DIP boundary between the stream service and the collector). TelemetryCollectorService.m_pop_latest already exists and already peeks (m_peek_latest() or the cached latest packet), so this step only declares the interface.

- `m_pop_latest() -> ServiceResult[PipelineTelemetryPacket]`: Newest packet without consuming it (multiple readers are safe).

### `TelemetryCollectorService` (edit, visualizer)
Existing collector; now declared as implementing ITelemetryPacketSource (no behaviour change).


### `PipelineTelemetryPacket` (existing, visualizer)
Existing immutable packet (timestamp_ns, levels, node metrics, counters); serialized by m_to_dict().


### `TelemetryStreamConstants` (new, api)
Route, event names, timing and capacity constants of the SSE telemetry stream.

- ROUTE_TELEMETRY_STREAM: str = '/api/telemetry/stream'
- STREAM_RATE_HZ: float = 30.0
- CHANNEL_CAPACITY: int = 2 (coalescing, latest wins)
- MAX_CLIENTS: int = 8
- RETRY_MS: int = 1000
- KEEPALIVE_S: float = 15.0
- SLOW_CLIENT_TIMEOUT_S: float = 5.0
- EVENT_NAME: str = 'telemetry'
- PACKET_VERSION: int = 1
- CONTENT_TYPE: str = 'text/event-stream; charset=utf-8'
- ROUTE_TELEMETRY_STREAM_STATUS: str = '/api/telemetry/stream/status'
- HTTP_FORBIDDEN: int = 403, HTTP_SERVICE_UNAVAILABLE: int = 503

### `TelemetryStreamPacketKeys` (new, api)
JSON keys of the versioned stream packet (v1).

- V = 'v'
- SEQ = 'seq'
- T_NS = 't_ns'
- DATA = 'data'
- RTA = 'rta' (always null; M15 uses its own route, `/api/spectrum/stream`)

### `SsePacketSerializer` (new, api)
Pure functions that render Server-Sent-Events frames (bytes) for telemetry packets, comments and the retry preamble.

- `s_Frame(event: str, data_json: str, event_id: int | None) -> bytes`: One SSE frame: optional id, event, one data line per JSON line, blank line terminator.
- `s_Comment(text: str) -> bytes`: Keep-alive comment frame ': text\n\n'.
- `s_RetryPreamble(retry_ms: int) -> bytes`: 'retry: N\n\n' sent once per connection.
- `s_TelemetryFrame(packet_dict: dict[str, object], timestamp_ns: int, seq: int) -> bytes`: Versioned v1 envelope {v, seq, t_ns, data, rta: null}; data is exactly PipelineTelemetryPacket.m_to_dict(), the same dict GET /api/telemetry/snapshot returns, so the webapp renders both through one function.

### `SseClientChannel` (new, api)
Bounded per-client frame queue with drop-oldest semantics; the HTTP handler thread blocks on it, the publisher never blocks.

- capacity: int
- dropped: int
- `m_push(frame: bytes) -> bool`: Non-blocking enqueue; drops the oldest frame when full.
- `m_pop(timeout_s: float) -> ServiceResult[bytes]`: Blocking dequeue; WARNING result on timeout (caller sends keep-alive), ERROR when closed.
- `m_close() -> bool`: Close and wake the waiting handler thread.
- `m_is_closed() -> bool`: True after m_close.
- `m_get_dropped_count() -> int`: Frames dropped by overflow (telemetry for the status endpoint).

### `SseClientRegistry` (new, api)
Thread-safe set of client channels with a hard cap; shared by the telemetry stream and the M13 VAD hook.

- max_clients: int
- `m_register(capacity: int) -> ServiceResult[SseClientChannel]`: Create a channel; ERROR result when the cap is reached (handler answers HTTP 503).
- `m_unregister(channel: SseClientChannel) -> bool`: Remove and close the channel (idempotent).
- `m_broadcast(frame: bytes) -> int`: Push the frame to every open channel; returns delivered count.
- `m_get_client_count() -> int`: Current number of registered channels.
- `m_close_all() -> bool`: Close every channel (server shutdown).

### `TelemetryStreamService` (new, api)
Owns the publisher thread: every 1/STREAM_RATE_HZ it reads the newest packet, skips duplicates by timestamp_ns, serializes once and broadcasts to all clients.

- source: ITelemetryPacketSource
- registry: SseClientRegistry
- seq: int
- `m_start() -> bool`: Start the publisher daemon thread (idempotent).
- `m_stop() -> bool`: Stop and join the thread; close all clients.
- `m_open_client() -> ServiceResult[SseClientChannel]`: Register a client; first frame is the retry preamble plus the latest packet.
- `m_close_client(channel: SseClientChannel) -> bool`: Unregister on disconnect.
- `m_get_status_dict() -> dict[str, object]`: clients, seq, dropped, rate_hz for GET /api/telemetry/stream/status.
- `m_get_stream_headers() -> dict[str, str]`: Content-Type text/event-stream, Cache-Control no-cache, Connection keep-alive, X-Accel-Buffering no.

### `HostOriginGuard` (new, api)
Allow-list check of the Host and Origin headers for the streaming and debug endpoints (DNS-rebinding and cross-site protection). Built in M04, reused unchanged by 13-003. Hostname-only match: the port is ignored so Docker port mappings keep working.

- allowed_hosts: frozenset[str]  # localhost, 127.0.0.1, ::1 + configured --http-host unless it is 0.0.0.0 / ::
- `s_Build(http_host: str) -> HostOriginGuard`: Loopback names plus the configured bind host (wildcard binds add nothing).
- `c_ParseHostname(value: str) -> str`: Lower-cased hostname from 'host:port', '[::1]:port' or an Origin URL; '' when unparsable.
- `m_is_allowed(host: str | None, origin: str | None) -> bool`: Host must be present and allowed; Origin absent (curl, same-origin GET) or its hostname allowed.
- `m_get_allowed_hosts() -> frozenset[str]`: For /api/telemetry/stream/status and the debug status.

### `SimplyVoiceHttpRequestHandler` (edit, api)
Adds ClassVars telemetry_stream and origin_guard and the SSE branch __m_stream_telemetry_sse, modelled on __m_stream_browser_monitor_pcm but without the wildcard CORS header and without chunked encoding (HTTP/1.0 response, Connection: close, EOF-delimited, which EventSource accepts).

- telemetry_stream: ClassVar[TelemetryStreamService | None] = None
- origin_guard: ClassVar[HostOriginGuard | None] = None
- `do_GET() -> bool`: Routes ROUTE_TELEMETRY_STREAM to the SSE loop before the monitor-PCM, recording and API branches.
- `__m_is_origin_allowed() -> bool`: origin_guard.m_is_allowed(self.headers['Host'], self.headers.get('Origin')); True when no guard is bound.
- `__m_stream_telemetry_sse() -> bool`: 403 if the guard refuses, 503 if m_open_client fails (cap), else: send headers, settimeout(SLOW_CLIENT_TIMEOUT_S), TCP_NODELAY, then loop ch.m_pop(KEEPALIVE_S): OK -> write+flush, WARNING -> ': ping' comment, ERROR (closed) -> end; exits on shutdown_flag or socket error; finally m_close_client.

### `HttpControlServerService` (edit, api)
Constructor gains telemetry_stream and origin_guard (both optional); __m_create_bound_handler_class injects them; m_start starts the stream after the socket binds; m_stop stops the stream first (closes channels, wakes blocked handler threads) and then shuts the server down (daemon_threads is already True).

- `__init__(..., telemetry_stream: TelemetryStreamService | None = None, origin_guard: HostOriginGuard | None = None) -> None`: Store the two new optional dependencies.

### `TelemetryController` (edit, api)
Constructor gains stream: TelemetryStreamService | None; registers GET /api/telemetry/stream/status only when a stream is bound; /api/telemetry/snapshot unchanged.

- `m_get_stream_status() -> tuple[int, dict[str, object]]`: Stream status JSON.

### `ApplicationLauncher` (edit, app)
Builds TelemetryStreamService(source=self.m_telemetry) and HostOriginGuard.s_Build(options.m_get_http_host()) and passes them to TelemetryController and HttpControlServerService (about 12 added lines; file is 409 lines).


### `TelemetryStreamClient` (new, webapp)
EventSource wrapper for '/api/telemetry/stream': parses the v1 envelope and hands envelope.data to onPacket; closes on document.hidden and reopens on visible; after STREAM_ERROR_LIMIT consecutive errors closes and calls onFallback.

- STREAM_ERROR_LIMIT = 3
- STREAM_RETRY_MS = 10000
- `start(onPacket: (p: TelemetryPacket) => void, onFallback: () => void): boolean`: Open the stream.
- `stop(): boolean`: Close the EventSource.
- `isConnected(): boolean`: True after the first packet.

### `WsBridge` (edit, webapp)
applyTelemetryPacket is extracted from pollTelemetry (wsBridge.ts lines 242-259) so stream and poll share one render path; initBridge starts the stream on http(s) and the 160 ms poller only as fallback (file:// or after STREAM_ERROR_LIMIT errors), retrying the stream every STREAM_RETRY_MS and stopping the poller on the first stream packet.

- `applyTelemetryPacket(d: TelemetryPacket): boolean`: Shared render path for stream and poll (extracted from pollTelemetry).
- `startTelemetryPolling(): boolean`: Start the 160 ms poll interval (idempotent) and schedule a stream retry.
- `stopTelemetryPolling(): boolean`: Clear the poll interval once the stream delivers again.

## 5. Constants & Parameters
| Constant | Value | Unit | Rationale |
|---|---|---|---|
| STREAM_RATE_HZ | 30 | Hz | >= 10 Hz EBU minimum; below display rAF |
| CHANNEL_CAPACITY (telemetry) | 2 | packets | latest wins |
| MAX_CLIENTS | 8 | clients | one thread each; browser connection budget |
| RETRY_MS | 1000 | ms | fast reconnect on localhost |
| KEEPALIVE_S | 15 | s | detect dead peers |
| SLOW_CLIENT_TIMEOUT_S | 5 | s | free the handler thread |
| PACKET_VERSION | 1 | - | `rta: null` placeholder |
| STREAM_ERROR_LIMIT (webapp) | 3 | errors | then fall back to polling |
| STREAM_RETRY_MS (webapp) | 10000 | ms | stream retry while polling |
| Poll fallback | 160 | ms | existing behaviour |
| Allowed hosts | localhost, 127.0.0.1, ::1, --http-host | - | D8; hostname only |

## 6.1 Sequence: Publish a packet to all clients
```mermaid
sequenceDiagram
  participant TelemetryStreamService
  participant ITelemetryPacketSource
  participant SsePacketSerializer
  participant SseClientRegistry
  participant SseClientChannel
  TelemetryStreamService->>ITelemetryPacketSource: m_pop_latest()
  Note over ITelemetryPacketSource: every 33 ms; skip if timestamp_ns unchanged
  TelemetryStreamService->>SsePacketSerializer: s_TelemetryFrame(pkt, seq)
  Note over SsePacketSerializer: serialized once
  TelemetryStreamService->>SseClientRegistry: m_broadcast(frame)
  Note over SseClientRegistry: non-blocking
  SseClientRegistry->>SseClientChannel: m_push(frame)
  Note over SseClientChannel: drop-oldest when full
```

## 6.2 Sequence: Client connects, streams, disconnects
```mermaid
sequenceDiagram
  participant SimplyVoiceHttpRequestHandler
  participant HostOriginGuard
  participant TelemetryStreamService
  participant SseClientChannel
  SimplyVoiceHttpRequestHandler->>HostOriginGuard: m_is_allowed(Host, Origin)
  Note over HostOriginGuard: False -> 403
  SimplyVoiceHttpRequestHandler->>TelemetryStreamService: m_open_client()
  Note over TelemetryStreamService: cap reached -> 503
  TelemetryStreamService->>SseClientChannel: retry preamble + latest packet
  SimplyVoiceHttpRequestHandler->>SseClientChannel: m_pop(KEEPALIVE_S)
  Note over SseClientChannel: timeout -> ': ping'
  SimplyVoiceHttpRequestHandler->>TelemetryStreamService: m_close_client(ch)
  Note over TelemetryStreamService: finally
```

## 7. Implementation Steps (bottom-up; tests first, full gate after every step)
| Step | Title | Layer | Files | Tests | Gate |
|---|---|---|---|---|---|
| S1 | Constants, packet keys, SsePacketSerializer, HostOriginGuard | api | `src/api/telemetry_stream_constants/telemetry_stream_constants.py`, `src/api/telemetry_stream_packet_keys/telemetry_stream_packet_keys.py`, `src/api/sse_packet_serializer/sse_packet_serializer.py`, `src/api/host_origin_guard/host_origin_guard.py` | T-M04-01, T-M04-13 | `pytest tests/test_api/test_sse_packet_serializer.py tests/test_api/test_host_origin_guard.py -q` |
| S2 | SseClientChannel and SseClientRegistry | api | `src/api/sse_client_channel/sse_client_channel.py`, `src/api/sse_client_registry/sse_client_registry.py` | T-M04-02, T-M04-03, T-M04-04, T-M04-05 | `pytest tests/test_api/test_sse_client_registry.py -q` |
| S3 | ITelemetryPacketSource and TelemetryStreamService (publisher thread) | visualizer + api | `src/visualizer/i_telemetry_packet_source/i_telemetry_packet_source.py`, `src/visualizer/telemetry_collector_service/telemetry_collector_service.py`, `src/api/telemetry_stream_service/telemetry_stream_service.py` | T-M04-06, T-M04-07 | `pytest tests/test_api/test_telemetry_stream_service.py -q` |
| S4 | SSE route + guard in the handler, server and launcher wiring, status endpoint | api + app | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py`, `src/api/http_control_server_service/http_control_server_service.py`, `src/api/telemetry_controller/telemetry_controller.py`, `src/app/application_launcher/application_launcher.py` | T-M04-08, T-M04-09, T-M04-10, T-M04-11, T-M04-14, T-M04-15, T-M04-16 | `pytest tests/test_api/test_telemetry_stream_api.py -q; then full gate; restart main.py` |
| S5 | Webapp TelemetryStreamClient and bridge fallback | webapp | `frontend/webapp/src/workstation/telemetryStreamClient.ts`, `frontend/webapp/src/workstation/wsBridge.ts` | T-M04-12 | `npm run check:standards; npm run typecheck; npm run build (frontend/webapp); restart main.py` |
| S6 | Docs sync (with Task 4-003 D6) | docs | `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `MANUAL_TESTING_PLAN.md`, `POC_DEVELOPMENT_PLAN.md`, `CHANGELOG.md` | T-M04-12 | `py tools/docs_extractor/__init__.py; py tools/docs_extractor/__init__.py --verify` |

### 7a. Combined M04 execution order
Built strictly in this order, one step at a time (no parallel agents), each step = tests first -> code -> full gate (`ruff check .`, `pyrefly check --enabled-ignores pyre .`, `pytest tests/architecture/ -q`, `pytest -q`) -> commit when asked:

1. **S1 -> S4** (this plan): server stream; restart `main.py` with the same flags after S4.
2. **S5** (this plan): webapp client; rebuild `frontend/webapp`, restart `main.py`.
3. **D1 -> D5** ([4-003 plan](./m04_003_debug_probes_plan.md)): debug probes; D3 and D5 reuse `HostOriginGuard` and the handler ClassVar injection added in S4.
4. **S6 + D6**: one docs sync for the whole milestone, deck regeneration, `--verify`.
5. `/code-review` of the M04 range, fix findings.
6. User runs TC22 (stream), TC24 (probes) and the TC17 restart leg (checklist #1); then Phase 1 is marked complete.

## 8. TDD Test Contract (all written)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-M04-01 | `tests/test_api/test_sse_packet_serializer.py` | `test_frame_has_id_event_data_and_blank_line` | SSE frame bytes are WHATWG-valid; multi-line JSON becomes multiple data lines; comment and retry frames. |  |
| T-M04-02 | `tests/test_api/test_sse_client_registry.py` | `test_channel_drops_oldest_when_full` | Capacity 2: pushing 3 frames keeps the newest 2 and reports dropped == 1. | dropped == 1 |
| T-M04-03 | `tests/test_api/test_sse_client_registry.py` | `test_channel_pop_times_out_with_warning` | m_pop(0.05) returns WARNING when empty. |  |
| T-M04-04 | `tests/test_api/test_sse_client_registry.py` | `test_registry_rejects_ninth_client` | 9th m_register returns ERROR; count stays 8. | max 8 |
| T-M04-05 | `tests/test_api/test_sse_client_registry.py` | `test_close_all_wakes_blocked_pop` | m_close_all releases a thread blocked in m_pop within 100 ms. | < 100 ms |
| T-M04-06 | `tests/test_api/test_telemetry_stream_service.py` | `test_publishes_at_stream_rate_and_dedupes` | Fake source + injected clock: 30 Hz cadence; a packet with an unchanged timestamp_ns is not re-sent. | 30 Hz +-10 % |
| T-M04-07 | `tests/test_api/test_telemetry_stream_service.py` | `test_stop_joins_thread_and_closes_clients` | m_stop returns True, thread not alive, all channels closed. | join < 1 s |
| T-M04-08 | `tests/test_api/test_telemetry_stream_api.py` | `test_stream_headers_and_first_packet` | GET /api/telemetry/stream: text/event-stream, no-cache, retry preamble and first data frame within 150 ms. | < 150 ms |
| T-M04-09 | `tests/test_api/test_telemetry_stream_api.py` | `test_disconnect_unregisters_client` | After the client closes, status clients returns to 0. |  |
| T-M04-10 | `tests/test_api/test_telemetry_stream_api.py` | `test_slow_client_is_disconnected` | A client that stops reading is dropped after SLOW_CLIENT_TIMEOUT_S (test uses a short timeout). | <= timeout + 1 s |
| T-M04-11 | `tests/test_api/test_telemetry_stream_api.py` | `test_snapshot_endpoint_unchanged` | GET /api/telemetry/snapshot output is unchanged (regression). |  |
| T-M04-12 | `MANUAL_TESTING_PLAN.md` | `TC22 live telemetry in the browser` | Manual: meters update smoothly via the stream; killing the stream falls back to polling; stream resumes within 10 s. | 30-60 FPS render |
| T-M04-13 | `tests/test_api/test_host_origin_guard.py` | `test_allows_loopback_names_with_any_port` | localhost/127.0.0.1/[::1] with any port and the configured --http-host pass; evil.example Host or Origin is refused; 0.0.0.0 bind adds nothing; missing Host is refused. |  |
| T-M04-14 | `tests/test_api/test_telemetry_stream_api.py` | `test_foreign_host_gets_403_and_no_cors_header` | Raw socket GET with Host: evil.example -> 403; allowed request carries no Access-Control-Allow-Origin header. |  |
| T-M04-15 | `tests/test_api/test_telemetry_stream_api.py` | `test_second_client_gets_503_and_status_reports_fields` | With MAX_CLIENTS patched to 1, the 2nd connection gets 503; /api/telemetry/stream/status reports clients, seq, dropped, rate_hz, allowed_hosts. |  |
| T-M04-16 | `tests/test_api/test_telemetry_stream_api.py` | `test_server_stop_ends_open_streams` | HttpControlServerService.m_stop with an open stream client returns within 1 s and the client reads EOF. | < 1 s |

## 9. Decisions
- **D1**: Transport is SSE (not WebSocket): one-way, built-in reconnect, plain HTTP; see docs/dsp_research/telemetry_streaming_and_metering.md.
- **D2**: The publisher reads the newest packet through ITelemetryPacketSource.m_pop_latest (non-consuming peek), so no single-consumer problem with the existing /api/telemetry/snapshot reader.
- **D3**: One publisher thread serializes once and broadcasts; each client costs one handler thread (ThreadingHTTPServer). Hard cap 8 clients; the 9th gets HTTP 503.
- **D4**: SseClientChannel capacity is per use: telemetry uses 2 (coalescing, latest wins, deviation from the legacy deck's 30-packet queue because stale telemetry has no value); the M13 hook (13-003) uses 30 because events must not be lost silently.
- **D5**: The webapp opens one telemetry EventSource per page. Since M15 the spectrum (`/api/spectrum/stream`) opens a second one while the equalizer popup shows it. With the monitor PCM stream that is up to three long-lived requests of the ~6 HTTP/1.1 connections per origin, which leaves about three for REST. The webapp never opens the VAD hook stream.
- **D6**: The 160 ms poller remains as fallback and for file:// / offline mode; after 3 consecutive EventSource errors the client switches to polling and retries the stream every 10 s.
- **D7**: O1 decided 2026-12-10: same-origin only. The telemetry stream sends no Access-Control-Allow-Origin header and is guarded by HostOriginGuard (built here, reused by 13-003 and the 4-003 debug routes). Existing wildcard CORS on other routes is out of scope and logged for later. (Since resolved: `KD-014`, no `Access-Control-*` header is sent.)
- **D8**: Allow-list decided 2026-12-10: localhost, 127.0.0.1, ::1 plus the configured --http-host; hostname-only match so Docker port mappings (host port != 8765) still work.
- **D9**: O2 decided 2026-12-10: no true-peak in the v1 packet (sample-peak and RMS only).
- **D10**: O3 decided 2026-12-10: no JS unit-test runner; webapp behaviour is covered by Python API tests, check:standards/typecheck/build and manual TC22. (Later the webapp got a test runner, `node --test tests/*.test.ts`.)
- **D11**: Stream framing: HTTP/1.0 response with Connection: close and no Content-Length (EOF-delimited), not chunked; data is the unchanged snapshot dict inside a v1 envelope.

## 10. Implementation Notes From the Code Audit (2026-12-10)
- `TelemetryCollectorService.m_pop_latest` (line 144) already peeks (`m_peek_latest() or __m_latest_packet`); S3 only adds `ITelemetryPacketSource` as its base class.
- `/api/telemetry/snapshot` returns `PipelineTelemetryPacket.m_to_dict()`; the stream's `data` field is that same dict, so `applyTelemetryPacket` in `wsBridge.ts` is shared by stream and poll.
- `SimplyVoiceHttpRequestHandler` is 332 lines; the SSE branch copies the structure of `__m_stream_browser_monitor_pcm` (lines 71-122) minus `Access-Control-Allow-Origin: *` and chunked framing. Budget after S4 + 4-003 D3: <= 450 lines; if it grows past that, extract an `SseResponseWriter` class.
- Dependencies reach the handler only as ClassVars injected by `HttpControlServerService.__m_create_bound_handler_class`; S4 adds `telemetry_stream` and `origin_guard` there (4-003 needs no ClassVar: its `RuntimeLog` is a static facade).
- `ApiRouter.m_dispatch` strips the query string; the new status route takes no parameters.
- `ApplicationLauncher` is 409 lines; S4 adds about 12. Debug-probe wiring goes through a separate `DiagnosticsBootstrapper` (4-003) to stay under 500.
- `-h` already means `--http` in `CliArgumentParserService` (help is `--help`); no new short flags.
- Thread cost check in S4: open 8 streams in a test, assert the 9th gets 503 and all 8 handler threads exit after `m_stop`.

## 11. Risks
- Thread cost: 8 idle SSE handlers on ThreadingHTTPServer (T-M04-09/10/15/16 cover cleanup and cap).
- Browser connection budget (~6 per origin over HTTP/1.1): at most two EventSources per page (telemetry, and the spectrum while it is shown) plus the monitor PCM stream (D5).
- Windows firewall/antivirus buffering of streamed responses: flush after every frame, `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- Remaining wildcard CORS on the monitor PCM stream and REST routes: out of scope (D7), to be logged in `KNOWN_DEFECTS.md` during S6 (logged as `KD-014`, resolved since).

## 12. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan to `done` and its tests to `written`, update `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` (TC22 from PLANNED to pending), `KNOWN_DEFECTS.md` (wildcard CORS entry) and `CHANGELOG.md`; mark `HostOriginGuard` as existing in the 13-003 plan (done in v3.0 already).

## Deviations (implementation 2026-12-10)
- **V1**: The retry preamble is written by the HTTP handler directly, not queued in the 2-frame channel (the next packet would evict it); `m_open_client` seeds the channel with the newest frame only.
- **V2**: Stream responses are HTTP/1.1 close-delimited (`Connection: close`, no chunking) because the handler's `protocol_version` is HTTP/1.1 (the plan text said HTTP/1.0); D11 unchanged otherwise.
- **V3**: `TelemetryStreamService` takes an injectable clock and wait function and exposes `m_publish_once` / `m_run_loop`, so the 30 Hz cadence test is deterministic.
- **V4**: `GET /api/telemetry/stream/status` is a normal router route returning a `ServiceResult` (router convention, not a tuple); `TelemetryController` gained optional `stream` and `guard` parameters and the status adds `allowed_hosts`.
- **V5**: Stream refusals (403 foreign Host/Origin, 503 client cap) are written by `__m_send_stream_error` without any CORS header.
- **V6**: Test helpers live in `tests/support/<name>/` (`FakeTelemetrySource`); `tests/test_api/test_gui_contract.py` now knows the stream routes.
- **V7**: Webapp: stream packets are applied at most once per animation frame; the 160 ms poll stops on the first stream packet and is the fallback after 3 errors or a refused stream. Not browser-verified by the agent (manual TC22).
- **V8**: `SimplyVoiceHttpRequestHandler` grew to about 470 lines (limit 500); no extraction was needed.

- **V9** (addition 2026-12-10, debug quality fixes): the snapshot / stream packet gained `deadline_miss_count` (cumulative blocks slower than their deadline) and `max_dsp_us` (slowest block of the last 1-2 s); existing keys are unchanged.
- **V10** (names as the code has them now, sections 3 to 7): `CONTENT_TYPE`, `RETRY_MS`, `KEEPALIVE_S` and `CHANNEL_CAPACITY` are in `SseStreamConstants`, not `TelemetryStreamConstants`; `m_get_stream_headers` is defined on `BaseSseStreamService`, the base class of `TelemetryStreamService`, and returns `Connection: close`; the handler method is `__m_stream_sse(stream, name)`, shared by all streams, not `__m_stream_telemetry_sse`; `WsBridge` is the module `wsBridge.ts`, not a class.

## References
- TS-1: [WHATWG HTML: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- TS-2: [MDN: Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- TS-3: [RFC 6202: Long Polling and Streaming in Bidirectional HTTP](https://www.rfc-editor.org/rfc/rfc6202)
- TS-7: [EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf)
- TS-6: [Python http.server](https://docs.python.org/3/library/http.server.html)
- TS-8: [RFC 6454: The Web Origin Concept](https://www.rfc-editor.org/rfc/rfc6454)
- TS-9: [RFC 9110 section 7.2: Host and :authority](https://www.rfc-editor.org/rfc/rfc9110#section-7.2)
