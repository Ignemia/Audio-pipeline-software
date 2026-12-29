"""Broadcaster thread fanning speech edges out to every VAD hook client (external PTT tools)."""

import threading
import time
from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.base_sse_stream_service import BaseSseStreamService
from src.api.sse_client_channel import SseClientChannel
from src.api.sse_client_registry import SseClientRegistry
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.sse_stream_constants import SseStreamConstants
from src.api.vad_hook_constants import VadHookConstants
from src.common import WorkerThread
from src.diagnostics import FirstErrorLog, RuntimeEventCategory
from src.dsp_core import (
    IVoiceActivitySource,
    ServiceResult,
    StatusCode,
    TimeUnitConstants,
    VoiceActivityEvent,
    VoiceActivityReason,
    VoiceActivityState,
)


class VadHookBroadcasterService(BaseSseStreamService):
    """Polls every primary speech source, serializes each edge once and never blocks on clients.

    A forced active:false is broadcast whenever a source disappears and on stop, so an
    external push-to-talk key can never stay pressed. One re-entrant lock orders edges, test
    edges and connect snapshots; it is never held while waiting for a client.
    """

    def __init__(
        self,
        source_provider: Callable[[], list[IVoiceActivitySource]],
        registry: SseClientRegistry | None = None,
    ) -> None:
        """Bind the (dynamic) source provider, and the client registry."""
        try:
            self.__m_provider: Callable[[], list[IVoiceActivitySource]] = source_provider
            self.__m_registry: SseClientRegistry = (
                registry
                if registry is not None
                else SseClientRegistry(SseStreamConstants.MAX_CLIENTS)
            )
            self.__m_worker: WorkerThread = WorkerThread(
                VadHookConstants.THREAD_NAME, self.m_run_loop
            )
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_active: dict[str, bool] = {}
            self.__m_last_seq: dict[str, int] = {}
            self.__m_last_event_s: float = -1.0
            self.__m_test_release_s: float = -1.0
            self.__m_failures: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.API)
        except Exception:
            raise
        finally:
            pass

    def m_get_route(self) -> str:
        """Return the GET path the stream is served at."""
        try:
            return VadHookConstants.ROUTE_VAD_STREAM
        except Exception:
            return ""
        finally:
            pass

    def m_start(self) -> bool:
        """Start the broadcaster daemon thread (idempotent)."""
        try:
            self.__m_failures.m_forget()
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_run_loop(self) -> bool:
        """Poll the sources until a stop is requested, rarely while no client listens."""
        try:
            while self.__m_worker.m_begin_round():
                self.m_poll_once()
                is_heard = self.__m_registry.m_get_client_count() > 0
                period_ms = VadHookConstants.POLL_MS if is_heard else VadHookConstants.IDLE_POLL_MS
                self.__m_worker.m_wait_for_stop(period_ms / TimeUnitConstants.MS_PER_SEC)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_poll_once(self) -> int:
        """Broadcast every pending edge, release vanished sources and expire the test hold."""
        try:
            sent = 0
            seen: set[str] = set()
            for source in self.__m_list_sources():
                sent += self.__m_poll_source(source, seen)
            sent += self.__m_release_vanished(seen)
            sent += self.__m_expire_test_hold()
            return sent
        except Exception as exc:
            self.__m_failures.m_report(VadHookConstants.MSG_POLL_FAILED, exc)
            return 0
        finally:
            pass

    def __m_list_sources(self) -> list[IVoiceActivitySource]:
        """Return the present sources; none when they cannot be listed, so all keys go up."""
        try:
            return self.__m_provider()
        except Exception as exc:
            self.__m_failures.m_report(VadHookConstants.MSG_POLL_FAILED, exc)
            return []
        finally:
            pass

    def __m_poll_source(self, source: IVoiceActivitySource, seen: set[str]) -> int:
        """Broadcast the edges of one source and note its node as seen; return how many.

        A source that fails is not seen, so its key goes up and the others work on.
        """
        sent = 0
        try:
            node_id = source.m_get_vad_snapshot().m_node_id
            pending: list[VoiceActivityEvent] = []
            source.m_consume_vad_events(pending, VadHookConstants.MAX_EVENTS_PER_POLL)
            for event in pending:
                sent += int(self.__m_broadcast_event(event))
            seen.update({node_id, *(event.m_node_id for event in pending)})
            return sent
        except Exception as exc:
            self.__m_failures.m_report(VadHookConstants.MSG_POLL_FAILED, exc)
            return sent
        finally:
            pass

    def __m_release_vanished(self, present: set[str]) -> int:
        """Send active:false for tracked sources that are no longer in the graph."""
        try:
            with self.__m_lock:
                stale = [
                    node_id
                    for node_id, active in self.__m_active.items()
                    if active
                    and node_id != VadHookConstants.TEST_NODE_ID
                    and node_id not in present
                ]
            return sum(
                int(self.__m_force_release(node_id, VoiceActivityReason.BYPASS))
                for node_id in stale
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
            return int(
                self.__m_force_release(VadHookConstants.TEST_NODE_ID, VoiceActivityReason.TEST)
            )
        except Exception:
            return 0
        finally:
            pass

    def __m_force_release(self, node_id: str, reason: VoiceActivityReason) -> bool:
        """Broadcast a synthetic active:false edge for node_id and mark it inactive."""
        try:
            with self.__m_lock:
                seq = self.__m_last_seq.get(node_id, 0) + 1
                if node_id == VadHookConstants.TEST_NODE_ID:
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
                if event.m_seq <= last and event.m_node_id != VadHookConstants.TEST_NODE_ID:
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
                test_seq = self.__m_last_seq.get(VadHookConstants.TEST_NODE_ID, 0) + 1
                hold_s = hold_ms / TimeUnitConstants.MS_PER_SEC
                self.__m_test_release_s = (
                    time.monotonic() + hold_s if active and hold_ms > 0 else -1.0
                )
                event = VoiceActivityEvent(
                    active=active,
                    probability=1.0 if active else 0.0,
                    seq=test_seq,
                    state=VoiceActivityState.ACTIVE if active else VoiceActivityState.SILENT,
                    reason=VoiceActivityReason.TEST,
                    backend="test",
                    timestamp_ns=time.time_ns(),
                    node_id=VadHookConstants.TEST_NODE_ID,
                )
                sent = self.__m_broadcast_event(event)
            if not sent:
                return ServiceResult.s_Err("Test edge could not be serialized", StatusCode.ERROR)
            return ServiceResult.s_Ok(True, VadHookConstants.MSG_TEST_SENT)
        except Exception as exc:
            return ServiceResult.s_Err(f"Test edge failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop, drain pending edges, release every active source, flush clients and close them."""
        try:
            stopped = self.__m_worker.m_stop(SseStreamConstants.STOP_JOIN_TIMEOUT_S)
            self.m_poll_once()
            with self.__m_lock:
                held = [node_id for node_id, active in self.__m_active.items() if active]
            for node_id in held:
                self.__m_force_release(node_id, VoiceActivityReason.STOP)
            self.__m_registry.m_wait_drained(VadHookConstants.DRAIN_TIMEOUT_S)
            self.__m_registry.m_close_all()
            return stopped.m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client and seed it with one snapshot frame of every node's state."""
        channel: SseClientChannel | None = None
        try:
            with self.__m_lock:
                res = self.__m_registry.m_register(VadHookConstants.CHANNEL_CAPACITY)
                channel = res.m_get_data()
                if res.m_is_err() or channel is None:
                    return ServiceResult.s_Err(self.m_get_capacity_message(), StatusCode.ERROR)
                frame = SsePacketSerializer.s_VadSnapshotFrame(self.__m_build_snapshot())
                if frame:
                    channel.m_push(frame)
            return res
        except Exception as exc:
            if channel is not None:
                self.__m_registry.m_unregister(channel)  # the caller never learns of it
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
                self.c_Release(node_id, VoiceActivityReason.BYPASS, seq)
                for node_id, seq in self.__m_last_seq.items()
                if node_id not in present
                and not (
                    node_id == VadHookConstants.TEST_NODE_ID
                    and self.__m_active.get(node_id, False)
                )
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

    def m_get_keepalive_s(self) -> float:
        """Return the idle interval after which a heartbeat comment is written."""
        try:
            return VadHookConstants.HEARTBEAT_S
        except Exception:
            return VadHookConstants.HEARTBEAT_S
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent to the client as the SSE retry field."""
        try:
            return VadHookConstants.RETRY_MS
        except Exception:
            return VadHookConstants.RETRY_MS
        finally:
            pass

    def m_get_capacity_message(self) -> str:
        """Return the 503 message used when the client cap is reached."""
        try:
            return VadHookConstants.MSG_CAPACITY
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
                entry = source.m_get_vad_status().m_to_dict()
                entry[VadHookConstants.KEY_CLIENTS] = clients
                nodes.append(entry)
            with self.__m_lock:
                last = self.__m_last_event_s
            return {
                ApiResponseKeys.NODES: nodes,
                VadHookConstants.KEY_CLIENTS: clients,
                ApiResponseKeys.MAX_CLIENTS: SseStreamConstants.MAX_CLIENTS,
                ApiResponseKeys.DROPPED: self.__m_registry.m_get_total_dropped(),
                ApiResponseKeys.LAST_EVENT_AGE_MS: (
                    None
                    if last < 0.0
                    else round((time.monotonic() - last) * TimeUnitConstants.MS_PER_SEC, 1)
                ),
                ApiResponseKeys.RUNNING: self.__m_worker.m_is_running(),
            }
        except Exception as exc:
            raise RuntimeError(f"Speech hook status unavailable: {exc}") from exc
        finally:
            pass
