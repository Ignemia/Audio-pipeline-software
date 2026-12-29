"""Frozen node order that the audio thread reads without a lock."""

from dataclasses import dataclass

from src.dsp_core import AudioNode
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.graph_json_keys import GraphJsonKeys


@dataclass(frozen=True, eq=False)
class CompiledExecutionPlan:
    """Frozen immutable topological execution plan safe for lock-free DSP reads."""

    m_version: int
    m_ordered_nodes: tuple[AudioNode, ...]
    m_ordered_ids: tuple[str, ...]
    m_inputs_by_node: dict[str, tuple[GraphEdge, ...]]
    m_has_complete_path: bool
    m_nodes_by_id: dict[str, AudioNode]

    def m_get_node(self, node_id: str) -> AudioNode | None:
        """Return a node of the graph, wired or not, without the graph's lock; None if unknown."""
        try:
            return self.m_nodes_by_id.get(node_id)
        except Exception:
            return None
        finally:
            pass

    def m_get_all_nodes(self) -> tuple[AudioNode, ...]:
        """Return every node of the graph, wired or not, without the graph's lock."""
        try:
            return tuple(self.m_nodes_by_id.values())
        except Exception:
            return ()
        finally:
            pass

    def m_get_inputs_for_node(self, node_id: str) -> tuple[GraphEdge, ...]:
        """Return incoming edges targeting node_id."""
        try:
            return self.m_inputs_by_node.get(node_id, ())
        except Exception:
            return ()
        finally:
            pass

    def m_get_subchain(self, selected_ids: tuple[str, ...]) -> tuple[AudioNode, ...]:
        """Return selected nodes filtered in canonical topological graph order."""
        try:
            selected_set = set(selected_ids)
            return tuple(
                node for node in self.m_ordered_nodes if node.m_get_node_id() in selected_set
            )
        except Exception:
            return ()
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize active execution order metadata."""
        try:
            return {
                GraphJsonKeys.VERSION: self.m_version,
                GraphJsonKeys.ORDERED_IDS: list(self.m_ordered_ids),
            }
        except Exception:
            return {}
        finally:
            pass
