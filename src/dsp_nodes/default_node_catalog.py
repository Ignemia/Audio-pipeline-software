"""The single list of nodes available to the workstation."""

from src.dsp_core import NodeIds, NodeImplementationStatus, NodeMeta, NodeRegistry, ServiceResult
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.compressor import CompressorConstants, CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class CatalogEntry:
    """One catalog row: metadata plus the node class implementing it."""

    def __init__(self, meta: NodeMeta, node_class: type) -> None:
        self.meta: NodeMeta = meta
        self.node_class: type = node_class


class DefaultNodeCatalog:
    """Data-driven list of every node kind; adding a node means adding one entry here."""

    IMPLEMENTED: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED
    STUB: NodeImplementationStatus = NodeImplementationStatus.PASSTHROUGH_STUB
    MSG_REGISTERED_ALL: str = "Default node catalog registered"

    @classmethod
    def entries(cls) -> tuple:
        """Return catalog entries in registration order (default chain first, then optional)."""
        return (
            CatalogEntry(
                NodeMeta(NodeIds.INPUT, "Mic Input", cls.IMPLEMENTED, 0, False, IoNodeParamKeys),
                MicInputNode,
            ),
            CatalogEntry(
                NodeMeta(NodeIds.AEC, "Echo Cancellation", cls.IMPLEMENTED, 1, False, AecParamKeys),
                EchoCancellationNode,
            ),
            CatalogEntry(
                NodeMeta(NodeIds.GATE, "Noise Gate", cls.IMPLEMENTED, 2, False, GateParamKeys),
                NoiseGateNode,
            ),
            CatalogEntry(
                NodeMeta(NodeIds.DENOISE, "AI Denoise", cls.STUB, 3), PassthroughAudioNode
            ),
            CatalogEntry(
                NodeMeta(NodeIds.HPF, "High-Pass Filter", cls.STUB, 4), PassthroughAudioNode
            ),
            CatalogEntry(
                NodeMeta(
                    NodeIds.COMP,
                    CompressorConstants.DEFAULT_NAME,
                    cls.IMPLEMENTED,
                    5,
                    False,
                    CompressorParamKeys,
                ),
                CompressorNode,
            ),
            CatalogEntry(NodeMeta(NodeIds.EQ, "Graphic EQ", cls.STUB, 6), PassthroughAudioNode),
            CatalogEntry(
                NodeMeta(
                    NodeIds.LIMITER,
                    LimiterConstants.DEFAULT_NAME,
                    cls.IMPLEMENTED,
                    7,
                    False,
                    LimiterParamKeys,
                ),
                PeakLimiterNode,
            ),
            CatalogEntry(
                NodeMeta(
                    NodeIds.OUTPUT, "Virtual Output", cls.IMPLEMENTED, 8, False, IoNodeParamKeys
                ),
                VirtualOutputNode,
            ),
            CatalogEntry(
                NodeMeta(NodeIds.ANC_INPUT, "ANC Mic Input", cls.STUB, None, True),
                PassthroughAudioNode,
            ),
            CatalogEntry(
                NodeMeta(NodeIds.ANC_FILTER, "ANC Filter", cls.STUB, None, True),
                PassthroughAudioNode,
            ),
        )

    @classmethod
    def register_all(cls, registry: NodeRegistry) -> ServiceResult[int]:
        """Register every catalog entry; returns the count or the first error."""
        count = 0
        for entry in cls.entries():
            res = registry.m_register(entry.meta, ClassNodeFactory(entry.node_class))
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code(), data=count)
            count += 1
        return ServiceResult.s_Ok(count, cls.MSG_REGISTERED_ALL)
