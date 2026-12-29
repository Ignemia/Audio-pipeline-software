"""One wire from a node's output to an input port of another node."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.graph_json_keys import GraphJsonKeys


@dataclass(frozen=True)
class GraphEdge:
    """Immutable directed edge connecting a source node output to a target port."""

    m_source_id: str
    m_target_id: str
    m_target_port: InputPortRole = InputPortRole.MAIN

    @staticmethod
    def s_Chain(node_ids: Sequence[str]) -> list["GraphEdge"]:
        """Return the wires that connect the nodes one after the other on their main input."""
        try:
            return [GraphEdge(source, target) for source, target in pairwise(node_ids)]
        except Exception as exc:
            raise ValueError("Failed to wire a chain of nodes") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, str]:
        """Serialize edge to canonical JSON dictionary."""
        try:
            return {
                GraphJsonKeys.SOURCE_ID: self.m_source_id,
                GraphJsonKeys.TARGET_ID: self.m_target_id,
                GraphJsonKeys.TARGET_PORT: self.m_target_port.value,
            }
        except Exception:
            return {}
        finally:
            pass
