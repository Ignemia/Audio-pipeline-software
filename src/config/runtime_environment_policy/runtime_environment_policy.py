"""Locks filters that are not implemented yet and holds the --test-env rules."""

from src.common import RuntimeEnvironmentMode
from src.config.environment_constants import EnvironmentConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import (
    AudioNode,
    NodeImplementationStatus,
    NodeMeta,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import FilterMessage, GraphEdge, INodeGraphView, InputPortRole


class RuntimeEnvironmentPolicy:
    """Locks filters that are not implemented yet and holds the --test-env rules."""

    def __init__(
        self,
        mode: RuntimeEnvironmentMode = EnvironmentConstants.DEFAULT_MODE,
        catalog: tuple[NodeMeta, ...] = (),
    ) -> None:
        """Take the mode and the node catalog; what it does not list as built stays locked."""
        try:
            self.__m_mode: RuntimeEnvironmentMode = mode
            self.__m_catalog_ids: tuple[str, ...] = tuple(meta.m_node_id for meta in catalog)
            self.__m_names: dict[str, str] = {
                meta.m_node_id: meta.m_display_name for meta in catalog
            }
            self.__m_locked_ids: tuple[str, ...] = tuple(
                meta.m_node_id
                for meta in catalog
                if meta.m_implementation_status != NodeImplementationStatus.IMPLEMENTED
            )
        except Exception as exc:
            raise ValueError("Failed to initialize RuntimeEnvironmentPolicy") from exc
        finally:
            pass

    def m_get_mode(self) -> RuntimeEnvironmentMode:
        """Return active RuntimeEnvironmentMode."""
        try:
            return self.__m_mode
        except Exception:
            return EnvironmentConstants.DEFAULT_MODE
        finally:
            pass

    def m_is_implemented_only(self) -> bool:
        """Return True in the --test-env mode: its own folders, label and default chain."""
        try:
            return self.__m_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY
        except Exception:
            return False
        finally:
            pass

    def m_get_locked_ids(self) -> tuple[str, ...]:
        """Return the ids of the catalog nodes that are not implemented yet."""
        try:
            return self.__m_locked_ids
        except Exception:
            return ()
        finally:
            pass

    def m_get_catalog_ids(self) -> tuple[str, ...]:
        """Return every node id of the catalog in its order; empty without a catalog."""
        try:
            return self.__m_catalog_ids
        except Exception:
            return ()
        finally:
            pass

    def m_get_filter_name(self, node_id: str, graph: INodeGraphView | None) -> str:
        """Return the display name of a filter from the catalog or the graph, else ""."""
        try:
            if node_id in self.__m_names:
                return self.__m_names[node_id]
            node = graph.m_get_node(node_id).m_get_data() if graph is not None else None
            return node.m_get_name() if node is not None else ""
        except Exception:
            return ""
        finally:
            pass

    def m_is_node_usable(self, node: AudioNode) -> bool:
        """Return True if node is implemented and therefore permitted to operate."""
        try:
            return node.m_is_implemented()
        except Exception:
            return False
        finally:
            pass

    def m_is_node_id_usable(self, node_id: str, graph: INodeGraphView) -> bool:
        """Return True if node_id is not locked; --test-env also refuses unknown ids."""
        try:
            if node_id in self.__m_locked_ids:
                return False
            res = graph.m_get_node(node_id)
            node = res.m_get_data()
            if res.m_is_err() or node is None:
                # Normal mode leaves the "not found" answer for an unknown id to the caller.
                return not self.m_is_implemented_only()
            return self.m_is_node_usable(node)
        except Exception:
            return False
        finally:
            pass

    def m_validate_node_id(self, node_id: str, graph: INodeGraphView) -> ServiceResult[bool]:
        """Validate single node access for API endpoints."""
        try:
            if self.m_is_node_id_usable(node_id, graph):
                return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
            if node_id not in self.__m_locked_ids and graph.m_get_node(node_id).m_is_err():
                return ServiceResult.s_Err(
                    EnvironmentConstants.MSG_NODE_UNKNOWN, code=StatusCode.NOT_FOUND, data=False
                )
            message = FilterMessage.s_Name(
                EnvironmentConstants.MSG_NODE_LOCKED_PREFIX,
                self.m_get_filter_name(node_id, graph),
            )
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER, data=False)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                EnvironmentConstants.MSG_NODE_LOCKED_PREFIX,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_validate_edges(
        self,
        edges: list[GraphEdge],
        graph: INodeGraphView,
    ) -> ServiceResult[bool]:
        """Refuse edges that reach a locked node."""
        try:
            for edge in edges:
                for node_id in (edge.m_source_id, edge.m_target_id):
                    if not self.m_is_node_id_usable(node_id, graph):
                        return ServiceResult.s_Err(
                            FilterMessage.s_Name(
                                EnvironmentConstants.MSG_EDGE_LOCKED,
                                self.m_get_filter_name(node_id, graph),
                            ),
                            code=StatusCode.INVALID_PARAMETER,
                            data=False,
                        )
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                EnvironmentConstants.MSG_EDGE_LOCKED,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_validate_audition_ids(
        self,
        node_ids: list[str] | tuple[str, ...],
        graph: INodeGraphView,
    ) -> ServiceResult[bool]:
        """Refuse locked Solo/Multi audition target node IDs."""
        try:
            for nid in node_ids:
                if not self.m_is_node_id_usable(nid, graph):
                    return ServiceResult.s_Err(
                        FilterMessage.s_Name(
                            EnvironmentConstants.MSG_AUDITION_LOCKED,
                            self.m_get_filter_name(nid, graph),
                        ),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                EnvironmentConstants.MSG_AUDITION_LOCKED,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_is_node_locked(self, node_id: str) -> bool:
        """Return True if the catalog holds node_id as not implemented yet."""
        try:
            return node_id in self.__m_locked_ids
        except Exception:
            return False
        finally:
            pass

    def m_drop_locked_edges(self, edges: list[GraphEdge]) -> list[GraphEdge]:
        """Take locked nodes out of the wiring, joining each one's main input to its outputs.

        The rest of the chain stays connected, as it did while the stub passed its input on.
        """
        try:
            kept = list(edges)
            for locked_id in self.__m_locked_ids:
                sources = [
                    edge.m_source_id
                    for edge in kept
                    if edge.m_target_id == locked_id
                    and edge.m_target_port == InputPortRole.MAIN
                ]
                joined = [
                    GraphEdge(source, edge.m_target_id, edge.m_target_port)
                    for edge in kept
                    if edge.m_source_id == locked_id
                    for source in sources
                    if source != edge.m_target_id
                ]
                kept = [
                    edge
                    for edge in kept
                    if locked_id not in (edge.m_source_id, edge.m_target_id)
                ] + joined
            return list(dict.fromkeys(kept))
        except Exception:
            return list(edges)
        finally:
            pass
