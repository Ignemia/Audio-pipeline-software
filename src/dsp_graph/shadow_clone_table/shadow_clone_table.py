"""The node copies of one side of an audition: built, refreshed and resumed on demand."""

import threading

from src.dsp_core import AudioNode, DspLog, IAsyncWorkerNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.node_worker_supervisor import NodeWorkerSupervisor
from src.dsp_graph.shadow_slot import ShadowSlot


class ShadowCloneTable:
    """One clone per node, kept in step with the settings of its original."""

    def __init__(self, build_lock: threading.Lock, unbuildable: dict[str, int]) -> None:
        """Start empty; the lock and the failed builds are shared by the tables of one pool."""
        try:
            self.__m_slots: dict[str, ShadowSlot] = {}
            self.__m_unbuildable: dict[str, int] = unbuildable  # node id -> version, no clone
            self.__m_block: int = 0
            self.__m_build_lock: threading.Lock = build_lock  # not for the DSP thread
        except Exception as exc:
            raise RuntimeError("Failed to initialize ShadowCloneTable") from exc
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

    def m_resolve_chain(
        self, primaries: tuple[AudioNode, ...]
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
                clones.append(self.m_resolve_shadow_node(failing))
            return tuple(clones)
        except Exception as exc:
            if failing is not None:
                self.__m_unbuildable[failing.m_get_node_id()] = failing.m_get_param_version()
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return None
        finally:
            pass

    def m_resolve_shadow_node(self, primary: AudioNode) -> AudioNode:
        """DSP thread: return an isolated shadow clone synced via O(1) param_version check.

        m_prepare_clones has built it; it is built here only for a caller that did not ask.
        A clone that was not rendered in the block before resumes like after a bypass: what it
        remembers is old audio, not what the listener last heard (KD-024). A new one is empty
        and starts with its input (__m_create_slot).
        """
        try:
            slot = self.__m_ensure_slot(primary)
            if 0 < slot.m_get_last_block() < self.__m_block - 1:  # 0 = never rendered
                slot.m_get_node().m_resume_after_gap()
            slot.m_set_last_block(self.__m_block)
            return slot.m_get_node()
        except Exception as exc:
            raise RuntimeError("Failed to resolve shadow node") from exc
        finally:
            pass

    def __m_ensure_slot(self, primary: AudioNode, retry_failed: bool = False) -> ShadowSlot:
        """Return the slot of this node with a clone that has its present settings."""
        try:
            node_id = primary.m_get_node_id()
            slot = self.__m_slots.get(node_id)
            if slot is None:
                slot = self.__m_create_slot(primary)
                self.__m_slots[node_id] = slot
            else:
                self.__m_refresh_slot(slot, primary, retry_failed)
            self.__m_unbuildable.pop(node_id, None)
            return slot
        except Exception as exc:
            raise RuntimeError("Failed to build or sync shadow clone") from exc
        finally:
            pass

    def __m_create_slot(self, primary: AudioNode) -> ShadowSlot:
        """Build a clone of the node; this can load a model.

        New or reset it is faded in from its input: the listener hears no gap as long as its delay.
        """
        try:
            clone = primary.m_create_audition_clone()
            clone.m_set_dry_start(True)
            return ShadowSlot(clone, clone.m_get_param_version())
        except Exception as exc:
            raise RuntimeError("Failed to build a shadow clone") from exc
        finally:
            pass

    def __m_refresh_slot(
        self, slot: ShadowSlot, primary: AudioNode, retry_failed: bool
    ) -> bool:
        """Copy the settings of the original when they changed; False when the copy is refused.

        A refused copy leaves the clone out of date. The DSP thread does not repeat it for the
        same settings; retry_failed (the control thread) does.
        """
        try:
            target_version = primary.m_get_param_version()
            if slot.m_get_synced_version() == target_version:
                return True
            if not retry_failed and slot.m_get_failed_version() == target_version:
                return False
            if slot.m_get_node().m_sync_from(primary):
                slot.m_set_synced_version(target_version)
                return True
            slot.m_set_failed_version(target_version)
            return False
        except Exception as exc:
            raise RuntimeError("Failed to sync a shadow clone") from exc
        finally:
            pass

    def m_prepare_clones(
        self, wanted: tuple[AudioNode, ...], playing: tuple[AudioNode, ...]
    ) -> bool:
        """Control thread: build or sync the clones of wanted and start their workers.

        Both can load a model, so the DSP thread must find them done. It renders the clones of
        playing at this moment and keeps those in sync itself, so they are left alone.
        False, with a log line that names the node and the reason, when one is not ready.
        """
        node_id = ""
        try:
            with self.__m_build_lock:
                for primary in wanted:
                    if primary in playing:
                        continue
                    node_id = primary.m_get_node_id()
                    slot = self.__m_ensure_slot(primary, retry_failed=True)
                    version = primary.m_get_param_version()
                    is_refused = slot.m_get_failed_version() == version
                    if is_refused and slot.m_get_synced_version() != version:
                        DspLog.s_Error(GraphConstants.MSG_PREVIEW_COPY_REFUSED, node_id)
                        return False
                    clone = slot.m_get_node()
                    if (
                        isinstance(primary, IAsyncWorkerNode)
                        and isinstance(clone, IAsyncWorkerNode)
                        and primary.m_is_async_worker_running()
                        and NodeWorkerSupervisor.s_StartAll((clone,)) == 0  # logs why
                    ):
                        return False
            return True
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_PREVIEW_NOT_PREPARED, node_id, exc=exc)
            return False
        finally:
            pass

    def m_get_nodes(self) -> list[AudioNode]:
        """Return every cached clone (a snapshot, safe to walk off the DSP thread)."""
        try:
            return [slot.m_get_node() for slot in list(self.__m_slots.values())]
        except Exception:
            return []
        finally:
            pass
