"""How long the nodes the sound runs through hold the voice back."""

from src.config import PipelineStateStoreService
from src.dsp_core import DspBaseConstants, ILatencyReportingNode, ServiceResult
from src.dsp_graph import AudioGraphService
from src.dsp_math import DspUnitConverter


class ChainDelayReporter:
    """Counts the nodes of the running plan; sound devices are not included."""

    def __init__(self, graph: AudioGraphService, state_store: PipelineStateStoreService) -> None:
        """Read the running plan from graph and the sample rate from state_store."""
        try:
            self.__m_graph: AudioGraphService = graph
            self.__m_store: PipelineStateStoreService = state_store
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChainDelayReporter") from exc
        finally:
            pass

    def m_get_delay_ms(self) -> ServiceResult[float | None]:
        """Return the delay in ms rounded to one decimal, or None without a complete path."""
        try:
            plan = self.__m_graph.m_get_active_plan()
            if not plan.m_has_complete_path():
                return ServiceResult.s_Ok(None)
            document = self.__m_store.m_get_document_snapshot()
            store_rate = document.m_get_global_settings().m_get_sample_rate()
            fallback_rate = (
                store_rate if store_rate > 0 else DspBaseConstants.DEFAULT_SAMPLE_RATE
            )
            delay_ms = 0.0
            for node in plan.m_get_ordered_nodes():
                if not isinstance(node, ILatencyReportingNode) or not node.m_is_enabled():
                    continue
                if (
                    node.m_get_fault_state().m_is_tripped()
                    and not node.m_keeps_delay_when_tripped()
                ):
                    continue
                node_rate = node.m_sample_rate if node.m_sample_rate > 0 else fallback_rate
                delay_ms += DspUnitConverter.s_SamplesToMs(
                    node.m_get_latency_samples(), node_rate
                )
            return ServiceResult.s_Ok(round(delay_ms, 1))
        except Exception as exc:
            return ServiceResult.s_Err(f"Filter delay unavailable: {exc}")
        finally:
            pass
