"""How long the nodes the sound runs through hold the voice back."""

from src.config import PipelineStateStoreService
from src.dsp_core import DspBaseConstants, ILatencyReportingNode, ServiceResult
from src.dsp_graph import AudioGraphService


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

    def m_has_complete_path(self) -> bool:
        """Return True if the microphone is wired through to the virtual output."""
        try:
            return self.__m_graph.m_get_active_plan().m_has_complete_path()
        except Exception:
            return False
        finally:
            pass

    def m_get_delay_ms(self) -> ServiceResult[float]:
        """Return the delay in ms, rounded to one decimal; 0.0 without a complete path."""
        try:
            plan = self.__m_graph.m_get_active_plan()
            if not plan.m_has_complete_path():
                return ServiceResult.s_Ok(0.0)
            samples = 0
            for node in plan.m_get_ordered_nodes():
                if not isinstance(node, ILatencyReportingNode) or not node.m_is_enabled():
                    continue
                if (
                    node.m_get_fault_state().m_is_tripped()
                    and not node.m_keeps_delay_when_tripped()
                ):
                    continue
                samples += node.m_get_latency_samples()
            document = self.__m_store.m_get_document_snapshot()
            rate = document.m_get_global_settings().m_sample_rate
            delay_ms = samples * 1000.0 / (rate or DspBaseConstants.DEFAULT_SAMPLE_RATE)
            return ServiceResult.s_Ok(round(delay_ms, 1))
        except Exception as exc:
            return ServiceResult.s_Err(f"Filter delay unavailable: {exc}")
        finally:
            pass
