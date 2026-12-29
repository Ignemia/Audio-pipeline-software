"""Finds the denoise node in the graph and says what it can do."""

from enum import Enum

from src.dsp_core import AudioNode, IDenoiseStatusSource, IFixedModelNode, NodeIds
from src.dsp_graph import AudioGraphService


class DenoiseNodeLookup:
    """Looks at the live graph each time; None when there is no such node or capability."""

    def __init__(self, graph: AudioGraphService) -> None:
        """graph holds the live nodes."""
        try:
            self.__m_graph: AudioGraphService = graph
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseNodeLookup") from exc
        finally:
            pass

    def m_get_node(self) -> AudioNode | None:
        """Return the live denoise node."""
        try:
            return self.__m_graph.m_get_node(NodeIds.DENOISE).m_get_data()
        except Exception:
            return None
        finally:
            pass

    def m_get_status_source(self) -> IDenoiseStatusSource | None:
        """Return the node as the source of the denoise status."""
        try:
            node = self.m_get_node()
            return node if isinstance(node, IDenoiseStatusSource) else None
        except Exception:
            return None
        finally:
            pass

    def m_get_fixed_model_node(self) -> IFixedModelNode | None:
        """Return the node as the keeper of one model per session."""
        try:
            node = self.m_get_node()
            return node if isinstance(node, IFixedModelNode) else None
        except Exception:
            return None
        finally:
            pass

    def m_get_engine_id(self) -> Enum | None:
        """Return the model that runs, or None."""
        try:
            node = self.m_get_fixed_model_node()
            return node.m_get_engine_id() if node is not None else None
        except Exception:
            return None
        finally:
            pass
