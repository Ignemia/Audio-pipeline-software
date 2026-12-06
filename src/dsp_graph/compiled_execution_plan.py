"""Compiled execution plan."""

from src.dsp_core import (
    AudioNode,
)
from src.dsp_graph.graph_constants import GraphJsonKeys
from src.dsp_graph.graph_edge import GraphEdge


class CompiledExecutionPlan:
    """Frozen immutable topological execution plan safe for lock-free DSP worker reads."""

    def __init__(
        self,
        version: int,
        ordered_nodes: tuple[AudioNode, ...],
        ordered_ids: tuple[str, ...],
        inputs_by_node: dict[str, tuple[GraphEdge, ...]],
        reachable_ids: frozenset[str],
        has_complete_path: bool,
    ) -> None:
        self._version: int = version
        self._ordered_nodes: tuple[AudioNode, ...] = ordered_nodes
        self._ordered_ids: tuple[str, ...] = ordered_ids
        self._inputs_by_node: dict[str, tuple[GraphEdge, ...]] = inputs_by_node
        self._reachable_ids: frozenset[str] = reachable_ids
        self._has_complete_path: bool = has_complete_path

    def get_version(self) -> int:
        """Return monotonic compilation revision number."""
        return self._version

    def get_ordered_nodes(self) -> tuple[AudioNode, ...]:
        """Return active AudioNode instances in topological execution order."""
        return self._ordered_nodes

    def get_ordered_ids(self) -> tuple[str, ...]:
        """Return active node IDs in topological execution order."""
        return self._ordered_ids

    def get_inputs_for_node(self, node_id: str) -> tuple[GraphEdge, ...]:
        """Return incoming edges targeting node_id."""
        return self._inputs_by_node.get(node_id, ())

    def is_reachable(self, node_id: str) -> bool:
        """Return True if node_id participates in an active input -> output path."""
        return node_id in self._reachable_ids

    def has_complete_path(self) -> bool:
        """Return True when input connects to output along at least one valid path."""
        return self._has_complete_path

    def get_subchain(self, selected_ids: tuple[str, ...]) -> tuple[AudioNode, ...]:
        """Return selected nodes filtered in canonical topological graph order."""
        selected_set = set(selected_ids)
        return tuple(n for n in self._ordered_nodes if n.m_get_node_id() in selected_set)

    def to_dict(self) -> dict[str, object]:
        """Serialize active execution order metadata."""
        return {
            GraphJsonKeys.VERSION: self._version,
            GraphJsonKeys.ORDERED_IDS: list(self._ordered_ids),
        }
