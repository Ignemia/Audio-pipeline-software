"""Builds the default audio graph from the node registry and runtime environment policy."""

from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import DspBaseConstants, NodeImplementationStatus, NodeRegistry
from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog


class DefaultPipelineCatalog:
    """Builds the default audio graph from the node registry and runtime environment policy."""

    @staticmethod
    def s_BuildRegistry() -> NodeRegistry:
        """Create a registry populated with every default node kind."""
        try:
            registry = NodeRegistry()
            DefaultNodeCatalog.s_RegisterAll(registry)
            return registry
        except Exception:
            return NodeRegistry()
        finally:
            pass

    @staticmethod
    def s_BuildGraph(
        env_mode: RuntimeEnvironmentMode = RuntimeEnvironmentMode.FULL_WORKSTATION,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> AudioGraphService:
        """Instantiate an AudioGraphService for full workstation or implemented-only testing."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            graph = AudioGraphService()
            policy = (
                env_policy
                if env_policy is not None
                else RuntimeEnvironmentPolicy(mode=env_mode)
            )
            policy.m_clear_catalog_tracking()

            all_meta = registry.m_list_meta()
            chain = sorted(
                (m for m in all_meta if m.m_default_order is not None),
                key=lambda m: m.m_default_order if m.m_default_order is not None else 0,
            )
            ordered = (*chain, *(m for m in all_meta if m.m_default_order is None))
            default_order_ids: list[str] = []
            for meta in ordered:
                policy.m_register_catalog_node(
                    meta.m_node_id, meta.m_display_name, meta.m_implementation_status
                )
                if (
                    env_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY
                    and meta.m_implementation_status != NodeImplementationStatus.IMPLEMENTED
                ):
                    continue
                node = registry.m_create(
                    meta.m_node_id, DspBaseConstants.DEFAULT_SAMPLE_RATE
                ).m_get_data()
                if node is not None:
                    graph.m_register_node(node)
                if meta.m_default_order is not None:
                    default_order_ids.append(meta.m_node_id)

            if env_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY:
                edges = policy.m_build_default_edges(
                    tuple(default_order_ids),
                    chain[0].m_node_id,
                    chain[-1].m_node_id,
                )
            else:
                edges = [
                    GraphEdge(chain[i].m_node_id, chain[i + 1].m_node_id)
                    for i in range(len(chain) - 1)
                ]
            graph.m_replace_edges(edges)
            return graph
        except Exception:
            return AudioGraphService()
        finally:
            pass

    @staticmethod
    def s_BuildDefaultGraph() -> AudioGraphService:
        """Instantiate an AudioGraphService populated with the full default linear vocal chain."""
        try:
            return DefaultPipelineCatalog.s_BuildGraph(
                env_mode=RuntimeEnvironmentMode.FULL_WORKSTATION
            )
        except Exception:
            return AudioGraphService()
        finally:
            pass
