"""Aligns branches in time where they meet, so their sum does not sound hollow."""

import numpy as np

from src.dsp_core import AudioNode, ILatencyReportingNode
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_math import CircularDelayLine, ScratchBuffer


class PathDelayAligner:
    """Delays each cable into a merging input by the lead it has over the slowest branch.

    Node latencies can change while audio runs (a lookahead slider, a bypass), so the delays are
    recomputed every block. A changed delay is crossfaded over one block instead of jumping.
    """

    def __init__(self) -> None:
        """Start without any merging input."""
        try:
            self.__m_plan: CompiledExecutionPlan | None = None
            self.__m_lines: dict[GraphEdge, tuple[CircularDelayLine, CircularDelayLine]] = {}
            self.__m_active: dict[GraphEdge, int] = {}
            self.__m_target: dict[GraphEdge, int] = {}
            self.__m_max_delay: int = 0
            self.__m_fading: np.ndarray = np.zeros(0, dtype=np.float32)
            self.__m_ramp: np.ndarray = np.zeros(0, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize PathDelayAligner") from exc
        finally:
            pass

    def m_configure(self, plan: CompiledExecutionPlan, sample_rate: int) -> bool:
        """Allocate the delay lines of every cable that ends in a merging input."""
        try:
            self.__m_plan = plan
            self.__m_max_delay = round(
                GraphConstants.MAX_ALIGN_MS * sample_rate / GraphConstants.MS_PER_S
            )
            self.__m_lines = {}
            for node_id in plan.m_get_ordered_ids():
                edges = PathDelayAligner.c_MainEdges(plan, node_id)
                if len(edges) < 2:
                    continue
                for edge in edges:
                    self.__m_lines[edge] = (
                        CircularDelayLine(self.__m_max_delay),
                        CircularDelayLine(self.__m_max_delay),
                    )
            self.m_update_delays()
            self.__m_active = dict(self.__m_target)
            return True
        except Exception as exc:
            raise RuntimeError("PathDelayAligner configuration failed") from exc
        finally:
            pass

    @staticmethod
    def c_MainEdges(plan: CompiledExecutionPlan, node_id: str) -> tuple[GraphEdge, ...]:
        """Return the cables into a node's main input."""
        try:
            return tuple(
                edge
                for edge in plan.m_get_inputs_for_node(node_id)
                if edge.m_get_target_port() == InputPortRole.MAIN
            )
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def c_EffectiveLatency(node: AudioNode) -> int:
        """Return the delay a node adds right now; a bypassed node adds none."""
        try:
            if not isinstance(node, ILatencyReportingNode) or not node.m_is_enabled():
                return 0
            return max(0, node.m_get_latency_samples())
        except Exception:
            return 0
        finally:
            pass

    def m_update_delays(self) -> bool:
        """Recompute how far every merging cable leads the slowest one (once per block)."""
        try:
            plan = self.__m_plan
            if plan is None or not self.__m_lines:
                return True
            leaves_at: dict[str, int] = {}
            for node in plan.m_get_ordered_nodes():
                node_id = node.m_get_node_id()
                edges = PathDelayAligner.c_MainEdges(plan, node_id)
                arrivals = [leaves_at.get(edge.m_get_source_id(), 0) for edge in edges]
                arrives_at = max(arrivals, default=0)
                if len(edges) > 1:
                    for edge, arrival in zip(edges, arrivals, strict=True):
                        self.__m_target[edge] = min(self.__m_max_delay, arrives_at - arrival)
                leaves_at[node_id] = arrives_at + PathDelayAligner.c_EffectiveLatency(node)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_align(self, edge: GraphEdge, source: np.ndarray, out: np.ndarray) -> bool:
        """Write source, delayed as this cable needs it, into out (same length)."""
        try:
            lines = self.__m_lines.get(edge)
            count = int(source.shape[0])
            if lines is None:
                np.copyto(out[:count], source, casting="unsafe")
                return True
            before = self.__m_active.get(edge, 0)
            target = self.__m_target.get(edge, 0)
            lines[0].m_write_and_read(source, out[:count], target)
            self.__m_fading = ScratchBuffer.s_Ensure(self.__m_fading, count)
            faded_out = self.__m_fading[:count]
            lines[1].m_write_and_read(source, faded_out, before)
            if before != target:
                if self.__m_ramp.shape[0] != count:
                    self.__m_ramp = np.linspace(0.0, 1.0, count, dtype=np.float32)
                np.subtract(out[:count], faded_out, out=out[:count])
                np.multiply(out[:count], self.__m_ramp, out=out[:count])
                np.add(out[:count], faded_out, out=out[:count])
                self.__m_active[edge] = target
            return True
        except Exception as exc:
            raise RuntimeError("PathDelayAligner.m_align failed") from exc
        finally:
            pass

    def m_get_delay_samples(self, edge: GraphEdge) -> int:
        """Return the delay currently applied to a cable (0 when it does not merge)."""
        try:
            return self.__m_target.get(edge, 0) if edge in self.__m_lines else 0
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the audio held in the delay lines."""
        try:
            for lines in self.__m_lines.values():
                lines[0].m_reset()
                lines[1].m_reset()
            return True
        except Exception:
            return False
        finally:
            pass
