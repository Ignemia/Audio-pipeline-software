"""Maps node ids to metadata and factories without knowing any concrete node."""

from src.dsp_core.audio_node import AudioNode
from src.dsp_core.node_factory import INodeFactory
from src.dsp_core.node_meta import NodeMeta
from src.dsp_core.service_result import ServiceResult
from src.dsp_core.status_code import StatusCode


class NodeRegistryConstants:
    """Messages for registry operations."""

    MSG_REGISTERED: str = "Node registered"
    MSG_DUPLICATE: str = "Node id already registered"
    MSG_UNKNOWN: str = "Unknown node id"
    MSG_CREATE_FAILED: str = "Node factory failed"


class NodeRegistry:
    """Open/closed node catalog: new nodes register themselves, nothing else changes."""

    def __init__(self) -> None:
        self._entries: dict = {}

    def register(self, meta: NodeMeta, factory: INodeFactory) -> ServiceResult[bool]:
        """Add a node kind; duplicate ids are rejected."""
        if meta.node_id in self._entries:
            return ServiceResult.err(
                f"{NodeRegistryConstants.MSG_DUPLICATE}: {meta.node_id}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        self._entries[meta.node_id] = (meta, factory)
        return ServiceResult.ok(True, NodeRegistryConstants.MSG_REGISTERED)

    def has(self, node_id: str) -> bool:
        """Return True when node_id is registered."""
        return node_id in self._entries

    def get_meta(self, node_id: str) -> ServiceResult[NodeMeta]:
        """Return metadata for node_id or an error."""
        entry = self._entries.get(node_id)
        if entry is None:
            return ServiceResult.err(
                f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}", code=StatusCode.INVALID_PARAMETER
            )
        return ServiceResult.ok(entry[0])

    def list_meta(self) -> tuple:
        """Return all metadata in registration order."""
        return tuple(meta for meta, _ in self._entries.values())

    def create(self, node_id: str, sample_rate: int) -> ServiceResult[AudioNode]:
        """Build a new node instance for node_id."""
        entry = self._entries.get(node_id)
        if entry is None:
            return ServiceResult.err(
                f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}", code=StatusCode.INVALID_PARAMETER
            )
        meta, factory = entry
        try:
            node = factory.create(meta, sample_rate)
        except (TypeError, ValueError) as exc:
            return ServiceResult.err(
                f"{NodeRegistryConstants.MSG_CREATE_FAILED}: {exc}", code=StatusCode.ERROR
            )
        return ServiceResult.ok(node)
