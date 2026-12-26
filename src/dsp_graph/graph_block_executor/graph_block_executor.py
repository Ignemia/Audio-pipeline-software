"""Runs a branching audio graph: every node gets exactly what its cables bring."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    IAudioTapSink,
    IMultiOutputNode,
    IUpstreamGateAware,
    OutputPortRole,
)
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.graph_block_executor.utils import Executor_Used_Ports
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.path_delay_aligner import PathDelayAligner
from src.dsp_math import LevelMeter, ScratchBuffer


class GraphBlockExecutor:
    """Evaluates forks, merges and optional output ports of a compiled plan, block by block."""

    def __init__(self) -> None:
        """Start without a plan."""
        try:
            self.__m_aligner: PathDelayAligner = PathDelayAligner()
            self.__m_inputs: dict[str, tuple[GraphEdge, ...]] = {}
            self.__m_outputs: dict[tuple[str, OutputPortRole], np.ndarray] = {}
            self.__m_mixes: dict[str, np.ndarray] = {}
            self.__m_aligned: np.ndarray = np.zeros(0, dtype=np.float32)
            self.__m_silence: np.ndarray = np.zeros(0, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GraphBlockExecutor") from exc
        finally:
            pass

    def m_prepare(self, plan: CompiledExecutionPlan, sample_rate: int, block_size: int) -> bool:
        """Size buffers and tell nodes which ports have cables; once per plan or rate change."""
        try:
            nodes = plan.m_get_ordered_nodes()
            for node in nodes:
                if isinstance(node, IMultiOutputNode):
                    node.m_set_active_ports(Executor_Used_Ports(plan, node.m_get_node_id()))
            self.__m_outputs = {}
            self.__m_inputs = {}
            self.__m_mixes = {}
            if plan.m_is_serial():
                return True
            for node in nodes:
                if isinstance(node, IUpstreamGateAware):
                    # Only plain chains report the gate before a node; forget what they said last.
                    node.m_set_upstream_gate(False, False, 0)
            for node_id in plan.m_get_ordered_ids():
                edges = PathDelayAligner.c_MainEdges(plan, node_id)
                self.__m_inputs[node_id] = edges
                if len(edges) > 1:
                    self.__m_mixes[node_id] = np.zeros(block_size, dtype=np.float32)
            self.__m_aligned = np.zeros(block_size, dtype=np.float32)
            self.__m_silence = np.zeros(block_size, dtype=np.float32)
            return self.__m_aligner.m_configure(plan, sample_rate)
        except Exception as exc:
            raise RuntimeError("GraphBlockExecutor preparation failed") from exc
        finally:
            pass

    def m_run(
        self,
        raw_input: np.ndarray,
        plan: CompiledExecutionPlan,
        tap: IAudioTapSink | None = None,
    ) -> np.ndarray:
        """Process one block and return the output node's stream."""
        try:
            count = int(raw_input.shape[0])
            self.__m_aligner.m_update_delays()
            result = raw_input
            for node in plan.m_get_ordered_nodes():
                node_id = node.m_get_node_id()
                if node_id == GraphConstants.INPUT_NODE_ID:
                    source = raw_input
                else:
                    source = self.__m_collect_input(node_id, count)
                result = self.__m_run_node(node, node_id, source, tap)
            return self.__m_outputs.get(
                (GraphConstants.OUTPUT_NODE_ID, OutputPortRole.MAIN), result
            )
        except Exception as exc:
            raise RuntimeError("GraphBlockExecutor.m_run failed") from exc
        finally:
            pass

    def __m_run_node(
        self, node: AudioNode, node_id: str, source: np.ndarray, tap: IAudioTapSink | None
    ) -> np.ndarray:
        """Run one node, meter it, and remember the streams of its connected ports."""
        try:
            signal = node.m_process(source)
            node.m_get_telemetry().m_update_levels(
                peak_dbfs=LevelMeter.s_PeakDbfs(signal),
                rms_dbfs=LevelMeter.s_RmsDbfs(signal),
            )
            self.__m_outputs[(node_id, OutputPortRole.MAIN)] = signal
            if isinstance(node, IMultiOutputNode):
                count = int(signal.shape[0])
                for port in node.m_get_extra_output_ports():
                    self.__m_outputs[(node_id, port)] = node.m_get_port_buffer(port, count)
            if tap is not None:
                tap.m_offer(node_id, signal)
            return signal
        except Exception:
            raise
        finally:
            pass

    def __m_collect_input(self, node_id: str, count: int) -> np.ndarray:
        """Return a node's main input: silence, one stream as it is, or the aligned sum."""
        try:
            edges = self.__m_inputs.get(node_id, ())
            if not edges:
                self.__m_silence = ScratchBuffer.s_Ensure(self.__m_silence, count)
                return self.__m_silence[:count]
            if len(edges) == 1:
                return self.__m_outputs[(edges[0].m_get_source_id(), edges[0].m_get_source_port())]
            mix = ScratchBuffer.s_Ensure(self.__m_mixes[node_id], count)
            self.__m_mixes[node_id] = mix
            self.__m_aligned = ScratchBuffer.s_Ensure(self.__m_aligned, count)
            total = mix[:count]
            total.fill(0.0)
            for edge in edges:
                source = self.__m_outputs[(edge.m_get_source_id(), edge.m_get_source_port())]
                self.__m_aligner.m_align(edge, source, self.__m_aligned[:count])
                np.add(total, self.__m_aligned[:count], out=total)
            return total
        except Exception as exc:
            raise RuntimeError(f"Collecting the input of '{node_id}' failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget audio held for alignment (engine reset)."""
        try:
            return self.__m_aligner.m_reset()
        except Exception:
            return False
        finally:
            pass
