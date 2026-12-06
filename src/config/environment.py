"""Runtime environment policy and implemented-only testing environment guard."""

from enum import Enum

from src.dsp_core import AudioNode, NodeImplementationStatus, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphEdge


class RuntimeEnvironmentMode(Enum):
    """Execution environment mode controlling full workstation vs implemented-only nodes."""

    FULL_WORKSTATION = "full_workstation"
    IMPLEMENTED_ONLY = "implemented_only"


class EnvironmentConstants:
    """CLI flags, config/recording isolation paths, labels, and validation messages."""

    CLI_FLAG_TEST_ENV: str = "--test-env"
    CLI_FLAG_IMPLEMENTED_ONLY: str = "--implemented-only"
    DEFAULT_MODE: RuntimeEnvironmentMode = RuntimeEnvironmentMode.FULL_WORKSTATION
    MIN_CHAIN_NODES: int = 2
    TEST_ENV_CONFIG_SUBDIR: str = "test_env"
    TEST_ENV_RECORDINGS_SUBDIR: str = "test_env"

    LABEL_FULL_WORKSTATION: str = "Full Workstation"
    LABEL_IMPLEMENTED_ONLY: str = "Implemented-Only Test Env"

    MSG_NODE_LOCKED_PREFIX: str = (
        "Node is not usable in implemented-only testing environment "
        "because it is not yet implemented"
    )
    MSG_EDGE_LOCKED: str = (
        "Graph edge references a node that is locked in implemented-only testing environment"
    )
    MSG_AUDITION_LOCKED: str = (
        "Audition target references a node that is locked in implemented-only testing environment"
    )
    MSG_ENV_USABLE: str = "Node is usable in active runtime environment"


class EnvironmentJsonKeys:
    """Canonical JSON keys for serialized environment state payloads."""

    MODE: str = "mode"
    LABEL: str = "label"
    IMPLEMENTED_ONLY: str = "implemented_only"
    IMPLEMENTED_NODES: str = "implemented_nodes"
    LOCKED_NODES: str = "locked_nodes"
    ALL_CATALOG_NODES: str = "all_catalog_nodes"
    NODE_ID: str = "node_id"
    NAME: str = "name"
    IMPLEMENTATION_STATUS: str = "implementation_status"


class RuntimeEnvironmentPolicy:
    """Enforces implemented-only usability rules across graph, API, audition, and UI."""

    def __init__(
        self,
        mode: RuntimeEnvironmentMode = EnvironmentConstants.DEFAULT_MODE,
    ) -> None:
        self._mode: RuntimeEnvironmentMode = mode
        self._locked_nodes: dict[str, dict[str, str]] = {}
        self._catalog_nodes: list[str] = []

    def get_mode(self) -> RuntimeEnvironmentMode:
        """Return active RuntimeEnvironmentMode."""
        return self._mode

    def is_implemented_only(self) -> bool:
        """Return True when unimplemented passthrough stubs are locked out."""
        return self._mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY

    def clear_catalog_tracking(self) -> bool:
        """Reset tracked catalog and locked-node metadata prior to catalog build."""
        self._locked_nodes.clear()
        self._catalog_nodes.clear()
        return True

    def register_catalog_node(
        self,
        node_id: str,
        name: str,
        implementation_status: NodeImplementationStatus,
    ) -> bool:
        """Record a workstation catalog entry and mark it locked when omitted in test mode."""
        if node_id not in self._catalog_nodes:
            self._catalog_nodes.append(node_id)
        if (
            self.is_implemented_only()
            and implementation_status != NodeImplementationStatus.IMPLEMENTED
        ):
            self._locked_nodes[node_id] = {
                EnvironmentJsonKeys.NODE_ID: node_id,
                EnvironmentJsonKeys.NAME: name,
                EnvironmentJsonKeys.IMPLEMENTATION_STATUS: implementation_status.value,
            }
        else:
            self._locked_nodes.pop(node_id, None)
        return True

    def is_node_usable(self, node: AudioNode) -> bool:
        """Return True if node is permitted to operate in the current environment."""
        if not self.is_implemented_only():
            return True
        return node.m_is_implemented()

    def is_node_id_usable(self, node_id: str, graph: AudioGraphService) -> bool:
        """Return True if node_id is registered and permitted in the active environment."""
        if not self.is_implemented_only():
            return True
        if node_id in self._locked_nodes:
            return False
        res = graph.m_get_node(node_id)
        node = res.m_get_data()
        if res.m_is_err() or node is None:
            return False
        return self.is_node_usable(node)

    def validate_node_id(self, node_id: str, graph: AudioGraphService) -> ServiceResult[bool]:
        """Validate single node access for API endpoints."""
        if not self.is_implemented_only():
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        if self.is_node_id_usable(node_id, graph):
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        return ServiceResult.s_Err(
            f"{EnvironmentConstants.MSG_NODE_LOCKED_PREFIX}: '{node_id}'",
            code=StatusCode.INVALID_PARAMETER,
            data=False,
        )

    def validate_edges(
        self,
        edges: list[GraphEdge],
        graph: AudioGraphService,
    ) -> ServiceResult[bool]:
        """Validate every edge endpoint against active environment rules."""
        if not self.is_implemented_only():
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        for edge in edges:
            src = edge.m_get_source_id()
            dst = edge.m_get_target_id()
            if not self.is_node_id_usable(src, graph) or not self.is_node_id_usable(dst, graph):
                return ServiceResult.s_Err(
                    f"{EnvironmentConstants.MSG_EDGE_LOCKED}: '{src}' -> '{dst}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
        return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)

    def validate_audition_ids(
        self,
        node_ids: list[str] | tuple[str, ...],
        graph: AudioGraphService,
    ) -> ServiceResult[bool]:
        """Validate Solo/Multi audition target node IDs under active environment rules."""
        if not self.is_implemented_only():
            return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)
        for nid in node_ids:
            if not self.is_node_id_usable(nid, graph):
                return ServiceResult.s_Err(
                    f"{EnvironmentConstants.MSG_AUDITION_LOCKED}: '{nid}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
        return ServiceResult.s_Ok(True, EnvironmentConstants.MSG_ENV_USABLE)

    def build_default_edges(
        self,
        implemented_order: tuple[str, ...],
        input_id: str,
        output_id: str,
    ) -> list[GraphEdge]:
        """Build sequential wiring connecting currently implemented nodes from input to output."""
        if len(implemented_order) < EnvironmentConstants.MIN_CHAIN_NODES:
            return []
        chain = [nid for nid in implemented_order if nid != input_id and nid != output_id]
        ordered = (
            [input_id, *chain, output_id]
            if input_id in implemented_order and output_id in implemented_order
            else list(implemented_order)
        )
        edges: list[GraphEdge] = []
        for idx in range(len(ordered) - 1):
            edges.append(GraphEdge(ordered[idx], ordered[idx + 1]))
        return edges

    def to_dict(self, graph: AudioGraphService) -> dict[str, object]:
        """Serialize environment metadata for REST responses and UI gating."""
        implemented_ids: list[str] = []
        for node in graph.m_get_all_nodes():
            if self.is_node_usable(node):
                implemented_ids.append(node.m_get_node_id())

        locked_ids = sorted(self._locked_nodes.keys())
        label = (
            EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
            if self.is_implemented_only()
            else EnvironmentConstants.LABEL_FULL_WORKSTATION
        )
        return {
            EnvironmentJsonKeys.MODE: self._mode.value,
            EnvironmentJsonKeys.LABEL: label,
            EnvironmentJsonKeys.IMPLEMENTED_ONLY: self.is_implemented_only(),
            EnvironmentJsonKeys.IMPLEMENTED_NODES: implemented_ids,
            EnvironmentJsonKeys.LOCKED_NODES: locked_ids,
            EnvironmentJsonKeys.ALL_CATALOG_NODES: list(self._catalog_nodes)
            if self._catalog_nodes
            else sorted(set(implemented_ids) | set(locked_ids)),
        }


__all__ = [
    "RuntimeEnvironmentMode",
    "EnvironmentConstants",
    "EnvironmentJsonKeys",
    "RuntimeEnvironmentPolicy",
]
