"""Compiled execution plan."""

from src.dsp_core import AudioNode, OutputPortRole
from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.graph_json_keys import GraphJsonKeys


class CompiledExecutionPlan:
    """Frozen immutable topological execution plan safe for lock-free DSP reads."""

    def __init__(
        self,
        version: int,
        ordered_nodes: tuple[AudioNode, ...],
        ordered_ids: tuple[str, ...],
        inputs_by_node: dict[str, tuple[GraphEdge, ...]],
        reachable_ids: frozenset[str],
        has_complete_path: bool,
    ) -> None:
        """Initialize compiled DAG execution snapshot."""
        try:
            self.__m_version: int = version
            self.__m_ordered_nodes: tuple[AudioNode, ...] = ordered_nodes
            self.__m_ordered_ids: tuple[str, ...] = ordered_ids
            self.__m_inputs_by_node: dict[str, tuple[GraphEdge, ...]] = inputs_by_node
            self.__m_reachable_ids: frozenset[str] = reachable_ids
            self.__m_has_complete_path: bool = has_complete_path
            self.__m_serial: bool = CompiledExecutionPlan.c_IsSerial(inputs_by_node)
        except Exception as exc:
            raise ValueError("Failed to initialize CompiledExecutionPlan") from exc
        finally:
            pass

    @staticmethod
    def c_IsSerial(inputs_by_node: dict[str, tuple[GraphEdge, ...]]) -> bool:
        """Return False when a stream forks, streams meet, or an optional port is used."""
        try:
            sources: set[str] = set()
            for edges in inputs_by_node.values():
                main_inputs = 0
                for edge in edges:
                    source = edge.m_get_source_id()
                    if source in sources or edge.m_get_source_port() != OutputPortRole.MAIN:
                        return False
                    sources.add(source)
                    main_inputs += int(edge.m_get_target_port() == InputPortRole.MAIN)
                if main_inputs > 1:
                    return False
            return True
        except Exception as exc:
            raise ValueError("Failed to classify the execution plan") from exc
        finally:
            pass

    def m_is_serial(self) -> bool:
        """Return True when the active graph is one plain line of nodes."""
        try:
            return self.__m_serial
        except Exception:
            return True
        finally:
            pass

    def m_get_version(self) -> int:
        """Return monotonic compilation revision number."""
        try:
            return self.__m_version
        except Exception:
            return 0
        finally:
            pass

    def m_get_ordered_nodes(self) -> tuple[AudioNode, ...]:
        """Return active AudioNode instances in topological execution order."""
        try:
            return self.__m_ordered_nodes
        except Exception:
            return ()
        finally:
            pass

    def m_get_ordered_ids(self) -> tuple[str, ...]:
        """Return active node IDs in topological execution order."""
        try:
            return self.__m_ordered_ids
        except Exception:
            return ()
        finally:
            pass

    def m_get_inputs_for_node(self, node_id: str) -> tuple[GraphEdge, ...]:
        """Return incoming edges targeting node_id."""
        try:
            return self.__m_inputs_by_node.get(node_id, ())
        except Exception:
            return ()
        finally:
            pass

    def m_is_reachable(self, node_id: str) -> bool:
        """Return True if node_id participates in an active input -> output path."""
        try:
            return node_id in self.__m_reachable_ids
        except Exception:
            return False
        finally:
            pass

    def m_has_complete_path(self) -> bool:
        """Return True when input connects to output along a valid path."""
        try:
            return self.__m_has_complete_path
        except Exception:
            return False
        finally:
            pass

    def m_get_subchain(self, selected_ids: tuple[str, ...]) -> tuple[AudioNode, ...]:
        """Return selected nodes filtered in canonical topological graph order."""
        try:
            selected_set = set(selected_ids)
            return tuple(
                n for n in self.__m_ordered_nodes if n.m_get_node_id() in selected_set
            )
        except Exception:
            return ()
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize active execution order metadata."""
        try:
            return {
                GraphJsonKeys.VERSION: self.__m_version,
                GraphJsonKeys.ORDERED_IDS: list(self.__m_ordered_ids),
            }
        except Exception:
            return {}
        finally:
            pass

