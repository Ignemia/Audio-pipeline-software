"""Locks filters that are not implemented yet and holds the --test-env rules."""

from src.common import RuntimeEnvironmentMode
from src.config.environment_constants import EnvironmentConstants
from src.config.environment_json_keys import EnvironmentJsonKeys
from src.dsp_core import AudioNode, NodeImplementationStatus, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphEdge, InputPortRole


class RuntimeEnvironmentPolicy:
    """Locks filters that are not implemented yet and holds the --test-env rules."""

    def __init__(
        self,
        mode: RuntimeEnvironmentMode = EnvironmentConstants.DEFAULT_MODE,
    ) -> None:
        """Initialize runtime environment usability policy."""
        try:
            self.__m_mode: RuntimeEnvironmentMode = mode
            self.__m_locked_nodes: dict[str, dict[str, str]] = {}
            self.__m_catalog_nodes: list[str] = []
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

    def m_clear_catalog_tracking(self) -> bool:
        """Reset tracked catalog and locked-node metadata prior to catalog build."""
        try:
            self.__m_locked_nodes.clear()
            self.__m_catalog_nodes.clear()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_register_catalog_node(
        self,
        node_id: str,
        name: str,
        implementation_status: NodeImplementationStatus,
    ) -> bool:
        """Record a workstation catalog entry and lock it when it is not implemented."""
        try:
            if node_id not in self.__m_catalog_nodes:
                self.__m_catalog_nodes.append(node_id)
            if implementation_status != NodeImplementationStatus.IMPLEMENTED:
                self.__m_locked_nodes[node_id] = {
                    EnvironmentJsonKeys.NODE_ID: node_id,
                    EnvironmentJsonKeys.NAME: name,
                    EnvironmentJsonKeys.IMPLEMENTATION_STATUS: implementation_status.value,
                }
            else:
                self.__m_locked_nodes.pop(node_id, None)
            return True
        except Exception:
            return False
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

    def m_is_node_id_usable(self, node_id: str, graph: AudioGraphService) -> bool:
        """Return True if node_id is not locked; --test-env also refuses unknown ids."""
        try:
            if node_id in self.__m_locked_nodes:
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

    def m_validate_node_id(self, node_id: str, graph: AudioGraphService) -> ServiceResult[bool]:
        """Validate single node access for API endpoints."""
        try:
            if self.m_is_node_id_usable(node_id, graph):
                return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
            message = f"{EnvironmentConstants.MSG_NODE_LOCKED_PREFIX}: '{node_id}'"
            if node_id not in self.__m_locked_nodes and graph.m_get_node(node_id).m_is_err():
                message = EnvironmentConstants.MSG_NODE_UNKNOWN.format(node_id=node_id)
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER, data=False)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EnvironmentConstants.MSG_NODE_LOCKED_PREFIX}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_validate_edges(
        self,
        edges: list[GraphEdge],
        graph: AudioGraphService,
    ) -> ServiceResult[bool]:
        """Refuse edges that reach a locked node."""
        try:
            for edge in edges:
                src = edge.m_get_source_id()
                dst = edge.m_get_target_id()
                if not self.m_is_node_id_usable(src, graph) or not self.m_is_node_id_usable(
                    dst, graph
                ):
                    return ServiceResult.s_Err(
                        f"{EnvironmentConstants.MSG_EDGE_LOCKED}: '{src}' -> '{dst}'",
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EnvironmentConstants.MSG_EDGE_LOCKED}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_validate_audition_ids(
        self,
        node_ids: list[str] | tuple[str, ...],
        graph: AudioGraphService,
    ) -> ServiceResult[bool]:
        """Refuse locked Solo/Multi audition target node IDs."""
        try:
            for nid in node_ids:
                if not self.m_is_node_id_usable(nid, graph):
                    return ServiceResult.s_Err(
                        f"{EnvironmentConstants.MSG_AUDITION_LOCKED}: '{nid}'",
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EnvironmentConstants.MSG_AUDITION_LOCKED}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        finally:
            pass

    def m_is_node_locked(self, node_id: str) -> bool:
        """Return True if the catalog holds node_id as not implemented yet."""
        try:
            return node_id in self.__m_locked_nodes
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
            for locked_id in self.__m_locked_nodes:
                sources = [
                    edge.m_get_source_id()
                    for edge in kept
                    if edge.m_get_target_id() == locked_id
                    and edge.m_get_target_port() == InputPortRole.MAIN
                ]
                joined = [
                    GraphEdge(source, edge.m_get_target_id(), edge.m_get_target_port())
                    for edge in kept
                    if edge.m_get_source_id() == locked_id
                    for source in sources
                    if source != edge.m_get_target_id()
                ]
                kept = [
                    edge
                    for edge in kept
                    if locked_id not in (edge.m_get_source_id(), edge.m_get_target_id())
                ] + joined
            return list(dict.fromkeys(kept))
        except Exception:
            return list(edges)
        finally:
            pass

    def m_build_default_edges(
        self,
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
            edges: list[GraphEdge] = []
            for idx in range(len(ordered) - 1):
                edges.append(GraphEdge(ordered[idx], ordered[idx + 1]))
            return edges
        except Exception:
            return []
        finally:
            pass

    def m_to_dict(self, graph: AudioGraphService) -> dict[str, object]:
        """Serialize environment metadata for REST responses and UI gating."""
        try:
            implemented_ids: list[str] = []
            for node in graph.m_get_all_nodes():
                if self.m_is_node_usable(node):
                    implemented_ids.append(node.m_get_node_id())

            locked_ids = sorted(self.__m_locked_nodes.keys())
            label = (
                EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
                if self.m_is_implemented_only()
                else EnvironmentConstants.LABEL_FULL_WORKSTATION
            )
            return {
                EnvironmentJsonKeys.MODE: self.__m_mode.value,
                EnvironmentJsonKeys.LABEL: label,
                EnvironmentJsonKeys.IMPLEMENTED_ONLY: self.m_is_implemented_only(),
                EnvironmentJsonKeys.IMPLEMENTED_NODES: implemented_ids,
                EnvironmentJsonKeys.LOCKED_NODES: locked_ids,
                EnvironmentJsonKeys.ALL_CATALOG_NODES: (
                    list(self.__m_catalog_nodes)
                    if self.__m_catalog_nodes
                    else sorted(set(implemented_ids) | set(locked_ids))
                ),
            }
        except Exception:
            return {}
        finally:
            pass

