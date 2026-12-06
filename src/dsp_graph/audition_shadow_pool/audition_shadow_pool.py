"""Audition shadow pool."""

from src.dsp_core import AudioNode
from src.dsp_graph.shadow_slot import ShadowSlot


class AuditionShadowPool:
    """Maintains isolated stateful shadow clones for active and crossfade audition slots."""

    def __init__(self) -> None:
        """Initialize active and previous shadow clone tables."""
        try:
            self.__m_active_clones: dict[str, ShadowSlot] = {}
            self.__m_prev_clones: dict[str, ShadowSlot] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize AuditionShadowPool") from exc
        finally:
            pass

    def m_resolve_shadow_node(
        self, primary: AudioNode, is_previous: bool = False
    ) -> AudioNode:
        """Return an isolated shadow clone synced via O(1) param_version check."""
        try:
            pool = self.__m_prev_clones if is_previous else self.__m_active_clones
            node_id = primary.m_get_node_id()
            target_version = primary.m_get_param_version()
            slot = pool.get(node_id)
            if slot is None:
                clone = primary.m_create_audition_clone()
                pool[node_id] = ShadowSlot(node=clone, synced_version=target_version)
                return clone
            if slot.m_get_synced_version() != target_version:
                slot.m_get_node().m_sync_from(primary)
                slot.m_set_synced_version(target_version)
            return slot.m_get_node()
        except Exception as exc:
            raise RuntimeError("Failed to resolve shadow node") from exc
        finally:
            pass

    def m_reset_all(self) -> bool:
        """Reset all cached shadow nodes (called on sample-rate change or full reset)."""
        try:
            for slot in self.__m_active_clones.values():
                slot.m_get_node().m_reset()
            for slot in self.__m_prev_clones.values():
                slot.m_get_node().m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_clear(self) -> bool:
        """Discard all cached shadow clones."""
        try:
            self.__m_active_clones.clear()
            self.__m_prev_clones.clear()
            return True
        except Exception:
            return False
        finally:
            pass

