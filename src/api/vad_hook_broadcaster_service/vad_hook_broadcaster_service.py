"""Broadcaster thread fanning speech edges out to every VAD hook client (external PTT tools)."""

import threading
import time
from collections.abc import Callable

from src.api.sse_client_channel import SseClientChannel
from src.api.sse_client_registry import SseClientRegistry
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.api.vad_hook_constants import VadHookConstants as K
from src.dsp_core import (
    IVoiceActivitySource,
    ServiceResult,
    StatusCode,
    VadStatusKeys,
    VoiceActivityEvent,
    VoiceActivityReason,
    VoiceActivityState,
)


class VadHookBroadcasterService:
    """Polls every primary speech source, serializes each edge once and never blocks on clients.

    A forced active:false is broadcast whenever a source disappears and on stop, so an
    external push-to-talk key can never stay pressed. One re-entrant lock orders edges, test
    edges and connect snapshots; it is never held while waiting for a client.
    """

    def __init__(
        self,
        source_provider: Callable[[], list[IVoiceActivitySource]],
        registry: SseClientRegistry | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        """Bind the (dynamic) source provider, the client registry and an injectable sleep."""
        try:
            self.__m_provider: Callable[[], list[IVoiceActivitySource]] = source_provider
            self.__m_registry: SseClientRegistry = (
                registry if registry is not None else SseClientRegistry(K.MAX_CLIENTS)
            )
            self.__m_sleep: Callable[[float], None] = (
                sleep_fn if sleep_fn is not None else time.sleep
            )
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_active: dict[str, bool] = {}
            self.__m_last_seq: dict[str, int] = {}
            self.__m_last_event_s: float = -1.0
            self.__m_test_seq: int = 0
            self.__m_test_release_s: float = -1.0
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Start the broadcaster daemon thread (idempotent)."""
        try:
            if self.__m_thread is not None and self.__m_thread.is_alive():
                return True
            self.__m_stop.clear()
            self.__m_thread = threading.Thread(
                target=self.m_run_loop, name=K.THREAD_NAME, daemon=True
            )
            self.__m_thread.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_run_loop(self) -> bool:
        """Poll the sources every POLL_MS until a stop is requested."""
        try:
            period_s = K.POLL_MS / 1000.0
            while not self.__m_stop.is_set():
                self.m_poll_once()
                self.__m_sleep(period_s)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_poll_once(self) -> int:
        """Broadcast every pending edge, release vanished sources and expire the test hold."""
        try:
            sources = self.__m_provider()
            sent = 0
            seen: set[str] = set()
            for source in sources:
                pending: list[VoiceActivityEvent] = []
                source.m_consume_vad_events(pending, K.MAX_EVENTS_PER_POLL)
                for event in pending:
                    seen.add(event.m_node_id)
                    sent += int(self.__m_broadcast_event(event))
                seen.add(source.m_get_vad_snapshot().m_node_id)
            sent += self.__m_release_vanished(seen)
            sent += self.__m_expire_test_hold()
            return sent
        except Exception:
            return 0
        finally:
            pass

    def __m_release_vanished(self, present: set[str]) -> int:
        """Send active:false for tracked sources that are no longer in the graph."""
        try:
            with self.__m_lock:
                stale = [
                    nid
                    for nid, active in self.__m_active.items()
                    if active and nid != K.TEST_NODE_ID and nid not in present
                ]
            return sum(
                int(self.__m_force_release(nid, VoiceActivityReason.BYPASS)) for nid in stale
            )
        except Exception:
            return 0
        finally:
            pass

    def __m_expire_test_hold(self) -> int:
        """Release the synthetic test edge once its hold time has elapsed."""
        try:
            with self.__m_lock:
                due = self.__m_test_release_s
            if due < 0.0 or time.monotonic() < due:
                return 0
            return int(self.__m_force_release(K.TEST_NODE_ID, VoiceActivityReason.TEST))
        except Exception:
            return 0
        finally:
            pass

    def __m_force_release(self, node_id: str, reason: VoiceActivityReason) -> bool:
        """Broadcast a synthetic active:false edge for node_id and mark it inactive."""
        try:
            with self.__m_lock:
                seq = self.__m_last_seq.get(node_id, 0) + 1
                if node_id == K.TEST_NODE_ID:
                    self.__m_test_release_s = -1.0
            return self.__m_broadcast_event(self.c_Release(node_id, reason, seq))
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Release(node_id: str, reason: VoiceActivityReason, seq: int) -> VoiceActivityEvent:
        """Build an active:false event on behalf of a node."""
        try:
            return VoiceActivityEvent(
                active=False,
                probability=0.0,
                seq=seq,
                state=VoiceActivityState.SILENT,
                reason=reason,
                backend="",
                timestamp_ns=time.time_ns(),
                node_id=node_id,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed building a release event: {exc}") from exc
        finally:
            pass

    def __m_broadcast_event(self, event: VoiceActivityEvent) -> bool:
        """Serialize once, remember the node state and push the frame to every client."""
        try:
            with self.__m_lock:
                last = self.__m_last_seq.get(event.m_node_id, 0)
                if event.m_seq <= last and event.m_node_id != K.TEST_NODE_ID:
                    event = self.c_Renumber(event, last + 1)
                self.__m_active[event.m_node_id] = event.m_active
                self.__m_last_seq[event.m_node_id] = event.m_seq
                frame = SsePacketSerializer.s_VadFrame(event)
                if not frame:
                    return False
                self.__m_last_event_s = time.monotonic()
                self.__m_registry.m_broadcast(frame)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Renumber(event: VoiceActivityEvent, seq: int) -> VoiceActivityEvent:
        """Copy of event with the hook's own sequence number (edges never repeat one per node)."""
        try:
            return VoiceActivityEvent(
                event.m_active,
                event.m_probability,
                seq,
                event.m_state,
                event.m_reason,
                event.m_backend,
                event.m_timestamp_ns,
                event.m_node_id,
                event.m_speaker_id,
            )
        except Exception:
            return event
        finally:
            pass

    def m_inject_test_event(self, active: bool, hold_ms: int) -> ServiceResult[bool]:
        """Broadcast a synthetic PTT test edge; an active edge auto-releases after hold_ms."""
        try:
            with self.__m_lock:
                self.__m_test_seq = self.__m_last_seq.get(K.TEST_NODE_ID, 0) + 1
                self.__m_test_release_s = (
                    time.monotonic() + hold_ms / 1000.0 if active and hold_ms > 0 else -1.0
                )
                event = VoiceActivityEvent(
                    active=active,
                    probability=1.0 if active else 0.0,
                    seq=self.__m_test_seq,
                    state=VoiceActivityState.ACTIVE if active else VoiceActivityState.SILENT,
                    reason=VoiceActivityReason.TEST,
                    backend="test",
                    timestamp_ns=time.time_ns(),
                    node_id=K.TEST_NODE_ID,
                )
                sent = self.__m_broadcast_event(event)
            if not sent:
                return ServiceResult.s_Err("Test edge could not be serialized", StatusCode.ERROR)
            return ServiceResult.s_Ok(True, K.MSG_TEST_SENT)
        except Exception as exc:
            return ServiceResult.s_Err(f"Test edge failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop, drain pending edges, release every active source, flush clients and close them."""
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            if thread is not None:
                thread.join(K.STOP_JOIN_TIMEOUT_S)
            self.m_poll_once()
            with self.__m_lock:
                held = [nid for nid, active in self.__m_active.items() if active]
            for node_id in held:
                self.__m_force_release(node_id, VoiceActivityReason.STOP)
            self.__m_registry.m_wait_drained(K.DRAIN_TIMEOUT_S)
            self.__m_registry.m_close_all()
            alive = thread is not None and thread.is_alive()
            self.__m_thread = None
            return not alive
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client and seed it with one snapshot frame of every node's state."""
        try:
            with self.__m_lock:
                res = self.__m_registry.m_register(K.CHANNEL_CAPACITY)
                channel = res.m_get_data()
                if res.m_is_err() or channel is None:
                    return res
                frame = SsePacketSerializer.s_VadSnapshotFrame(self.__m_build_snapshot())
                if frame:
                    channel.m_push(frame)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD hook open failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_build_snapshot(self) -> list[VoiceActivityEvent]:
        """Current state per node, with the last sequence number sent for it (KD-054).

        A node that was released because it vanished is listed as inactive: a client that was
        offline at that moment would otherwise keep the key pressed.
        """
        try:
            events = [src.m_get_vad_snapshot() for src in self.__m_provider()]
            present = {event.m_node_id for event in events}
            gone = [
                self.c_Release(nid, VoiceActivityReason.BYPASS, seq)
                for nid, seq in self.__m_last_seq.items()
                if nid not in present
                and not (nid == K.TEST_NODE_ID and self.__m_active.get(nid, False))
            ]
            return [
                self.c_Renumber(event, self.__m_last_seq.get(event.m_node_id, 0))
                for event in [*events, *gone]
            ]
        except Exception as exc:
            raise RuntimeError(f"VAD snapshot failed: {exc}") from exc
        finally:
            pass

    def m_close_client(self, channel: SseClientChannel) -> bool:
        """Unregister a client on disconnect."""
        try:
            return self.__m_registry.m_unregister(channel)
        except Exception:
            return False
        finally:
            pass

    def m_get_stream_headers(self) -> dict[str, str]:
        """Return the SSE response headers (no CORS header: same rule as telemetry)."""
        try:
            return {
                "Content-Type": TelemetryStreamConstants.CONTENT_TYPE,
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Connection": "close",
                "X-Accel-Buffering": "no",
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_keepalive_s(self) -> float:
        """Return the idle interval after which a heartbeat comment is written."""
        try:
            return K.HEARTBEAT_S
        except Exception:
            return 1.0
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent to the client as the SSE retry field."""
        try:
            return K.RETRY_MS
        except Exception:
            return 500
        finally:
            pass

    def m_get_capacity_message(self) -> str:
        """Return the 503 message used when the client cap is reached."""
        try:
            return K.MSG_CAPACITY
        except Exception:
            return ""
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, object]:
        """Return per-node state plus clients, dropped frames and the age of the last edge."""
        try:
            clients = self.__m_registry.m_get_client_count()
            nodes: list[dict[str, object]] = []
            for source in self.__m_provider():
                entry = source.m_get_vad_status()
                entry[VadStatusKeys.CLIENTS] = clients
                nodes.append(entry)
            with self.__m_lock:
                last = self.__m_last_event_s
            thread = self.__m_thread
            return {
                "nodes": nodes,
                "clients": clients,
                "max_clients": K.MAX_CLIENTS,
                "dropped": self.__m_registry.m_get_total_dropped(),
                "last_event_age_ms": (
                    None if last < 0.0 else round((time.monotonic() - last) * 1000.0, 1)
                ),
                "running": thread is not None and thread.is_alive(),
            }
        except Exception:
            return {}
        finally:
            pass
