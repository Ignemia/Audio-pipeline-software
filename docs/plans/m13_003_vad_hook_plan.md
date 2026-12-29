# M13 Plan v2.0 (as-built): Multi-Client VAD Push Hook (SSE) for External Push-to-Talk

> **Status: done (as-built v2.0).** Implemented bottom-up (S1-S5); the planned `PttKeySender` is not built (decision O2). Deviations are listed in section 9 (D6-D9).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13003.json`).
> **Research**: local M13 dossier section 3f (WHATWG SSE, Chrome Private Network Access, MDN CORS, Microsoft SendInput/UIPI).

## 0. Requirement Recap
The node already publishes edge events into a lock-free ring (`VadEdgePublisher`, `SpeechGateEventRing`, `IVoiceActivitySource`), but nothing delivers them to external apps. External push-to-talk tools need low-latency, multi-client, fail-safe edge delivery.

## 1. Execution & Threading Model
- Audio thread: pushes edges into the ring (no allocation), unchanged.
- Broadcaster thread (daemon): polls the rings every <= 2 ms, serializes once, broadcasts to per-client channels; heartbeat (keep-alive comment) after 1 s of idle time.
- HTTP handler threads: one per client, blocked on their channel, `TCP_NODELAY`, immediate flush; 8-client cap of the hook's own registry (telemetry has its own).

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `VoiceActivityEvent` | class | **existing** | dsp_core | `src/dsp_core/voice_activity_event/voice_activity_event.py` |
| `IVoiceActivitySource` | interface | **edit** | dsp_core | `src/dsp_core/i_voice_activity_source/i_voice_activity_source.py` |
| `SpeechGateEventRing` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_gate_event_ring/speech_gate_event_ring.py` |
| `VadEdgePublisher` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_edge_publisher/vad_edge_publisher.py` |
| `SpeechGateNode` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py` |
| `SseClientRegistry` | class | **edit** | api | `src/api/sse_client_registry/sse_client_registry.py` |
| `SseClientChannel` | class | **edit** | api | `src/api/sse_client_channel/sse_client_channel.py` |
| `SsePacketSerializer` | class | **edit** | api | `src/api/sse_packet_serializer/sse_packet_serializer.py` |
| `VadHookConstants` | class | **new** | api | `src/api/vad_hook_constants/vad_hook_constants.py` |
| `ISseStreamService` | interface | **new** | api | `src/api/i_sse_stream_service/i_sse_stream_service.py` |
| `BaseSseStreamService` | class | **existing** | api | `src/api/base_sse_stream_service/base_sse_stream_service.py` |
| `VadHookBroadcasterService` | class | **new** | api | `src/api/vad_hook_broadcaster_service/vad_hook_broadcaster_service.py` |
| `VadHookController` | class | **new** | api | `src/api/vad_hook_controller/vad_hook_controller.py` |
| `HostOriginGuard` | class | **existing** | api | `src/api/host_origin_guard/host_origin_guard.py` |
| `SimplyVoiceHttpRequestHandler` | class | **edit** | api | `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py` |
| `HttpControlServerService` | class | **edit** | api | `src/api/http_control_server_service/http_control_server_service.py` |
| `AudioPipelineService` | class | **edit** | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `SpeechGateApiWiring` | class | **new** | app | `src/app/speech_gate_api_wiring/speech_gate_api_wiring.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class VoiceActivityEvent
  class IVoiceActivitySource
  class SpeechGateEventRing
  class VadEdgePublisher
  class SpeechGateNode
  class SseClientRegistry
  class SseClientChannel
  class SsePacketSerializer
  class VadHookConstants
  class ISseStreamService
  class BaseSseStreamService
  class VadHookBroadcasterService
  class VadHookController
  class HostOriginGuard
  class SimplyVoiceHttpRequestHandler
  class HttpControlServerService
  class AudioPipelineService
  class SpeechGateApiWiring
  VadHookBroadcasterService ..> IVoiceActivitySource
  VadHookBroadcasterService *-- SseClientRegistry
  SseClientRegistry *-- SseClientChannel
  VadHookBroadcasterService ..> SsePacketSerializer
  VadHookBroadcasterService ..> VadHookConstants
  VadHookBroadcasterService <|.. ISseStreamService
  BaseSseStreamService <|-- VadHookBroadcasterService
  VadHookController ..> VadHookBroadcasterService
  SimplyVoiceHttpRequestHandler ..> ISseStreamService
  SimplyVoiceHttpRequestHandler ..> HostOriginGuard
  HttpControlServerService ..> VadHookBroadcasterService
  SpeechGateApiWiring ..> VadHookController
  VadEdgePublisher ..> SpeechGateEventRing
  SpeechGateNode ..> VadEdgePublisher
  SpeechGateNode <|.. IVoiceActivitySource
  AudioPipelineService ..> IVoiceActivitySource
  SsePacketSerializer ..> VoiceActivityEvent
```

## 4. Signatures

### `VoiceActivityEvent` (existing, dsp_core)
One gate decision (edge or snapshot) with the context external hooks need.

- `m_to_dict() -> dict[str, object]`: Serialize to the JSON-safe hook payload.

### `IVoiceActivitySource` (edit, dsp_core)
A node whose decisions are broadcast (push hook, virtual push-to-talk).

- `m_get_vad_snapshot() -> VoiceActivityEvent`: Return the latest decision (status polling).
- `m_consume_vad_events(out: list[VoiceActivityEvent], max_n: int) -> int`: Move up to max_n pending edge events into out; returns the count (broadcaster).
- `m_is_vad_broadcast_enabled() -> bool`: Return False for audition shadow clones, which must never drive external hooks.
- `m_release_vad(reason: VoiceActivityReason) -> bool`: DSP thread: publish active:false now when the node stops being processed.
- `m_reload_vad_model(prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]`: DSP thread: install the prepared detector (never builds). Now declared by `IVoiceModelHost`, not by `IVoiceActivitySource`.
- `m_get_vad_status() -> VadStatus`: Return node_id, active, probability, state, backend, model_loaded and vad_fault.

### `SpeechGateEventRing` (existing, dsp_nodes)
Fixed-capacity FIFO; when full the newest event is dropped and counted.


### `VadEdgePublisher` (existing, dsp_nodes)
active:true is published at decision time (L ms of free pre-roll before the audio);

- `m_force_inactive(reason: VoiceActivityReason) -> bool`: Immediately publish active:false (bypass, fault, stop) if currently active.
- `m_consume(out: list[VoiceActivityEvent], max_n: int) -> int`: Broadcaster thread: pop queued edges.

### `SpeechGateNode` (edit, dsp_nodes)
Gates delayed audio on speech; OBSERVE is a unity pass-through that only publishes.

- `m_get_vad_snapshot() -> VoiceActivityEvent`: Return the currently published hook state.
- `m_get_vad_status() -> VadStatus`: Return the hook state merged with model_loaded / vad_fault telemetry.
- `m_consume_vad_events(out: list[VoiceActivityEvent], max_n: int) -> int`: Broadcaster thread: pop pending edge events.
- `m_is_vad_broadcast_enabled() -> bool`: False for audition shadow clones.
- `m_release_vad(reason: VoiceActivityReason) -> bool`: Unwired from the chain: release the hook and forget the decision (no stale re-press).
- `m_reload_vad_model(prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]` (of `IVoiceModelHost`): DSP thread: install the prepared detector (no restart).

### `SseClientRegistry` (edit, api)
Registers, broadcasts to and closes client channels; never blocks the publisher.

- `m_wait_drained(timeout_s: float) -> bool`: Block until every channel has handed its queued frames to a handler (or timeout).

### `SseClientChannel` (edit, api)
The publisher never blocks on it; the HTTP handler thread blocks in m_pop.

- `m_get_pending_count() -> int`: Return frames queued but not yet written by the handler thread.

### `SsePacketSerializer` (edit, api)
Renders WHATWG-valid SSE frames, comments, the retry preamble and v1 telemetry packets.

- `s_VadFrame(event: VoiceActivityEvent) -> bytes`: Render one speech edge as an 'event: vad' frame whose id is the node edge sequence.
- `s_VadSnapshotFrame(events: list[VoiceActivityEvent]) -> bytes`: Render the connect-time state of every source as one 'event: snapshot' frame.

### `VadHookConstants` (new, api)
Routes, event names, timing and capacity constants of the VAD hook (plan 13-003).


### `ISseStreamService` (new, api)
A broadcaster the handler can attach one blocking client thread to.

- `m_open_client() -> ServiceResult[SseClientChannel]`: Register a client channel (ERROR result when the client cap is reached).
- `m_close_client(channel: SseClientChannel) -> bool`: Unregister a client channel on disconnect.
- `m_get_stream_headers() -> dict[str, str]`: Return the SSE response headers.
- `m_get_keepalive_s() -> float`: Return the idle interval after which a keep-alive comment is written.
- `m_get_retry_ms() -> int`: Return the reconnect hint sent once as the SSE retry field.
- `m_get_capacity_message() -> str`: Return the 503 message used when the client cap is reached.

### `BaseSseStreamService` (existing, api)
Base class of the stream services: headers, keep-alive interval and reconnect hint; a stream overrides what differs.

- `m_get_stream_headers() -> dict[str, str]`: Return the SSE response headers (no CORS header: same rule as telemetry).

### `VadHookBroadcasterService` (new, api)
Polls every primary speech source, serializes each edge once and never blocks on clients.

- `m_start() -> bool`: Start the broadcaster daemon thread (idempotent).
- `m_run_loop() -> bool`: Poll the sources every POLL_MS until a stop is requested.
- `m_poll_once() -> int`: Broadcast every pending edge, release vanished sources and expire the test hold.
- `m_inject_test_event(active: bool, hold_ms: int) -> ServiceResult[bool]`: Broadcast a synthetic PTT test edge; an active edge auto-releases after hold_ms.
- `m_stop() -> bool`: Stop, drain pending edges, release every active source, flush clients and close them.
- `m_open_client() -> ServiceResult[SseClientChannel]`: Register a client and seed it with one snapshot frame of every source's state.
- `m_close_client(channel: SseClientChannel) -> bool`: Unregister a client on disconnect.
- `m_get_keepalive_s() -> float`: Return the idle interval after which a heartbeat comment is written.
- `m_get_retry_ms() -> int`: Return the reconnect hint sent to the client as the SSE retry field.
- `m_get_capacity_message() -> str`: Return the 503 message used when the client cap is reached.
- `m_get_status_dict() -> dict[str, object]`: Return per-node state plus clients, dropped frames and the age of the last edge.

### `VadHookController` (new, api)
Exposes GET /api/hooks/vad/status and POST /api/hooks/vad/test.

- `m_register_routes(router: ApiRouter) -> bool`: Register the status and test routes (the SSE stream is served by the HTTP handler).
- `m_get_status(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Return the nodes, client count, dropped frames and last edge age.
- `m_post_test(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: Broadcast a synthetic edge (active bool, hold_ms 0..5000, default 500, 0 = keep held).

### `HostOriginGuard` (existing, api)
Hostname-only allow-list: loopback names plus the configured bind host.

- `m_is_allowed(host: str | None, origin: str | None) -> bool`: Host must be allowed; Origin may be absent, otherwise its hostname must be allowed.

### `SimplyVoiceHttpRequestHandler` (edit, api)
One generic __m_stream_sse(stream, name) serves telemetry and the VAD hook (TCP_NODELAY, Host/Origin guard, 503 at the cap, keep-alive from the service); /api/hooks/* REST routes are guarded too.


### `HttpControlServerService` (edit, api)
Microservice managing embedded HTTP server lifecycle, socket binding, and daemon thread.

- `m_start() -> ServiceResult[bool]`: Bind port, configure handler, and launch server on a background daemon thread.
- `m_stop() -> ServiceResult[bool]`: Gracefully shut down server, abort active audio streams, and join daemon thread.

### `AudioPipelineService` (edit, dsp_graph)
Evaluates Master DAG chain and dynamic 4-mode Audition monitor output.

- `m_get_voice_activity_sources() -> list[IVoiceActivitySource]`: Return the graph's broadcasting speech sources (audition shadow clones excluded).
- `m_reload_voice_models(prepared: list[PreparedVoiceModel]) -> ServiceResult[bool]`: DSP thread: install prepared detectors; ERROR when none or any one did not load.
- `m_process_block(raw_input: np.ndarray, far_end_reference: np.ndarray | None = None, ref_has_signal: bool = False) -> PipelineBlockOutput`: Compute Master DAG output and crossfaded Monitor output for one block.

### `SpeechGateApiWiring` (new, app)
Binds the explicit model download (reloading detectors when done) and the hook routes.

- `s_ReloadDetectors(pipeline: AudioPipelineService, executor: INodeCommandExecutor) -> ServiceResult[bool]`: Load detectors on the calling thread, then swap them in on the DSP thread.
- `s_Register(router: ApiRouter, downloads: ModelDownloadService, hook: VadHookBroadcasterService) -> bool`: Register the model download routes and the /api/hooks/vad status and test routes; `s_BuildDownloads` and `s_BuildHook` beside it create the two services (the models are fetched by `PinnedModelFetcher`).

## 5. Constants & Parameters
| Constant | Value | Unit | Rationale |
|---|---|---|---|
| POLL_MS | 2 | ms | edge-to-socket < 20 ms |
| HEARTBEAT_S | 1 | s | liveness (as built) |
| CHANNEL_CAPACITY | 30 | frames | events must not be lost silently |
| MAX_CLIENTS | 8 | clients | thread per client |
| holdMs (test) | 0-5000 | ms | validated |

## 6. Sequence: Speech edge to all clients
```mermaid
sequenceDiagram
  participant VadEdgePublisher
  participant SpeechGateEventRing
  participant VadHookBroadcasterService
  participant SseClientRegistry
  participant SseClientChannel
  VadEdgePublisher->>SpeechGateEventRing: push(event)
  VadHookBroadcasterService->>SpeechGateEventRing: m_consume_vad_events()
  VadHookBroadcasterService->>SseClientRegistry: m_broadcast(frame)
  SseClientRegistry->>SseClientChannel: m_push(frame)
```

## 6. Sequence: Client connects with security checks
```mermaid
sequenceDiagram
  participant SimplyVoiceHttpRequestHandler
  participant HostOriginGuard
  participant VadHookBroadcasterService
  SimplyVoiceHttpRequestHandler->>HostOriginGuard: m_is_allowed(Host, Origin)
  SimplyVoiceHttpRequestHandler->>VadHookBroadcasterService: m_open_client()
  VadHookBroadcasterService->>SimplyVoiceHttpRequestHandler: snapshot frame then edges
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | VadHookConstants, SsePacketSerializer.s_VadFrame/s_VadSnapshotFrame, ISseStreamService, registry drain | api | `src/api/vad_hook_constants/vad_hook_constants.py`, `src/api/sse_packet_serializer/sse_packet_serializer.py`, `src/api/i_sse_stream_service/i_sse_stream_service.py`, `src/api/sse_client_registry/sse_client_registry.py` | `pytest tests/test_api/test_sse_packet_serializer.py tests/test_api/test_sse_client_registry.py -q` |
| S2 | IVoiceActivitySource status/reload, AudioPipelineService sources, node bypass release | dsp_graph | `src/dsp_core/i_voice_activity_source/i_voice_activity_source.py`, `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py` | `pytest tests/test_dsp_graph tests/test_dsp/test_speech_gate_hook_state.py -q` |
| S3 | VadHookBroadcasterService (thread, forced release, snapshot, drain on stop) | api | `src/api/vad_hook_broadcaster_service/vad_hook_broadcaster_service.py` | `pytest tests/test_api/test_vad_hook_broadcaster_service.py -q` |
| S4 | VadHookController, generic SSE handler branch, /api/hooks guard, server + launcher wiring | api | `src/api/vad_hook_controller/vad_hook_controller.py`, `src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py`, `src/api/http_control_server_service/http_control_server_service.py`, `src/app/speech_gate_api_wiring/speech_gate_api_wiring.py` | `pytest tests/test_api/test_m13_vad_hook_api.py tests/test_api/test_vad_hook_security_api.py -q` |
| S5 | Webapp: hook client count in the speech gate panel (O3) | webapp | `frontend/webapp/src/components/panels/RaSpeechGateModelCard.vue`, `frontend/webapp/src/workstation/speechGateModelApi.ts` | `npm run check:standards; npm run typecheck; npm run build (in frontend/)` |
| S6 | Docs: DSP_SPECIFICATION 13, GUI hook-client count, MANUAL_TESTING_PLAN TC23 | docs | `DSP_SPECIFICATION.md`, `GUI_SPECIFICATION.md`, `MANUAL_TESTING_PLAN.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all written and passing)
| Id | File | Test | Verifies | Threshold | Status |
|---|---|---|---|---|---|
| T-13003-01 | `tests/test_api/test_vad_hook_security_api.py` | `test_foreign_host_and_origin_are_refused_on_all_hook_routes` | Foreign Host (DNS rebinding) and cross-site Origin get 403 on stream, status and test routes; the hook gains no client. |  | written |
| T-13003-02 | `tests/test_api/test_sse_packet_serializer.py` | `test_vad_frame_shape` | s_VadFrame emits id/event vad and the documented JSON keys; s_VadSnapshotFrame is a separate 'snapshot' event. |  | written |
| T-13003-03 | `tests/test_dsp_graph/test_voice_activity_sources.py` | `test_shadow_clones_are_not_sources` | Only primary, broadcasting speech_gate nodes are returned. |  | written |
| T-13003-04 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_edge_reaches_all_clients_with_same_seq` | Two clients receive byte-identical frames with identical seq. |  | written |
| T-13003-05 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_forced_inactive_on_stop_and_vanished_source` | A held key is released when the source leaves the graph and on stop (node leg: tests/test_dsp/test_speech_gate_hook_state.py). |  | written |
| T-13003-06 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_slow_client_does_not_delay_others` | A non-reading client drops only its own oldest frames. |  | written |
| T-13003-07 | `tests/test_api/test_m13_vad_hook_api.py` | `test_status_shape` | Status lists nodes with the documented keys. |  | written |
| T-13003-08 | `tests/test_api/test_m13_vad_hook_api.py` | `test_fan_out_identical_sequences_to_three_clients` | Identical seq at three clients, in order; the delay is timed by T-13003-20. |  | written |
| T-13003-09 | `tests/test_api/test_m13_vad_hook_api.py` | `test_heartbeat_arrives_on_an_idle_stream` | Heartbeat comment arrives (slow clients: broadcaster tests). |  | written |
| T-13003-10 | `tests/test_api/test_m13_vad_hook_api.py` | `test_release_is_emitted_on_shutdown` | Server stop while a key is held delivers active:false before the stream closes. |  | written |
| T-13003-11 | `tests/test_api/test_vad_hook_security_api.py` | `test_stream_has_no_cors_header_and_cap_returns_503` | No Access-Control-Allow-Origin on the stream; the client beyond the cap gets 503. |  | written |
| T-13003-12 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_stop_delivers_release_to_a_reading_client` | m_stop queues the final release and waits for the handler to drain it before closing. |  | written |
| T-13003-13 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_test_event_hold_auto_releases` | An active test edge with hold_ms releases itself. |  | written |
| T-13003-14 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_new_client_gets_snapshot_event_first` | A connecting client first receives the current state as event 'snapshot'. |  | written |
| T-13003-15 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_client_cap_returns_error` | The 9th client is refused; status reports max_clients. |  | written |
| T-13003-16 | `tests/test_dsp/test_speech_gate_hook_state.py` | `test_disabling_the_node_publishes_inactive` | A bypassed speech_gate publishes active:false (reason bypass). |  | written |
| T-13003-17 | `tests/test_api/test_m13_vad_hook_api.py` | `test_test_endpoint_validation` | POST test rejects non-bool active and hold_ms outside 0..5000 with HTTP 400. |  | written |
| T-13003-18 | `tests/integration/test_vad_hook_topology_integration.py` | `test_unwiring_releases_and_rewiring_presses_again` | Unwiring the gate or breaking the path releases the key; wiring it back while speaking presses it again. |  | written |
| T-13003-19 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_connect_snapshot_can_never_arrive_after_a_newer_edge` | A release racing with a connecting client is delivered after the snapshot. |  | written |
| T-13003-20 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_edge_reaches_the_client_queue_within_20_ms` | Median edge-to-queue delay of the poll thread; opt-in with `RA_SPEED_CHECK=1`. | < 20 ms | written |
| T-13003-21 | `tests/test_api/test_m13_vad_hook_api.py` | `test_test_edge_without_hold_releases_itself` | An omitted hold_ms releases after 500 ms. |  | written |

## 9. Decisions & Open Questions
- **D1**: Push model (user decision 20261206-022): a dedicated broadcaster thread fans out edges; no pull-model SSE.
- **D2**: Reuses the M04 SSE layer (registry, channel, serializer) behind ISseStreamService; the hook has its own registry (cap 8, capacity 30 frames, drop-oldest, drops counted in /status).
- **D3**: Release alignment: active=true is published at decision time (free pre-roll); active=false is held back by lookahead + release (pttReleaseAlign, default on).
- **D4**: Security: bind 127.0.0.1; HostOriginGuard on the stream and on every /api/hooks/* route (DNS rebinding, cross-site); no CORS header on the stream.
- **D5**: Audition shadow clones never broadcast (the provider only returns broadcasting graph nodes).
- **D6**: AS-BUILT: heartbeat is a keep-alive comment every 1 s of idle time (plan said 5 s) so a PTT client detects a dead stream quickly and the existing acceptance test sees it within its window.
- **D7**: AS-BUILT: a connecting client first receives event 'snapshot' with every node's current state (separate event name, so 'vad' edges stay a clean edge stream).
- **D8**: AS-BUILT: POST /api/hooks/vad/test accepts hold_ms (alias holdMs) 0..5000, default 500; an active test edge auto-releases after hold_ms, 0 keeps it held until an explicit active:false; the client cap returns 503.
- **D9**: AS-BUILT: forced active:false is emitted on node disable/bypass, fault and stop, when the node is unwired from the processed chain (AudioPipelineService releases it on the DSP thread after a topology change and clears its decision, so wiring it back can press again only on new speech), when a source leaves the graph, and on server stop after the queues were drained.
- **O2**: DECIDED 2026-12-10 (user): ship the hook without PttKeySender; decide the sender after real-app testing. Not built (PttKeySender, T-13003-11 old and S5 old removed).
- **O3**: DECIDED 2026-12-10 (user): the speech gate panel shows the connected hook-client count (built: RaSpeechGateModelCard polls GET /api/hooks/vad/status every 3 s).
- **D10**: AS-BUILT (second review): one re-entrant lock orders edges, test edges and connect snapshots, so a new client can never keep a stale active:true. Hook clients get their own 500 ms reconnect hint.

## 10. Risks
- A sticky PTT key if a client misses the release: forced-inactive on every non-decision path and on reconnect (T-13003-05).
- Cross-site/DNS-rebinding reads of the stream: HostOriginGuard (T-13003-01), no wildcard CORS.
- UIPI blocks key injection into elevated apps: not applicable now (PttKeySender is not built, O2); the limitation is documented for the later decision.
- Thread budget: one handler thread per client, cap 8 per registry (telemetry and hook separate), tests cover 503.

## 11. Sync After Implementation
Done: deck bundles regenerated (`py tools/docs_extractor/__init__.py`), tests `written`, `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md` updated.
