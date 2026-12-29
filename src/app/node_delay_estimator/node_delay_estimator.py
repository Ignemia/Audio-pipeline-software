"""How much every node the sound runs through delays the voice."""

from src.app.node_delay_estimate import NodeDelayEstimate
from src.dsp_core import AudioNode, ILatencyReportingNode, ServiceResult
from src.dsp_graph import ChainDelay, INodeGraphView
from src.dsp_math import DspUnitConverter


class NodeDelayEstimator:
    """Counts the nodes of the running plan; sound devices are not included."""

    def __init__(self, graph: INodeGraphView) -> None:
        """Read the running plan from graph."""
        try:
            self.__m_graph: INodeGraphView = graph
        except Exception as exc:
            raise RuntimeError("Failed to initialize NodeDelayEstimator") from exc
        finally:
            pass

    def m_estimate(
        self, computing_ms: float | None
    ) -> ServiceResult[tuple[NodeDelayEstimate, ...]]:
        """Return one row per node in chain order; none without a complete path.

        computing_ms is what the newest blocks took in all, None while no sound runs. The nodes
        share it by their own times, so the rows add up to exactly this time.
        """
        try:
            plan = self.__m_graph.m_get_active_plan()
            if not plan.m_has_complete_path:
                return ServiceResult.s_Ok(())
            nodes = plan.m_ordered_nodes
            shares = NodeDelayEstimator.c_Share(nodes, computing_ms or 0.0)
            return ServiceResult.s_Ok(
                tuple(
                    NodeDelayEstimator.c_Row(node, share_ms, computing_ms is not None)
                    for node, share_ms in zip(nodes, shares, strict=True)
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Filter delay unavailable: {exc}")
        finally:
            pass

    @staticmethod
    def c_Share(nodes: tuple[AudioNode, ...], computing_ms: float) -> list[float]:
        """Split the time of a block by the nodes' last times; all to the last one without any."""
        try:
            times = [float(node.m_get_telemetry().m_get_execution_time_ns()) for node in nodes]
            total = sum(times)
            if total <= 0.0:
                return [0.0] * (len(nodes) - 1) + [computing_ms]
            return [computing_ms * time_ns / total for time_ns in times]
        except Exception as exc:
            raise RuntimeError("Computing time could not be split") from exc
        finally:
            pass

    @staticmethod
    def c_Row(node: AudioNode, computing_ms: float, is_measured: bool) -> NodeDelayEstimate:
        """Return the row of one node; a node that is off delays nothing."""
        try:
            samples = ChainDelay.s_GetNodeSamples(node)
            waiting = 0
            if samples > 0 and isinstance(node, ILatencyReportingNode):
                waiting = min(samples, node.m_get_waiting_samples())
            rate = node.m_sample_rate
            return NodeDelayEstimate(
                node.m_get_node_id(),
                DspUnitConverter.s_SamplesToMs(samples - waiting, rate),
                DspUnitConverter.s_SamplesToMs(waiting, rate),
                computing_ms,
                is_measured,
            )
        except Exception as exc:
            raise RuntimeError(f"Delay of {node.m_get_node_id()} unavailable: {exc}") from exc
        finally:
            pass
