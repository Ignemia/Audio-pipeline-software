"""The settings document of an app without saved settings."""

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.environment_constants import EnvironmentConstants
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge, INodeGraphView


class DefaultDocumentSource:
    """Knows which nodes this run may use; without a policy and a graph that is every node."""

    def __init__(
        self,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        graph: INodeGraphView | None = None,
    ) -> None:
        """graph is asked for its nodes at every call, so it may still be empty here."""
        try:
            self.__m_env_policy: RuntimeEnvironmentPolicy | None = env_policy
            self.__m_graph: INodeGraphView | None = graph
        except Exception as exc:
            raise ValueError("Failed to initialize DefaultDocumentSource") from exc
        finally:
            pass

    @staticmethod
    def s_BuildDefaultEdges(
        implemented_order: tuple[str, ...],
        input_id: str,
        output_id: str,
    ) -> list[GraphEdge]:
        """Wire the implemented nodes from input to output, without the opt-in ones."""
        try:
            if len(implemented_order) < EnvironmentConstants.MIN_CHAIN_NODES:
                return []
            left_out = (input_id, output_id, *EnvironmentConstants.OPT_IN_NODES)
            chain = [nid for nid in implemented_order if nid not in left_out]
            ordered = (
                [input_id, *chain, output_id]
                if input_id in implemented_order and output_id in implemented_order
                else list(implemented_order)
            )
            return GraphEdge.s_Chain(ordered)
        except Exception:
            return []
        finally:
            pass

    def m_create(self) -> UserSettingsDocument:
        """Return the factory settings; --test-env gets the implemented nodes only."""
        try:
            env_policy, graph = self.__m_env_policy, self.__m_graph
            base_doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            if env_policy is None or not env_policy.m_is_implemented_only() or graph is None:
                return base_doc

            usable_ids = self.__m_list_usable_ids(env_policy, graph)
            edges = self.s_BuildDefaultEdges(
                usable_ids, GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID
            )
            return base_doc.m_with_updates(
                active_nodes=UserSettingsDocument.s_NormalizeActiveNodes(list(usable_ids)),
                edges=edges,
            )
        except Exception:
            return DefaultSettingsFactory.s_CreateDefaultDocument()
        finally:
            pass

    def m_create_edges(self) -> list[GraphEdge]:
        """Return the wiring of a new setup, for a saved wiring that the graph refused."""
        try:
            env_policy, graph = self.__m_env_policy, self.__m_graph
            if env_policy is None or not env_policy.m_is_implemented_only() or graph is None:
                return DefaultSettingsFactory.s_CreateDefaultEdges()
            return self.s_BuildDefaultEdges(
                self.__m_list_usable_ids(env_policy, graph),
                GraphConstants.INPUT_NODE_ID,
                GraphConstants.OUTPUT_NODE_ID,
            )
        except Exception:
            return DefaultSettingsFactory.s_CreateDefaultEdges()
        finally:
            pass

    def __m_list_usable_ids(
        self, env_policy: RuntimeEnvironmentPolicy, graph: INodeGraphView
    ) -> tuple[str, ...]:
        """Return the nodes of the default chain that this run may use."""
        try:
            return tuple(
                node.m_get_node_id()
                for node in graph.m_get_all_nodes()
                if env_policy.m_is_node_usable(node)
                and node.m_get_node_id() in DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
                and node.m_get_node_id() not in EnvironmentConstants.OPT_IN_NODES
            )
        except Exception as exc:
            raise RuntimeError("Failed to list the usable default nodes") from exc
        finally:
            pass

    def m_drop_locked_nodes(self, document: UserSettingsDocument) -> UserSettingsDocument:
        """Take locked nodes out of the active chain and monitor; their stored values stay."""
        try:
            env_policy = self.__m_env_policy
            if env_policy is None:
                return document
            active_nodes = [
                nid for nid in document.m_get_active_nodes() if not env_policy.m_is_node_locked(nid)
            ]
            audition = document.m_get_audition()
            selected = audition.m_selected_ids
            usable = [nid for nid in selected if not env_policy.m_is_node_locked(nid)]
            if len(usable) != len(selected):
                audition = AuditionSelection.s_FromNodeIds(
                    usable or [GraphConstants.OUTPUT_NODE_ID]
                )
            return document.m_with_updates(
                active_nodes=active_nodes,
                edges=env_policy.m_drop_locked_edges(document.m_get_edges()),
                audition=audition,
            )
        except Exception:
            return document
        finally:
            pass
