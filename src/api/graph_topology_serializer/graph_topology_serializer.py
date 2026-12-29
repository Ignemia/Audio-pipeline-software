"""The audio graph as the REST interface answers it."""

from src.dsp_core import AudioNode
from src.dsp_graph import GraphJsonKeys, INodeGraphView


class GraphTopologySerializer:
    """Builds the graph part of GET /api/graph and GET /api/state."""

    @staticmethod
    def s_ToDict(graph: INodeGraphView) -> dict[str, object]:
        """Return all nodes, the wires and the order that runs."""
        try:
            plan, edges = graph.m_get_plan_with_edges()
            return {
                GraphJsonKeys.VERSION: plan.m_version,
                GraphJsonKeys.NODES: [
                    GraphTopologySerializer.c_NodeToDict(node) for node in plan.m_get_all_nodes()
                ],
                GraphJsonKeys.EDGES: [edge.m_to_dict() for edge in edges],
                GraphJsonKeys.ORDERED_IDS: list(plan.m_ordered_ids),
            }
        except Exception as exc:
            raise RuntimeError(f"The graph could not be read: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_NodeToDict(node: AudioNode) -> dict[str, object]:
        """Return identity, state and parameters of one node."""
        try:
            return {
                GraphJsonKeys.NODE_ID: node.m_get_node_id(),
                GraphJsonKeys.NAME: node.m_get_name(),
                GraphJsonKeys.ENABLED: node.m_is_enabled(),
                GraphJsonKeys.MODE: node.m_get_config_mode().value,
                GraphJsonKeys.IMPLEMENTATION_STATUS: node.m_get_implementation_status().value,
                GraphJsonKeys.IS_IMPLEMENTED: node.m_is_implemented(),
                GraphJsonKeys.PARAMS: node.m_get_all_parameters(),
            }
        except Exception as exc:
            raise RuntimeError("Failed to serialize a node") from exc
        finally:
            pass
