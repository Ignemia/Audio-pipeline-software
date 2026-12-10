# M13 Plan v1.0: Multi-Client VAD Push Hook (SSE) for External Push-to-Talk

> **Status: Plan review (not approved for implementation).** Implements plan v2.1 section 2.3 on top of the shared SSE layer defined in the M04 plan; the existing skipped contract tests (`tests/test_api/test_m13_vad_hook_api.py`) become the acceptance suite.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13003.json`).
> **Research**: local M13 dossier section 3f (WHATWG SSE, Chrome Private Network Access, MDN CORS, Microsoft SendInput/UIPI).

## 0. Requirement Recap
The node already publishes edge events into a lock-free ring (`VadEdgePublisher`, `SpeechGateEventRing`, `IVoiceActivitySource`), but nothing delivers them to external apps. External push-to-talk tools need low-latency, multi-client, fail-safe edge delivery.

## 1. Execution & Threading Model
- Audio thread: pushes edges into the ring (no allocation), unchanged.
- Broadcaster thread (daemon): polls the rings every <= 2 ms, serializes once, broadcasts to per-client channels; heartbeat every 5 s.
- HTTP handler threads: one per client, blocked on their channel, `TCP_NODELAY`, immediate flush; 8-client cap shared with telemetry.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `VoiceActivityEvent` | class | **existing** | dsp_core | `src/dsp_core/voice_activity_event/voice_activity_event.py` |
| `IVoiceActivitySource` | interface | **existing** | dsp_core | `src/dsp_core/i_voice_activity_source/i_voice_activity_source.py` |
| `SpeechGateEventRing` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/speech_gate_event_ring/speech_gate_event_ring.py` |
| `VadEdgePublisher` | class | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_edge_publisher/vad_edge_publisher.py` |
| `SseClientRegistry` | class | **new** | api | `src/api/sse_client_registry/sse_client_registry.py` |
| `SseClientChannel` | class | **new** | api | `src/api/sse_client_channel/sse_client_channel.py` |
| `SsePacketSerializer` | class | **new** | api | `src/api/sse_packet_serializer/sse_packet_serializer.py` |
| `VadHookConstants` | constants | **new** | api | `src/api/vad_hook_constants/vad_hook_constants.py` |
| `VadHookBroadcasterService` | class | **new** | api | `src/api/vad_hook_broadcaster_service/vad_hook_broadcaster_service.py` |
| `VadHookController` | class | **new** | api | `src/api/vad_hook_controller/vad_hook_controller.py` |
| `HostOriginGuard` | class | existing (delivered by M04 S1, plan v3.0) | api | `src/api/host_origin_guard/host_origin_guard.py` |
| `ResonantHttpRequestHandler` | class | **edit** | api | `src/api/resonant_http_request_handler/resonant_http_request_handler.py` |
| `AudioPipelineService` | class | **edit** | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `PttKeySender` | class | **new** | api | `src/api/ptt_key_sender/ptt_key_sender.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class VoiceActivityEvent
  class IVoiceActivitySource
  class SpeechGateEventRing
  class VadEdgePublisher
  class SseClientRegistry
  class SseClientChannel
  class SsePacketSerializer
  class VadHookConstants
  class VadHookBroadcasterService
  class VadHookController
  class HostOriginGuard
  class ResonantHttpRequestHandler
  class AudioPipelineService
  class PttKeySender
  VadHookBroadcasterService ..> IVoiceActivitySource
  VadHookBroadcasterService *-- SseClientRegistry
  SseClientRegistry *-- SseClientChannel
  VadHookBroadcasterService ..> SsePacketSerializer
  VadHookBroadcasterService ..> VadHookConstants
  VadHookController ..> VadHookBroadcasterService
  ResonantHttpRequestHandler ..> VadHookBroadcasterService
  ResonantHttpRequestHandler ..> HostOriginGuard
  VadEdgePublisher ..> SpeechGateEventRing
  AudioPipelineService ..> IVoiceActivitySource
  VadHookBroadcasterService ..> PttKeySender
  SsePacketSerializer ..> VoiceActivityEvent
```

## 4. Signatures

### `SseClientRegistry` (new, api)
Defined in the M04 plan (m04_telemetry_stream_plan.md); reused here with capacity 30 per channel.


### `SseClientChannel` (new, api)
Defined in the M04 plan; per-client bounded queue, drop-oldest.


### `SsePacketSerializer` (new, api)
Defined in the M04 plan; adds s_VadFrame(event) for hook events.

- `s_VadFrame(event: VoiceActivityEvent) -> bytes`: SSE frame `event: vad`, JSON data with active/probability/state/reason/seq/node_id/timestamp.

### `VadHookConstants` (new, api)
Routes, polling and heartbeat constants of the hook.

- ROUTE_VAD_STREAM = '/api/hooks/vad/stream'
- ROUTE_VAD_STATUS = '/api/hooks/vad/status'
- ROUTE_VAD_TEST = '/api/hooks/vad/test'
- POLL_MS = 2
- HEARTBEAT_S = 5.0
- CHANNEL_CAPACITY = 30
- MAX_CLIENTS = 8
- EVENT_NAME = 'vad'

### `VadHookBroadcasterService` (new, api)
Own broadcaster thread: polls every primary speech_gate node's event ring (<= 2 ms), fans each edge to all clients, sends heartbeats and a forced inactive on disable/bypass/fault/stop/shutdown/client reconnect so a virtual PTT key never sticks.

- sources: list[IVoiceActivitySource]
- registry: SseClientRegistry
- `m_start() -> bool`: Start the daemon thread (idempotent).
- `m_stop() -> bool`: Stop, send forced inactive, close clients.
- `m_open_client() -> ServiceResult[SseClientChannel]`: Register a client; first frame = current state snapshot.
- `m_close_client(channel: SseClientChannel) -> bool`: Unregister.
- `m_inject_test_event(active: bool, hold_ms: int) -> ServiceResult[bool]`: Test endpoint: synthetic edge for PTT wiring tests.
- `m_get_status_dict() -> dict[str, object]`: nodes, clients, last_event_age_ms, dropped.

### `VadHookController` (new, api)
GET status and POST test handlers.

- `m_get_status(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: GET /api/hooks/vad/status.
- `m_post_test(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`: POST /api/hooks/vad/test with strict validation (active bool, holdMs 0-5000).

### `HostOriginGuard` (new, api)
Delivered by M04 Task 4-001 (plan v3.0, S1) and reused unchanged here. Allow-list check of the Host and Origin headers for streaming endpoints (DNS-rebinding and cross-site protection).

- allowed_hosts
- allowed_origins
- `m_is_allowed(host: str, origin: str | None) -> bool`: True for 127.0.0.1/localhost with the server port; Origin absent or same-origin.

### `ResonantHttpRequestHandler` (edit, api)
SSE branch for /api/hooks/vad/stream (TCP_NODELAY, blocks on its channel, writes immediately), HostOriginGuard check.

- vad_hook: VadHookBroadcasterService | None

### `AudioPipelineService` (edit, dsp_graph)
Exposes the primary speech_gate nodes as list[IVoiceActivitySource] (audition shadow clones never broadcast).

- `m_get_voice_activity_sources() -> list[IVoiceActivitySource]`: Primary nodes only.

### `PttKeySender` (new, api)
OPTIONAL (decision O2): presses a configured virtual key via Windows SendInput on edges; fail-safe release on stop. Limited by UIPI (cannot inject into elevated apps).

- vk_code: int
- `m_press() -> ServiceResult[bool]`: SendInput key down.
- `m_release() -> ServiceResult[bool]`: SendInput key up; also called on any forced inactive.

## 5. Constants & Parameters
| Constant | Value | Unit | Rationale |
|---|---|---|---|
| POLL_MS | 2 | ms | edge-to-socket < 20 ms |
| HEARTBEAT_S | 5 | s | liveness |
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
  participant ResonantHttpRequestHandler
  participant HostOriginGuard
  participant VadHookBroadcasterService
  ResonantHttpRequestHandler->>HostOriginGuard: m_is_allowed(Host, Origin)
  ResonantHttpRequestHandler->>VadHookBroadcasterService: m_open_client()
  VadHookBroadcasterService->>ResonantHttpRequestHandler: snapshot frame then edges
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | VadHookConstants, SsePacketSerializer.s_VadFrame, HostOriginGuard | api | `src/api/vad_hook_constants/vad_hook_constants.py`, `src/api/sse_packet_serializer/sse_packet_serializer.py`, `src/api/host_origin_guard/host_origin_guard.py` | `pytest tests/test_api/test_host_origin_guard.py -q` |
| S2 | AudioPipelineService.m_get_voice_activity_sources (primary nodes only) | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` | `pytest tests/test_dsp_graph -q` |
| S3 | VadHookBroadcasterService (thread, heartbeat, forced inactive) | api | `src/api/vad_hook_broadcaster_service/vad_hook_broadcaster_service.py` | `pytest tests/test_api/test_vad_hook_broadcaster_service.py -q` |
| S4 | VadHookController, routes, SSE branch and server wiring | api | `src/api/vad_hook_controller/vad_hook_controller.py`, `src/api/resonant_http_request_handler/resonant_http_request_handler.py`, `src/api/api_route_constants/api_route_constants.py` | `pytest tests/test_api/test_m13_vad_hook_api.py -q` |
| S5 | Optional PttKeySender (only if O2 = yes) | api | `src/api/ptt_key_sender/ptt_key_sender.py` | `pytest tests/test_api/test_ptt_key_sender.py -q` |
| S6 | Docs: DSP_SPECIFICATION 13, GUI hook-client count, MANUAL_TESTING_PLAN TC23 | docs | `DSP_SPECIFICATION.md`, `GUI_SPECIFICATION.md`, `MANUAL_TESTING_PLAN.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all pending; tests are written before implementation)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-13003-01 | `tests/test_api/test_host_origin_guard.py` | `test_rejects_foreign_host_and_origin` | Covered by T-M04-13 (written in M04 S1); 13-003 adds only the hook-route check. Foreign Host (DNS rebinding) and cross-site Origin are refused; localhost allowed. |  |
| T-13003-02 | `tests/test_api/test_sse_packet_serializer.py` | `test_vad_frame_shape` | s_VadFrame emits event vad with the documented JSON keys. |  |
| T-13003-03 | `tests/test_dsp_graph/test_voice_activity_sources.py` | `test_shadow_clones_are_not_sources` | Only primary speech_gate nodes are returned. |  |
| T-13003-04 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_edge_reaches_all_clients_with_same_seq` | Two clients receive identical edges with identical seq. |  |
| T-13003-05 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_forced_inactive_on_stop_and_fault` | Stop/disable/bypass/fault emit active=false so a PTT key never sticks. |  |
| T-13003-06 | `tests/test_api/test_vad_hook_broadcaster_service.py` | `test_slow_client_does_not_delay_others` | A non-reading client drops its own frames only. |  |
| T-13003-07 | `tests/test_api/test_m13_vad_hook_api.py` | `test_status_shape` | EXISTING skipped test: status lists nodes with documented keys (un-skips when the route exists). |  |
| T-13003-08 | `tests/test_api/test_m13_vad_hook_api.py` | `test_fan_out_identical_sequences_and_low_latency` | EXISTING: edge to client socket under 20 ms. | < 20 ms |
| T-13003-09 | `tests/test_api/test_m13_vad_hook_api.py` | `test_slow_client_does_not_delay_others_and_heartbeat_arrives` | EXISTING: heartbeat arrives; slow client isolated. |  |
| T-13003-10 | `tests/test_api/test_m13_vad_hook_api.py` | `test_release_is_emitted_on_shutdown` | EXISTING: release emitted on shutdown. |  |
| T-13003-11 | `tests/test_api/test_ptt_key_sender.py` | `test_release_on_forced_inactive` | With a fake SendInput backend: press on active, release on inactive and on stop. |  |

## 9. Decisions & Open Questions
- **D1**: Push model (user decision 20261206-022): a dedicated broadcaster thread fans out edges; no pull-model SSE.
- **D2**: Reuses the M04 SSE layer (registry, channel, serializer); hook channels use capacity 30 and never drop silently without counting (dropped is in /status).
- **D3**: Release alignment: active=true is published at decision time (free pre-roll); active=false is held back by lookahead + release so a PTT key is not released during the gated tail (`pttReleaseAlign`, default on).
- **D4**: Security: bind 127.0.0.1 only; HostOriginGuard checks Host and Origin; no wildcard ACAO. Chrome Private Network Access preflights apply to cross-origin web pages (M13 dossier). The OWASP DNS-rebinding link previously cited is dead and is not used.
- **D5**: Audition shadow clones never broadcast.
- **O2**: DECIDED 2026-12-10 (user): ship the hook (S1-S4) without `PttKeySender`; decide the sender after real-app testing. *(Was open: (virtual PTT key): build the optional PttKeySender (SendInput)? SendInput is subject to UIPI: it cannot press keys into elevated apps and fails without a distinguishing error. Recommendation: ship the hook first (S1-S4), decide the sender after real-app testing.)*
- **O3**: DECIDED 2026-12-10 (user): yes: the speech gate panel shows the connected hook-client count. *(Was open: should the webapp show the connected hook-client count in the speech gate panel (plan v2.1 says yes)?)*

## 10. Risks
- A sticky PTT key if a client misses the release: forced-inactive on every non-decision path and on reconnect (T-13003-05).
- Cross-site/DNS-rebinding reads of the stream: HostOriginGuard (T-13003-01), no wildcard CORS.
- UIPI blocks key injection into elevated apps (O2): documented limitation with a UI warning.
- Sharing the thread budget with telemetry: total cap 8 per registry, tests cover 503.

## 11. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan's status to `done`, flip the tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`.
