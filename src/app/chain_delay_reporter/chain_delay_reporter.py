"""How long the nodes the sound runs through hold the voice back."""

from src.dsp_core import ILatencyReportingNode, ServiceResult
from src.dsp_graph import AudioGraphService
from src.dsp_math import DspUnitConverter


class ChainDelayReporter:
    """Counts the nodes of the running plan; sound devices are not included."""

    def __init__(self, graph: AudioGraphService) -> None:
        """Read the running plan from graph."""
        try:
            self.__m_graph: AudioGraphService = graph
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
            delay_ms = 0.0
            for node in plan.m_get_ordered_nodes():
                if not isinstance(node, ILatencyReportingNode) or not node.m_is_enabled():
                    continue
                if (
                    node.m_get_fault_state().m_is_tripped()
                    and not node.m_keeps_delay_when_tripped()
                ):
                    continue
                delay_ms += DspUnitConverter.s_SamplesToMs(
                    node.m_get_latency_samples(), node.m_sample_rate
                )
            return ServiceResult.s_Ok(round(delay_ms, 1))
        except Exception as exc:
            return ServiceResult.s_Err(f"Filter delay unavailable: {exc}")
        finally:
            pass
