"""Data-driven catalog of every node kind available to the workstation."""

from src.dsp_core import NodeIds, NodeImplementationStatus, NodeMeta, NodeRegistry, ServiceResult
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.catalog_entry import CatalogEntry
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.compressor import CompressorConstants, CompressorNode, CompressorParamKeys
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseNode, DenoiseParamKeys
from src.dsp_nodes.eq import EqConstants, EqNode, EqParamKeys
from src.dsp_nodes.formant_vad import FormantVadConstants, FormantVadNode, FormantVadParamKeys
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

    IMPLEMENTED: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED
    STUB: NodeImplementationStatus = NodeImplementationStatus.PASSTHROUGH_STUB
    MSG_REGISTERED_ALL: str = "Default node catalog registered"

    @staticmethod
    def s_Entries() -> tuple[CatalogEntry, ...]:
        """Return catalog entries in registration order (default chain first, then optional)."""
        entries: tuple[CatalogEntry, ...] = ()
        try:
            impl = DefaultNodeCatalog.IMPLEMENTED
            stub = DefaultNodeCatalog.STUB
            entries = (
                CatalogEntry(
                    NodeMeta(NodeIds.INPUT, "Mic Input", impl, 0, False, IoNodeParamKeys),
                    MicInputNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.AEC, "Echo Cancellation", impl, 2, False, AecParamKeys),
                    EchoCancellationNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.GATE, "Noise Gate", impl, 1, False, GateParamKeys),
                    NoiseGateNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.DENOISE,
                        DenoiseConstants.DEFAULT_NAME,
                        impl,
                        5,
                        False,
                        DenoiseParamKeys,
                    ),
                    DenoiseNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.HPF, HpfConstants.DEFAULT_NAME, impl, 3, False, HpfParamKeys),
                    HighPassFilterNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.COMP,
                        CompressorConstants.DEFAULT_NAME,
                        impl,
                        8,
                        False,
                        CompressorParamKeys,
                    ),
                    CompressorNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.EQ, EqConstants.DEFAULT_NAME, impl, 6, False, EqParamKeys),
                    EqNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.LIMITER,
                        LimiterConstants.DEFAULT_NAME,
                        impl,
                        7,
                        False,
                        LimiterParamKeys,
                    ),
                    PeakLimiterNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.OUTPUT, "Virtual Output", impl, 9, False, IoNodeParamKeys),
                    VirtualOutputNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.SPEECH_GATE,
                        SpeechGateConstants.DEFAULT_NAME,
                        impl,
                        4,
                        False,
                        SpeechGateParamKeys,
                    ),
                    SpeechGateNode,
                ),
                CatalogEntry(
                    NodeMeta(
                        NodeIds.FORMANT_VAD,
                        FormantVadConstants.DEFAULT_NAME,
                        impl,
                        None,
                        True,
                        FormantVadParamKeys,
                    ),
                    FormantVadNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_INPUT, "ANC Mic Input", stub, None, True),
                    PassthroughAudioNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_FILTER, "ANC Filter", stub, None, True),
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
                    return ServiceResult.s_Err(
                        res.m_get_message(), code=res.m_get_code(), data=count
                    )
                count += 1
            return ServiceResult.s_Ok(count, DefaultNodeCatalog.MSG_REGISTERED_ALL)
        except Exception as exc:
            return ServiceResult.s_Err(f"Catalog registration failed: {exc}", data=count)
        finally:
            pass

