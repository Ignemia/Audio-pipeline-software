"""Node copies with their own state, so auditioning leaves the master untouched."""

import threading

from src.dsp_core import AudioNode, DspLog, IAsyncWorkerNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.node_worker_supervisor import NodeWorkerSupervisor
from src.dsp_graph.shadow_slot import ShadowSlot


class AuditionShadowPool:
    """Maintains isolated stateful shadow clones for active and crossfade audition slots."""

    def __init__(self) -> None:
        """Initialize active and previous shadow clone tables."""
        try:
            self.__m_active_clones: dict[str, ShadowSlot] = {}
            self.__m_prev_clones: dict[str, ShadowSlot] = {}
            self.__m_unbuildable: dict[str, int] = {}  # node id -> version that gave no clone
            self.__m_block: int = 0
            self.__m_build_lock: threading.Lock = threading.Lock()  # not for the DSP thread
        except Exception as exc:
            raise RuntimeError("Failed to initialize AuditionShadowPool") from exc
        finally:
            pass

    def m_begin_block(self) -> int:
        """Count one pipeline block, so clones that sat out a block can be recognized."""
        try:
            self.__m_block += 1
            return self.__m_block
        except Exception:
            return 0
        finally:
            pass

    def m_swap_tables(self) -> bool:
        """DSP thread, at a switch: the clones heard now become the outgoing side of the fade."""
        try:
            playing = self.__m_active_clones
            self.__m_active_clones = self.__m_prev_clones
            self.__m_prev_clones = playing
            return True
        except Exception:
            return False
        finally:
            pass

    def m_resolve_chain(
        self, primaries: tuple[AudioNode, ...], is_previous: bool
    ) -> tuple[AudioNode, ...] | None:
        """DSP thread: return the clones of these nodes, or None when one cannot be built.

        The failure is reported once and not repeated before the settings of the node change or
        the control thread prepares it again: a build in every block would stall the sound.
        """
        failing: AudioNode | None = None
        try:
            for primary in primaries:
                failed_version = self.__m_unbuildable.get(primary.m_get_node_id())
                if failed_version == primary.m_get_param_version():
                    return None
            clones: list[AudioNode] = []
            for failing in primaries:
                clones.append(self.m_resolve_shadow_node(failing, is_previous))
            return tuple(clones)
        except Exception as exc:
            if failing is not None:
                self.__m_unbuildable[failing.m_get_node_id()] = failing.m_get_param_version()
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return None
        finally:
            pass

    def m_resolve_shadow_node(self, primary: AudioNode, is_previous: bool = False) -> AudioNode:
        """DSP thread: return an isolated shadow clone synced via O(1) param_version check.

        m_prepare_clones has built it; it is built here only for a caller that did not ask.
        A clone that was not rendered in the block before resumes like after a bypass: what it
        remembers is old audio, not what the listener last heard (KD-024). A new one is empty.
        """
        try:
            slot = self.__m_ensure_slot(primary, is_previous)
            if 0 < slot.m_get_last_block() < self.__m_block - 1:  # 0 = never rendered
                slot.m_get_node().m_resume_after_gap()
            slot.m_set_last_block(self.__m_block)
            return slot.m_get_node()
        except Exception as exc:
            raise RuntimeError("Failed to resolve shadow node") from exc
        finally:
            pass

    def __m_ensure_slot(
        self, primary: AudioNode, is_previous: bool, retry_failed: bool = False
    ) -> ShadowSlot:
        """Return the slot of this node with a clone that has its present settings.

        A refused copy leaves the clone out of date. The DSP thread does not repeat it for the
        same settings; retry_failed (the control thread) does.
        """
        try:
            pool = self.__m_prev_clones if is_previous else self.__m_active_clones
            node_id = primary.m_get_node_id()
            target_version = primary.m_get_param_version()
            slot = pool.get(node_id)
            if slot is None:
                clone = primary.m_create_audition_clone()
                slot = ShadowSlot(clone, clone.m_get_param_version())
                pool[node_id] = slot
            elif slot.m_get_synced_version() != target_version and (
                retry_failed or slot.m_get_failed_version() != target_version
            ):
                if slot.m_get_node().m_sync_from(primary):
                    slot.m_set_synced_version(target_version)
                else:
                    slot.m_set_failed_version(target_version)
            self.__m_unbuildable.pop(node_id, None)
            return slot
        except Exception as exc:
            raise RuntimeError("Failed to build or sync shadow clone") from exc
        finally:
            pass

    def m_prepare_clones(
        self, wanted: tuple[AudioNode, ...], playing: tuple[AudioNode, ...], is_previous: bool
    ) -> bool:
        """Control thread: build or sync the clones of wanted and start their workers.

        Both can load a model, so the DSP thread must find them done. It renders the clones of
        playing at this moment and keeps those in sync itself, so they are left alone.
        """
        try:
            with self.__m_build_lock:
                for primary in wanted:
                    if primary in playing:
                        continue
                    slot = self.__m_ensure_slot(primary, is_previous, retry_failed=True)
                    clone = slot.m_get_node()
                    if (
                        isinstance(primary, IAsyncWorkerNode)
                        and isinstance(clone, IAsyncWorkerNode)
                        and primary.m_is_async_worker_running()
                        and clone.m_start_async_worker().m_is_err()
                    ):
                        return False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_nodes(self) -> list[AudioNode]:
        """Return every cached clone (a snapshot, safe to walk off the DSP thread)."""
        try:
            slots = [*self.__m_active_clones.values(), *self.__m_prev_clones.values()]
            return [slot.m_get_node() for slot in slots]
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
