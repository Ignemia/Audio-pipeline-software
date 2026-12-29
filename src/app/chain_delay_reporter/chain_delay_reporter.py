"""How long the nodes the sound runs through hold the voice back."""

from src.dsp_core import ServiceResult
from src.dsp_graph import ChainDelay, INodeGraphView
from src.dsp_math import DspUnitConverter


class ChainDelayReporter:
    """Counts the nodes of the running plan; sound devices are not included."""

    def __init__(self, graph: INodeGraphView) -> None:
        """Read the running plan from graph."""
        try:
            self.__m_graph: INodeGraphView = graph
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChainDelayReporter") from exc
        finally:
            pass

    def m_get_delay_ms(self) -> ServiceResult[float | None]:
        """Return the delay in ms rounded to one decimal, or None without a complete path."""
        try:
            plan = self.__m_graph.m_get_active_plan()
            if not plan.m_has_complete_path:
                return ServiceResult.s_Ok(None)
            delay_ms = 0.0
            for node in plan.m_ordered_nodes:
                delay_ms += DspUnitConverter.s_SamplesToMs(
                    ChainDelay.s_GetNodeSamples(node), node.m_sample_rate
                )
            return ServiceResult.s_Ok(round(delay_ms, 1))
        except Exception as exc:
            return ServiceResult.s_Err(f"Filter delay unavailable: {exc}")
        finally:
            pass
