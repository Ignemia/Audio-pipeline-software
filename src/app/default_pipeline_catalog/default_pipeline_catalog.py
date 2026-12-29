"""Builds the default audio graph from the node registry and runtime environment policy."""

from itertools import pairwise

from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import DspBaseConstants, NodeImplementationStatus, NodeMeta, NodeRegistry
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
    def s_RegisterCatalog(policy: RuntimeEnvironmentPolicy) -> bool:
        """Refill the policy's list of catalog nodes, which locks the unimplemented ones."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            policy.m_clear_catalog_tracking()
            for meta in DefaultPipelineCatalog.c_OrderedMeta(registry):
                policy.m_register_catalog_node(meta.m_node_id, meta.m_implementation_status)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_OrderedMeta(registry: NodeRegistry) -> tuple[NodeMeta, ...]:
        """Return the default chain in its order, then the other node kinds."""
        try:
            all_meta = registry.m_list_meta()
            chain = sorted(
                (m for m in all_meta if m.m_default_order is not None),
                key=lambda m: m.m_default_order if m.m_default_order is not None else 0,
            )
            return (*chain, *(m for m in all_meta if m.m_default_order is None))
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_BuildGraph(env_policy: RuntimeEnvironmentPolicy | None = None) -> AudioGraphService:
        """Instantiate an AudioGraphService for the policy's mode (full workstation without one)."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            graph = AudioGraphService()
            policy = env_policy or RuntimeEnvironmentPolicy(
                mode=RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            chain: list[str] = []
            default_order_ids: list[str] = []
            for meta in DefaultPipelineCatalog.c_OrderedMeta(registry):
                if meta.m_default_order is not None:
                    chain.append(meta.m_node_id)
                if meta.m_implementation_status != NodeImplementationStatus.IMPLEMENTED:
                    continue  # locked: listed for the interface, never part of the graph
                node = registry.m_create(
                    meta.m_node_id, DspBaseConstants.DEFAULT_SAMPLE_RATE
                ).m_get_data()
                if node is not None:
                    graph.m_register_node(node)
                if meta.m_default_order is not None:
                    default_order_ids.append(meta.m_node_id)

            if policy.m_is_implemented_only():
                edges = policy.m_build_default_edges(
                    tuple(default_order_ids), chain[0], chain[-1]
                )
            else:
                edges = [GraphEdge(source, target) for source, target in pairwise(chain)]
            graph.m_replace_edges(edges)
            return graph
        except Exception:
            return AudioGraphService()
        finally:
            pass
