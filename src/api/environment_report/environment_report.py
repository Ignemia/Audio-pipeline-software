"""The environment answer of the API: mode, label and which nodes are usable."""

from src.config import (
    EnvironmentConstants,
    EnvironmentJsonKeys,
    RuntimeEnvironmentPolicy,
)
from src.dsp_graph import INodeGraphView


class EnvironmentReport:
    """Writes what the environment policy says about a graph, for the page."""

    @staticmethod
    def s_Describe(policy: RuntimeEnvironmentPolicy, graph: INodeGraphView) -> dict[str, object]:
        """Serialize environment metadata for REST responses and UI gating."""
        try:
            implemented_ids: list[str] = []
            for node in graph.m_get_all_nodes():
                if policy.m_is_node_usable(node):
                    implemented_ids.append(node.m_get_node_id())

            locked_ids = sorted(policy.m_get_locked_ids())
            catalog_ids = list(policy.m_get_catalog_ids())
            label = (
                EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
                if policy.m_is_implemented_only()
                else EnvironmentConstants.LABEL_FULL_WORKSTATION
            )
            return {
                EnvironmentJsonKeys.MODE: policy.m_get_mode().value,
                EnvironmentJsonKeys.LABEL: label,
                EnvironmentJsonKeys.IMPLEMENTED_ONLY: policy.m_is_implemented_only(),
                EnvironmentJsonKeys.IMPLEMENTED_NODES: implemented_ids,
                EnvironmentJsonKeys.LOCKED_NODES: locked_ids,
                EnvironmentJsonKeys.ALL_CATALOG_NODES: (
                    catalog_ids
                    if catalog_ids
                    else sorted(set(implemented_ids) | set(locked_ids))
                ),
            }
        except Exception as exc:
            raise RuntimeError(f"The environment could not be described: {exc}") from exc
        finally:
            pass
