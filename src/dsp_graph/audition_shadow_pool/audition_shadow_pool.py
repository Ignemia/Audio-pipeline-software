"""Node copies with their own state, so auditioning leaves the master untouched."""

import threading

from src.dsp_core import AudioNode, DspLog, IAsyncWorkerNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.node_worker_supervisor import NodeWorkerSupervisor
from src.dsp_graph.shadow_clone_table import ShadowCloneTable


class AuditionShadowPool:
    """Maintains isolated stateful shadow clones for active and crossfade audition slots."""

    def __init__(self) -> None:
        """Initialize the tables of the current and the outgoing side of a fade."""
        try:
            self.__m_build_lock: threading.Lock = threading.Lock()  # not for the DSP thread
            unbuildable: dict[str, int] = {}
            self.__m_current: ShadowCloneTable = ShadowCloneTable(self.__m_build_lock, unbuildable)
            self.__m_outgoing: ShadowCloneTable = ShadowCloneTable(
                self.__m_build_lock, unbuildable
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize AuditionShadowPool") from exc
        finally:
            pass

    def m_get_current(self) -> ShadowCloneTable:
        """Return the clones of the active selection."""
        try:
            return self.__m_current
        except Exception as exc:
            raise RuntimeError("Current clones unavailable") from exc
        finally:
            pass

    def m_get_outgoing(self) -> ShadowCloneTable:
        """Return the clones of the selection that fades out."""
        try:
            return self.__m_outgoing
        except Exception as exc:
            raise RuntimeError("Outgoing clones unavailable") from exc
        finally:
            pass

    def m_begin_block(self) -> bool:
        """Count one pipeline block in both tables."""
        try:
            self.__m_current.m_begin_block()
            self.__m_outgoing.m_begin_block()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_swap_tables(self) -> bool:
        """DSP thread, at a switch: the clones heard now become the outgoing side of the fade."""
        try:
            self.__m_current, self.__m_outgoing = self.__m_outgoing, self.__m_current
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_nodes(self) -> list[AudioNode]:
        """Return every cached clone (a snapshot, safe to walk off the DSP thread)."""
        try:
            return [*self.__m_current.m_get_nodes(), *self.__m_outgoing.m_get_nodes()]
        except Exception:
            return []
        finally:
            pass

    def m_reset_all(self) -> bool:
        """Reset all cached shadow nodes (full reset: a settings load or an audio start)."""
        try:
            results = [node.m_reset() for node in self.m_get_nodes()]
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_start_async_workers(self, sample_rate: int) -> int:
        """Audio starts: every cached clone runs on its worker again, never on the DSP thread.

        The rate comes first: a new one rebuilds a running worker, which has to join its thread.
        """
        try:
            with self.__m_build_lock:
                clones = self.m_get_nodes()
                for node in clones:
                    is_worker = isinstance(node, IAsyncWorkerNode)
                    if not is_worker or node.m_get_sample_rate() == sample_rate:
                        continue
                    taken = node.m_set_sample_rate(sample_rate)
                    if taken.m_is_err():
                        DspLog.s_Warning(
                            GraphConstants.MSG_RATE_REFUSED,
                            node.m_get_node_id(),
                            reason=taken.m_get_message(),
                        )
                return NodeWorkerSupervisor.s_StartAll(clones)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WORKERS_FAILED, exc=exc)
            return 0
        finally:
            pass

    def m_stop_async_workers(self) -> int:
        """Join every clone's background worker thread; returns how many were stopped."""
        try:
            with self.__m_build_lock:
                return NodeWorkerSupervisor.s_StopAll(self.m_get_nodes())
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WORKERS_FAILED, exc=exc)
            return 0
        finally:
            pass
