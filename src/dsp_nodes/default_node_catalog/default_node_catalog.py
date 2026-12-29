"""Data-driven catalog of every node kind available to the workstation."""

from src.dsp_core import NodeIds, NodeImplementationStatus, NodeMeta, NodeRegistry, ServiceResult
from src.dsp_nodes.aec import AecConstants, EchoCancellationNode
from src.dsp_nodes.catalog_entry import CatalogEntry
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.compressor import CompressorConstants, CompressorNode
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseNode, DenoiseParameterConfig
from src.dsp_nodes.eq import EqConstants, EqNode, EqParameterRules
from src.dsp_nodes.gate import GateConstants, NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode, HpfConstants
from src.dsp_nodes.io_common import IoNodeConstants
from src.dsp_nodes.limiter import LimiterConstants, LimiterParameterConfig, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.node_parameter_rules import NodeParameterRules
from src.dsp_nodes.passthrough import PassthroughAudioNode, PassthroughConstants
from src.dsp_nodes.speech_gate import (
    SpeechGateConstants,
    SpeechGateNode,
    SpeechGateParameterConfig,
)
from src.dsp_nodes.virtual_output import VirtualOutputNode


class DefaultNodeCatalog:
    """Data-driven list of every node kind; adding a node means adding one entry here."""

    MSG_REGISTERED_ALL: str = "Default node catalog registered"

    @staticmethod
    def s_Entries() -> tuple[CatalogEntry, ...]:
        """Return the entries in the order of the default chain, then the optional ones."""
        entries: tuple[CatalogEntry, ...] = ()
        try:
            chain = (  # this order is the order of the default chain
                (NodeIds.INPUT, IoNodeConstants.DEFAULT_INPUT_NAME, MicInputNode),
                (NodeIds.GATE, GateConstants.DEFAULT_NAME, NoiseGateNode),
                (NodeIds.AEC, AecConstants.DEFAULT_NAME, EchoCancellationNode),
                (NodeIds.HPF, HpfConstants.DEFAULT_NAME, HighPassFilterNode),
                (NodeIds.SPEECH_GATE, SpeechGateConstants.DEFAULT_NAME, SpeechGateNode),
                (NodeIds.DENOISE, DenoiseConstants.DEFAULT_NAME, DenoiseNode),
                (NodeIds.EQ, EqConstants.DEFAULT_NAME, EqNode),
                (NodeIds.LIMITER, LimiterConstants.DEFAULT_NAME, PeakLimiterNode),
                (NodeIds.COMP, CompressorConstants.DEFAULT_NAME, CompressorNode),
                (NodeIds.OUTPUT, IoNodeConstants.DEFAULT_OUTPUT_NAME, VirtualOutputNode),
            )
            rules = {
                NodeIds.SPEECH_GATE: NodeParameterRules(SpeechGateParameterConfig.s_Defaults),
                NodeIds.DENOISE: NodeParameterRules(DenoiseParameterConfig().m_get_defaults),
                NodeIds.EQ: NodeParameterRules(
                    EqParameterRules.s_Defaults, EqParameterRules.s_CheckConsistency
                ),
                NodeIds.LIMITER: NodeParameterRules(
                    LimiterParameterConfig.s_Defaults,
                    list_chosen_values=LimiterParameterConfig.s_ChosenValues,
                ),
            }
            stub = NodeImplementationStatus.PASSTHROUGH_STUB
            entries = (
                *(
                    CatalogEntry(
                        NodeMeta(
                            node_id,
                            display_name,
                            NodeImplementationStatus.IMPLEMENTED,
                            default_order=position,
                        ),
                        node_class,
                        rules.get(node_id),
                    )
                    for position, (node_id, display_name, node_class) in enumerate(chain)
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_INPUT, PassthroughConstants.ANC_INPUT_TITLE, stub),
                    PassthroughAudioNode,
                ),
                CatalogEntry(
                    NodeMeta(NodeIds.ANC_FILTER, PassthroughConstants.ANC_FILTER_TITLE, stub),
                    PassthroughAudioNode,
                ),
            )
            return entries
        except Exception as exc:
            raise RuntimeError(f"Failed building default catalog entries: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_DefaultChainIds() -> tuple[str, ...]:
        """Return the node ids of the default chain, from the microphone to the output."""
        try:
            return tuple(
                entry.m_meta.m_node_id
                for entry in DefaultNodeCatalog.s_Entries()
                if entry.m_meta.m_default_order is not None
            )
        except Exception as exc:
            raise RuntimeError(f"Failed listing the default chain: {exc}") from exc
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
                res = registry.m_register(
                    entry.m_meta, ClassNodeFactory(entry.m_node_class), entry.m_rules
                )
                if res.m_is_err():
                    return res.m_as_error(count)
                count += 1
            return ServiceResult.s_Ok(count, DefaultNodeCatalog.MSG_REGISTERED_ALL)
        except Exception as exc:
            return ServiceResult.s_Err(f"Catalog registration failed: {exc}", data=count)
        finally:
            pass

