"""Graph edge."""



from src.dsp_graph.input_port_role import InputPortRole
from src.dsp_graph.graph_constants import GraphJsonKeys


class GraphEdge:
    """Immutable directed edge connecting a source node output to a target node input port."""

    def __init__(
        self,
        source_id: str,
        target_id: str,
        target_port: InputPortRole = InputPortRole.MAIN,
    ) -> None:
        self._source_id: str = source_id
        self._target_id: str = target_id
        self._target_port: InputPortRole = target_port

    def get_source_id(self) -> str:
        """Return upstream source node ID."""
        return self._source_id

    def get_target_id(self) -> str:
        """Return downstream target node ID."""
        return self._target_id

    def get_target_port(self) -> InputPortRole:
        """Return input port role (MAIN or ANC_REF)."""
        return self._target_port

    def to_dict(self) -> dict[str, str]:
        """Serialize edge to canonical JSON dictionary."""
        return {
            GraphJsonKeys.SOURCE_ID: self._source_id,
            GraphJsonKeys.TARGET_ID: self._target_id,
            GraphJsonKeys.TARGET_PORT: self._target_port.value,
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GraphEdge):
            return False
        return (
            self._source_id == other._source_id
            and self._target_id == other._target_id
            and self._target_port == other._target_port
        )

    def __hash__(self) -> int:
        return hash((self._source_id, self._target_id, self._target_port))
