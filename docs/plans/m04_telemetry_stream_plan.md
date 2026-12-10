# M04 Plan v2.0: Real-Time Telemetry SSE Stream (Tasks 4-001 server, 4-002 webapp)

> **Status: Plan review (not approved for implementation).** Supersedes the legacy deck [`_legacy/m04_telemetry_stream_plan.html`](./_legacy/m04_telemetry_stream_plan.html) (v1): rebased onto the one-class-per-directory `src/api` layout and the Vue webapp; parameters updated from the 2026-12-09 research.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m04&tab=plan` (data: `docs/deck_data/plans/m04.json`).
> **Research**: [`../dsp_research/telemetry_streaming_and_metering.md`](../dsp_research/telemetry_streaming_and_metering.md) (WHATWG SSE, RFC 6202, EBU Tech 3341, rAF/Page Visibility, Python http.server).

## 0. Requirement Recap
The webapp polls `GET /api/telemetry/snapshot` every 160 ms (`TELEMETRY_POLL_MS`), about 6 Hz, below the EBU 10 Hz minimum for live meters, while the collector already emits packets every 16.6 ms (`TelemetryConstants.EMIT_INTERVAL_MS`) into a 32-packet queue. Goal: push packets at 30 Hz to the browser with bounded resources, keep the poll as fallback, and build the fan-out layer once for both telemetry and the M13 hook.
**Task 4-001** server: `TelemetryStreamService` + shared SSE layer + route. **Task 4-002** webapp: `TelemetryStreamClient` + bridge fallback. RTA spectrum stays out of scope (`rta: null`, M15).

## 1. Execution & Threading Model
- Audio thread: unchanged; `TelemetryCollectorService.m_collect_cycle` pushes into `TelemetrySpscQueue` (drop-oldest).
- Publisher thread (daemon, 30 Hz): `m_pop_latest()` is a non-consuming peek, so it coexists with the snapshot endpoint; serializes once; `SseClientRegistry.m_broadcast` pushes to per-client channels without blocking.
- HTTP handler threads (ThreadingHTTPServer, one per SSE client): block on `SseClientChannel.m_pop(timeout)`, write frames, send `: ping` every 15 s; socket write timeout 5 s disconnects slow clients.
- No allocation or blocking is added to audio callbacks.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `TelemetryStreamConstants` | constants | **new** | api | `src/api/telemetry_stream_constants/telemetry_stream_constants.py` |
| `TelemetryStreamPacketKeys` | constants | **new** | api | `src/api/telemetry_stream_packet_keys/telemetry_stream_packet_keys.py` |
| `SsePacketSerializer` | class | **new** | api | `src/api/sse_packet_serializer/sse_packet_serializer.py` |
| `SseClientChannel` | class | **new** | api | `src/api/sse_client_channel/sse_client_channel.py` |
| `SseClientRegistry` | class | **new** | api | `src/api/sse_client_registry/sse_client_registry.py` |
| `ITelemetryPacketSource` | interface | **new** | visualizer | `src/visualizer/i_telemetry_packet_source/i_telemetry_packet_source.py` |
| `TelemetryCollectorService` | class | **edit** | visualizer | `src/visualizer/telemetry_collector_service/telemetry_collector_service.py` |
| `PipelineTelemetryPacket` | class | **existing** | visualizer | `src/visualizer/pipeline_telemetry_packet/pipeline_telemetry_packet.py` |
| `TelemetryStreamService` | class | **new** | api | `src/api/telemetry_stream_service/telemetry_stream_service.py` |
| `ResonantHttpRequestHandler` | class | **edit** | api | `src/api/resonant_http_request_handler/resonant_http_request_handler.py` |
| `HttpControlServerService` | class | **edit** | api | `src/api/http_control_server_service/http_control_server_service.py` |
| `TelemetryController` | class | **edit** | api | `src/api/telemetry_controller/telemetry_controller.py` |
| `TelemetryStreamClient` | class | **new** | webapp | `frontend/webapp/src/workstation/telemetryStreamClient.ts` |
| `WsBridge` | class | **edit** | webapp | `frontend/webapp/src/workstation/wsBridge.ts` |

## 3. Class Diagram
```mermaid
classDiagram
  class TelemetryStreamConstants
  class TelemetryStreamPacketKeys
  class SsePacketSerializer
  class SseClientChannel
  class SseClientRegistry
  class ITelemetryPacketSource
  class TelemetryCollectorService
  class PipelineTelemetryPacket
  class TelemetryStreamService
  class ResonantHttpRequestHandler
  class HttpControlServerService
  class TelemetryController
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
  ResonantHttpRequestHandler ..> TelemetryStreamService
  HttpControlServerService *-- TelemetryStreamService
  TelemetryController ..> TelemetryStreamService
  WsBridge *-- TelemetryStreamClient
```

## 4. Signatures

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

### `TelemetryStreamPacketKeys` (new, api)
JSON keys of the versioned stream packet (v1).

- V = 'v'
- SEQ = 'seq'
- T_NS = 't_ns'
- DATA = 'data'
- RTA = 'rta' (always null until M15)

### `SsePacketSerializer` (new, api)
Pure functions that render Server-Sent-Events frames (bytes) for telemetry packets, comments and the retry preamble.

- `s_Frame(event: str, data_json: str, event_id: int | None) -> bytes`: One SSE frame: optional id, event, one data line per JSON line, blank line terminator.
- `s_Comment(text: str) -> bytes`: Keep-alive comment frame ': text\n\n'.
- `s_RetryPreamble(retry_ms: int) -> bytes`: 'retry: N\n\n' sent once per connection.
- `s_TelemetryFrame(packet: PipelineTelemetryPacket, seq: int) -> bytes`: Versioned v1 packet (seq, t_ns, data=packet dict, rta=null) as one frame.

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

### `ITelemetryPacketSource` (new, visualizer)
Read-only source of the newest telemetry packet (DIP boundary between the stream service and the collector).

- `m_pop_latest() -> ServiceResult[PipelineTelemetryPacket]`: Newest packet without consuming it (multiple readers are safe).

### `TelemetryCollectorService` (edit, visualizer)
Existing collector; now declared as implementing ITelemetryPacketSource (no behaviour change).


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

### `ResonantHttpRequestHandler` (edit, api)
Adds the SSE branch `__m_stream_telemetry_sse` (same pattern as `__m_stream_browser_monitor_pcm`) before the API dispatch in do_GET; sets the socket write timeout.

- telemetry_stream: TelemetryStreamService | None
- `do_GET() -> bool`: Routes ROUTE_TELEMETRY_STREAM to the SSE loop.

### `HttpControlServerService` (edit, api)
Receives the TelemetryStreamService, injects it into the handler class attributes, starts/stops it with the server.


### `TelemetryController` (edit, api)
Adds GET /api/telemetry/stream/status (JSON); /api/telemetry/snapshot unchanged.

- `m_get_stream_status() -> tuple[int, dict[str, object]]`: Stream status JSON.

### `TelemetryStreamClient` (new, webapp)
EventSource wrapper: start/stop, packet callback, visibility handling, fallback trigger after N errors.

- `start(onPacket: (p: TelemetryPacket) => void, onFallback: () => void): boolean`: Open the stream.
- `stop(): boolean`: Close the EventSource.
- `isConnected(): boolean`: True after the first packet.

### `WsBridge` (edit, webapp)
initBridge starts TelemetryStreamClient; the 160 ms pollTelemetry stays as fallback and as the file:// / offline path.

- `applyTelemetryPacket(d: TelemetryPacket): boolean`: Shared render path for stream and poll (extracted from pollTelemetry).

## 5. Constants & Parameters
| Constant | Value | Unit | Rationale |
|---|---|---|---|
| STREAM_RATE_HZ | 30 | Hz | >= 10 Hz EBU minimum; below display rAF |
| CHANNEL_CAPACITY (telemetry) | 2 | packets | latest wins |
| MAX_CLIENTS | 8 | clients | one thread each; browser connection limit |
| RETRY_MS | 1000 | ms | fast reconnect on localhost |
| KEEPALIVE_S | 15 | s | detect dead peers |
| SLOW_CLIENT_TIMEOUT_S | 5 | s | free the handler thread |
| PACKET_VERSION | 1 | - | `rta: null` placeholder |
| Poll fallback | 160 | ms | existing behaviour |

## 6. Sequence: Publish a packet to all clients
```mermaid
sequenceDiagram
  participant TelemetryStreamService
  participant ITelemetryPacketSource
  participant SsePacketSerializer
  participant SseClientRegistry
  participant SseClientChannel
  TelemetryStreamService->>ITelemetryPacketSource: m_pop_latest()
  TelemetryStreamService->>SsePacketSerializer: s_TelemetryFrame(pkt, seq)
  TelemetryStreamService->>SseClientRegistry: m_broadcast(frame)
  SseClientRegistry->>SseClientChannel: m_push(frame)
```

## 6. Sequence: Client connects, streams, disconnects
```mermaid
sequenceDiagram
  participant ResonantHttpRequestHandler
  participant TelemetryStreamService
  participant SseClientChannel
  ResonantHttpRequestHandler->>TelemetryStreamService: m_open_client()
  TelemetryStreamService->>SseClientChannel: retry preamble + latest packet
  ResonantHttpRequestHandler->>SseClientChannel: m_pop(keepalive_s)
  ResonantHttpRequestHandler->>TelemetryStreamService: m_close_client(ch)
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Constants, packet keys and SsePacketSerializer | api | `src/api/telemetry_stream_constants/telemetry_stream_constants.py`, `src/api/telemetry_stream_packet_keys/telemetry_stream_packet_keys.py`, `src/api/sse_packet_serializer/sse_packet_serializer.py` | `pytest tests/test_api/test_sse_packet_serializer.py -q` |
| S2 | SseClientChannel and SseClientRegistry | api | `src/api/sse_client_channel/sse_client_channel.py`, `src/api/sse_client_registry/sse_client_registry.py` | `pytest tests/test_api/test_sse_client_registry.py -q` |
| S3 | ITelemetryPacketSource and TelemetryStreamService (publisher thread) | api | `src/visualizer/i_telemetry_packet_source/i_telemetry_packet_source.py`, `src/api/telemetry_stream_service/telemetry_stream_service.py`, `src/visualizer/telemetry_collector_service/telemetry_collector_service.py` | `pytest tests/test_api/test_telemetry_stream_service.py -q` |
| S4 | HTTP route: SSE branch in the request handler, server wiring, status endpoint | api | `src/api/resonant_http_request_handler/resonant_http_request_handler.py`, `src/api/http_control_server_service/http_control_server_service.py`, `src/api/telemetry_controller/telemetry_controller.py` | `pytest tests/test_api/test_telemetry_stream_api.py -q` |
| S5 | Webapp TelemetryStreamClient and bridge fallback | webapp | `frontend/webapp/src/workstation/telemetryStreamClient.ts`, `frontend/webapp/src/workstation/wsBridge.ts` | `npm run check:standards; npm run typecheck; npm run build (in frontend/)` |
| S6 | Docs sync and manual test case TC22 | docs | `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `MANUAL_TESTING_PLAN.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all pending; tests are written before implementation)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-M04-01 | `tests/test_api/test_sse_packet_serializer.py` | `test_frame_has_id_event_data_and_blank_line` | SSE frame bytes are WHATWG-valid; multi-line JSON becomes multiple data lines; comment and retry frames. |  |
| T-M04-02 | `tests/test_api/test_sse_client_registry.py` | `test_channel_drops_oldest_when_full` | Capacity 2: pushing 3 frames keeps the newest 2 and reports dropped == 1. | dropped == 1 |
| T-M04-03 | `tests/test_api/test_sse_client_registry.py` | `test_channel_pop_times_out_with_warning` | m_pop(0.05) returns WARNING when empty. |  |
| T-M04-04 | `tests/test_api/test_sse_client_registry.py` | `test_registry_rejects_ninth_client` | 9th m_register returns ERROR; count stays 8. | max 8 |
| T-M04-05 | `tests/test_api/test_sse_client_registry.py` | `test_close_all_wakes_blocked_pop` | m_close_all releases a thread blocked in m_pop within 100 ms. | < 100 ms |
| T-M04-06 | `tests/test_api/test_telemetry_stream_service.py` | `test_publishes_at_stream_rate_and_dedupes` | Fake source + injected clock: 30 Hz cadence, duplicate timestamp_ns not re-sent. | 30 Hz +-10 % |
| T-M04-07 | `tests/test_api/test_telemetry_stream_service.py` | `test_stop_joins_thread_and_closes_clients` | m_stop returns True, thread not alive, all channels closed. | join < 1 s |
| T-M04-08 | `tests/test_api/test_telemetry_stream_api.py` | `test_stream_headers_and_first_packet` | GET /api/telemetry/stream: text/event-stream, no-cache, retry preamble and first data frame within 150 ms. | < 150 ms |
| T-M04-09 | `tests/test_api/test_telemetry_stream_api.py` | `test_disconnect_unregisters_client` | After the client closes, status clients returns to 0. |  |
| T-M04-10 | `tests/test_api/test_telemetry_stream_api.py` | `test_slow_client_is_disconnected` | A client that stops reading is dropped after SLOW_CLIENT_TIMEOUT_S (test uses a short timeout). | <= timeout + 1 s |
| T-M04-11 | `tests/test_api/test_telemetry_stream_api.py` | `test_snapshot_endpoint_unchanged` | GET /api/telemetry/snapshot output is unchanged (regression). |  |
| T-M04-12 | `MANUAL_TESTING_PLAN.md` | `TC22 live telemetry in the browser` | Manual: meters update smoothly via the stream; stopping the stream falls back to polling. | 30-60 FPS render |

## 9. Decisions & Open Questions
- **D1**: Transport is SSE (not WebSocket): one-way, built-in reconnect, plain HTTP; see docs/dsp_research/telemetry_streaming_and_metering.md.
- **D2**: The publisher reads the newest packet through ITelemetryPacketSource.m_pop_latest (non-consuming peek), so no single-consumer problem with the existing /api/telemetry/snapshot reader.
- **D3**: One publisher thread serializes once and broadcasts; each client costs one handler thread (ThreadingHTTPServer). Hard cap 8 clients; the 9th gets HTTP 503.
- **D4**: SseClientChannel capacity is per use: telemetry uses 2 (coalescing, latest wins, deviation from the legacy deck's 30-packet queue because stale telemetry has no value); the M13 hook (13-003) uses 30 because events must not be lost silently.
- **D5**: The webapp opens exactly ONE EventSource per page (HTTP/1.1 allows ~6 connections per origin; the monitor PCM stream and REST also need slots). The webapp never opens the VAD hook stream.
- **D6**: The 160 ms poller remains as fallback and for file:// / offline mode; after 3 consecutive EventSource errors the client switches to polling and retries the stream every 10 s.
- **O1**: DECIDED 2026-12-10 (user): same-origin only: no `Access-Control-Allow-Origin` header on the telemetry stream, plus a Host-header allow-list shared with 13-003. *(Was open: (security): existing PCM stream sends `Access-Control-Allow-Origin: *`. Recommendation: no ACAO header for the telemetry stream (same-origin only) plus a Host-header allow-list shared with 13-003 (Chrome Private Network Access + DNS rebinding concerns, see M13 dossier). Needs your decision.)*
- **O2**: DECIDED 2026-12-10 (user): no true-peak in the v1 packet (sample-peak/RMS only). *(Was open: expose true-peak in the packet (requires limiter-side oversampling output)? Proposed: no for v1 (sample-peak/RMS only).)*
- **O3**: DECIDED 2026-12-10 (user): no JS unit-test runner; behaviour is covered by Python-side API tests (also applies to Task 6-004). *(Was open: JS unit-test runner (e.g. vitest) as a devDependency vs Python-side API tests only; the allowed-library rule currently excludes it. Shared decision with Task 6-004.)*

## 10. Risks
- Thread cost: 8 idle SSE handlers on ThreadingHTTPServer (not yet measured; T-M04-09/10 cover cleanup, a load test is part of S4).
- Browser connection budget (~6 per origin over HTTP/1.1): mitigated by one EventSource per page (D5).
- `Access-Control-Allow-Origin: *` on a localhost stream (O1) is a data-exposure risk from any web page the user visits.
- Windows firewall/antivirus buffering of chunked responses: flush after every frame, `Cache-Control: no-cache`.

## 11. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan's status to `done`, flip the tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`.
