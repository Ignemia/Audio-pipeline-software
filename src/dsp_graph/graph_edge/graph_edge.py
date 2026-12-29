"""One wire from a node's output to an input port of another node."""

from collections.abc import Sequence
from itertools import pairwise

from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.graph_json_keys import GraphJsonKeys


class GraphEdge:
    """Immutable directed edge connecting a source node output to a target port."""

    def __init__(
        self,
        source_id: str,
        target_id: str,
        target_port: InputPortRole = InputPortRole.MAIN,
    ) -> None:
        """Initialize directed graph edge."""
        try:
            self.__m_source_id: str = source_id
            self.__m_target_id: str = target_id
            self.__m_target_port: InputPortRole = target_port
        except Exception as exc:
            raise ValueError("Failed to initialize GraphEdge") from exc
        finally:
            pass

    @staticmethod
    def s_Chain(node_ids: Sequence[str]) -> list["GraphEdge"]:
        """Return the wires that connect the nodes one after the other on their main input."""
        try:
            return [GraphEdge(source, target) for source, target in pairwise(node_ids)]
        except Exception as exc:
            raise ValueError("Failed to wire a chain of nodes") from exc
        finally:
            pass

    def m_get_source_id(self) -> str:
        """Return upstream source node ID."""
        try:
            return self.__m_source_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_target_id(self) -> str:
        """Return downstream target node ID."""
        try:
            return self.__m_target_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_target_port(self) -> InputPortRole:
        """Return input port role (MAIN or ANC_REF)."""
        try:
            return self.__m_target_port
        except Exception:
            return InputPortRole.MAIN
        finally:
            pass

    def m_to_dict(self) -> dict[str, str]:
        """Serialize edge to canonical JSON dictionary."""
        try:
            return {
                GraphJsonKeys.SOURCE_ID: self.__m_source_id,
                GraphJsonKeys.TARGET_ID: self.__m_target_id,
                GraphJsonKeys.TARGET_PORT: self.__m_target_port.value,
            }
        except Exception:
            return {}
        finally:
            pass

    def __eq__(self, other: object) -> bool:
        """Return True if other is an identical GraphEdge."""
        try:
            if not isinstance(other, GraphEdge):
                return False
            return (
                self.__m_source_id == other.__m_source_id
                and self.__m_target_id == other.__m_target_id
                and self.__m_target_port == other.__m_target_port
            )
        except Exception:
            return False
        finally:
            pass

    def __hash__(self) -> int:
        """Return hash of edge tuple."""
        try:
            return hash((self.__m_source_id, self.__m_target_id, self.__m_target_port))
        except Exception:
            return 0
        finally:
            pass

