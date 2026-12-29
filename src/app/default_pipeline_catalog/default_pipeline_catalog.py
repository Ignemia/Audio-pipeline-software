"""Builds the default audio graph from the node registry and runtime environment policy."""

from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants
from src.config import (
    DefaultDocumentSource,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
)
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
            listed = DefaultNodeCatalog.s_RegisterAll(registry)
            if listed.m_is_err():
                raise RuntimeError(listed.m_get_message())
            return registry
        except Exception as exc:
            raise RuntimeError(f"Failed to list the default nodes: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_BuildPolicy(mode: RuntimeEnvironmentMode) -> RuntimeEnvironmentPolicy:
        """Create the mode's policy with the whole catalog, which locks the unimplemented nodes."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            return RuntimeEnvironmentPolicy(mode, DefaultPipelineCatalog.c_OrderedMeta(registry))
        except Exception as exc:
            raise RuntimeError(
                f"Failed to build the runtime environment policy: {exc}"
            ) from exc
        finally:
            pass

    @staticmethod
    def c_OrderedMeta(registry: NodeRegistry) -> tuple[NodeMeta, ...]:
        """Return the default chain in its order, then the other node kinds."""
        try:
            all_meta = registry.m_list_meta()
            chain = sorted(
                (meta for meta in all_meta if meta.m_default_order is not None),
                key=lambda meta: meta.m_default_order if meta.m_default_order is not None else 0,
            )
            return (*chain, *(meta for meta in all_meta if meta.m_default_order is None))
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def c_RegisterNodes(graph: AudioGraphService, registry: NodeRegistry) -> set[str]:
        """Put every implemented node into graph; return the ids, without the ones that failed."""
        try:
            registered: set[str] = set()
            for meta in DefaultPipelineCatalog.c_OrderedMeta(registry):
                if meta.m_implementation_status != NodeImplementationStatus.IMPLEMENTED:
                    continue  # locked: listed for the interface, never part of the graph
                created = registry.m_create(meta.m_node_id, DspBaseConstants.DEFAULT_SAMPLE_RATE)
                node = created.m_get_data()
                reason = created.m_get_message()
                if node is not None:
                    added = graph.m_register_node(node)
                    if added.m_is_ok():
                        registered.add(meta.m_node_id)
                        continue
                    reason = added.m_get_message()
                ConsoleNotice.s_Problem(
                    LauncherConstants.MSG_NODE_LEFT_OUT.format(
                        node_id=meta.m_node_id, reason=reason
                    )
                )
            return registered
        except Exception as exc:
            raise RuntimeError(f"Failed to register the default nodes: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_BuildGraph(env_policy: RuntimeEnvironmentPolicy | None = None) -> AudioGraphService:
        """Instantiate an AudioGraphService for the policy's mode (full workstation without one).

        A node that cannot be built is reported and left out. Without a way from the microphone
        to the output there is nothing to run: that stops the start.
        """
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            graph = AudioGraphService()
            policy = env_policy or RuntimeEnvironmentPolicy(
                mode=RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            registered = DefaultPipelineCatalog.c_RegisterNodes(graph, registry)
            chain = [
                meta.m_node_id
                for meta in DefaultPipelineCatalog.c_OrderedMeta(registry)
                if meta.m_default_order is not None
            ]
            usable = [node_id for node_id in chain if node_id in registered]
            if policy.m_is_implemented_only():
                edges = DefaultDocumentSource.s_BuildDefaultEdges(
                    tuple(usable), chain[0], chain[-1]
                )
            else:
                edges = GraphEdge.s_Chain(usable)
            wired = graph.m_replace_edges(edges)
            if wired.m_is_err():
                raise RuntimeError(wired.m_get_message())
            if not graph.m_get_active_plan().m_has_complete_path:
                raise RuntimeError(LauncherConstants.MSG_CHAIN_OPEN)
            return graph
        except Exception as exc:
            message = LauncherConstants.MSG_CHAIN_FAILED.format(reason=exc)
            ConsoleNotice.s_Problem(message)
            raise RuntimeError(message) from exc
        finally:
            pass
