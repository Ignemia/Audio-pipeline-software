"""Maps node ids to metadata and factories without knowing any concrete node."""

from src.dsp_core.audio_node import AudioNode
from src.dsp_core.enums import StatusCode
from src.dsp_core.i_node_factory import INodeFactory
from src.dsp_core.node_meta import NodeMeta
from src.dsp_core.node_registry_constants import NodeRegistryConstants
from src.dsp_core.service_result import ServiceResult


class NodeRegistry:
    """Open/closed node catalog: new nodes register themselves, nothing else changes."""

    def __init__(self) -> None:
        """Initialize empty registry entry table."""
        try:
            self.__m_entries: dict[str, tuple[NodeMeta, INodeFactory]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize NodeRegistry") from exc
        finally:
            pass

    def m_register(self, meta: NodeMeta, factory: INodeFactory) -> ServiceResult[bool]:
        """Add a node kind; duplicate ids are rejected."""
        try:
            if meta is None or factory is None:
                return ServiceResult.s_Err(
                    NodeRegistryConstants.MSG_CREATE_FAILED,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if meta.m_node_id in self.__m_entries:
                return ServiceResult.s_Err(
                    f"{NodeRegistryConstants.MSG_DUPLICATE}: {meta.m_node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.__m_entries[meta.m_node_id] = (meta, factory)
            return ServiceResult.s_Ok(True, NodeRegistryConstants.MSG_REGISTERED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{NodeRegistryConstants.MSG_CREATE_FAILED}: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass

    def m_has(self, node_id: str) -> bool:
        """Return True when node_id is registered."""
        try:
            if not node_id:
                return False
            return node_id in self.__m_entries
        except Exception:
            return False
        finally:
            pass

    def m_get_meta(self, node_id: str) -> ServiceResult[NodeMeta]:
        """Return metadata for node_id or an error."""
        try:
            if not node_id:
                return ServiceResult.s_Err(
                    f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            entry = self.__m_entries.get(node_id)
            if entry is None:
                return ServiceResult.s_Err(
                    f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            meta, _factory = entry
            return ServiceResult.s_Ok(meta)
        except Exception as exc:
            return ServiceResult.s_Err(f"Metadata lookup error: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_list_meta(self) -> tuple[NodeMeta, ...]:
        """Return all metadata in registration order."""
        try:
            return tuple(meta for meta, _ in self.__m_entries.values())
        except Exception:
            return ()
        finally:
            pass

    def m_create(self, node_id: str, sample_rate: int) -> ServiceResult[AudioNode]:
        """Build a new node instance for node_id."""
        try:
            if not node_id:
                return ServiceResult.s_Err(
                    f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            entry = self.__m_entries.get(node_id)
            if entry is None:
                return ServiceResult.s_Err(
                    f"{NodeRegistryConstants.MSG_UNKNOWN}: {node_id}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            meta, factory = entry
            node = factory.m_create(meta, sample_rate)
            return ServiceResult.s_Ok(node)
        except (TypeError, ValueError) as exc:
            return ServiceResult.s_Err(
                f"{NodeRegistryConstants.MSG_CREATE_FAILED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass
