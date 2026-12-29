"""Data-driven catalog of every node kind available to the workstation."""

from src.dsp_core import NodeIds, NodeImplementationStatus, NodeMeta, NodeRegistry, ServiceResult
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.catalog_entry import CatalogEntry
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.compressor import CompressorConstants, CompressorNode, CompressorParamKeys
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseNode, DenoiseParamKeys
from src.dsp_nodes.eq import EqConstants, EqNode, EqParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode, HpfConstants, HpfParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateConstants, SpeechGateNode, SpeechGateParamKeys
from src.dsp_nodes.virtual_output import VirtualOutputNode


class DefaultNodeCatalog:
    """Data-driven list of every node kind; adding a node means adding one entry here."""

    MSG_REGISTERED_ALL: str = "Default node catalog registered"

    @staticmethod
    def s_Entries() -> tuple[CatalogEntry, ...]:
        """Return catalog entries in registration order (default chain first, then optional)."""
        entries: tuple[CatalogEntry, ...] = ()
        try:
            implemented = NodeImplementationStatus.IMPLEMENTED
            stub = NodeImplementationStatus.PASSTHROUGH_STUB
            entries = (
                CatalogEntry(
                    NodeMeta(
                        NodeIds.INPUT,
                        "Mic Input",
                        implemented,
                        default_order=0,
                        param_keys=IoNodeParamKeys,
                    ),
                    MicInputNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.AEC,
                        "Echo Cancellation",
                        implemented,
                        default_order=2,
                        param_keys=AecParamKeys,
                    ),
                    EchoCancellationNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.GATE,
                        "Noise Gate",
                        implemented,
                        default_order=1,
                        param_keys=GateParamKeys,
                    ),
                    NoiseGateNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.DENOISE,
                        DenoiseConstants.DEFAULT_NAME,
                        implemented,
                        default_order=5,
                        param_keys=DenoiseParamKeys,
                    ),
                    DenoiseNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.HPF,
                        HpfConstants.DEFAULT_NAME,
                        implemented,
                        default_order=3,
                        param_keys=HpfParamKeys,
                    ),
                    HighPassFilterNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.COMP,
                        CompressorConstants.DEFAULT_NAME,
                        implemented,
                        default_order=8,
                        param_keys=CompressorParamKeys,
                    ),
                    CompressorNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.EQ,
                        EqConstants.DEFAULT_NAME,
                        implemented,
                        default_order=6,
                        param_keys=EqParamKeys,
                    ),
                    EqNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.LIMITER,
                        LimiterConstants.DEFAULT_NAME,
                        implemented,
                        default_order=7,
                        param_keys=LimiterParamKeys,
                    ),
                    PeakLimiterNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.OUTPUT,
                        "Virtual Output",
                        implemented,
                        default_order=9,
                        param_keys=IoNodeParamKeys,
                    ),
                    VirtualOutputNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.SPEECH_GATE,
                        SpeechGateConstants.DEFAULT_NAME,
                        implemented,
                        default_order=4,
                        param_keys=SpeechGateParamKeys,
                    ),
                    SpeechGateNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_INPUT, "ANC Mic Input", stub, optional=True),
                    PassthroughAudioNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_FILTER, "ANC Filter", stub, optional=True),
                    PassthroughAudioNode,
                ),
            )
            return entries
        except Exception as exc:
            raise RuntimeError(f"Failed building default catalog entries: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_RegisterAll(registry: NodeRegistry) -> ServiceResult[int]:
        """Register every catalog entry; returns the count or the first error."""
        count = 0
        try:
            if registry is None:
                return ServiceResult.s_Err("NodeRegistry is required", data=0)
            for entry in DefaultNodeCatalog.s_Entries():
                res = registry.m_register(entry.m_meta, ClassNodeFactory(entry.m_node_class))
                if res.m_is_err():
                    return res.m_as_error(count)
                count += 1
            return ServiceResult.s_Ok(count, DefaultNodeCatalog.MSG_REGISTERED_ALL)
        except Exception as exc:
            return ServiceResult.s_Err(f"Catalog registration failed: {exc}", data=count)
        finally:
            pass

