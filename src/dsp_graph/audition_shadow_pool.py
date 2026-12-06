"""Audition shadow pool."""

from src.dsp_core import (
    AudioNode,
)
from src.dsp_graph.shadow_slot import ShadowSlot


class AuditionShadowPool:
    """Maintains isolated stateful shadow clones for active and crossfade audition slots."""

    def __init__(self) -> None:
        self._active_clones: dict[str, ShadowSlot] = {}
        self._prev_clones: dict[str, ShadowSlot] = {}

    def resolve_shadow_node(self, primary: AudioNode, is_previous: bool = False) -> AudioNode:
        """Return an isolated shadow clone synced via O(1) _param_version check."""
        pool = self._prev_clones if is_previous else self._active_clones
        node_id = primary.m_get_node_id()
        target_version = primary.m_get_param_version()
        slot = pool.get(node_id)
        if slot is None:
            clone = primary.m_create_audition_clone()
            pool[node_id] = ShadowSlot(node=clone, synced_version=target_version)
            return clone
        if slot.get_synced_version() != target_version:
            slot.get_node().m_sync_from(primary)
            slot.set_synced_version(target_version)
        return slot.get_node()

    def reset_all(self) -> bool:
        """Reset DSP state across all pooled shadow clones."""
        for slot in self._active_clones.values():
            slot.get_node().m_reset()
        for slot in self._prev_clones.values():
            slot.get_node().m_reset()
        return True

    def clear(self) -> bool:
        """Drop all cached shadow clones (forces fresh clone creation on next audition)."""
        self._active_clones.clear()
        self._prev_clones.clear()
        return True
