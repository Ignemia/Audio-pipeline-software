"""Runs one block through an ordered chain of nodes."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspLog,
    IAudioTapSink,
    IGateStateSource,
    ILatencyReportingNode,
    IReferenceAwareNode,
    IUpstreamGateAware,
)
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_math import LevelMeter


class ChainExecutor:
    """Audio thread: the same steps for the master chain and the solo clones; keeps no state."""

    @staticmethod
    def s_Run(
        raw_input: np.ndarray,
        nodes: tuple[AudioNode, ...],
        tap: IAudioTapSink | None = None,
    ) -> np.ndarray:
        """Run an ordered tuple of AudioNodes sequentially, record dBFS, offer outputs to a tap."""
        try:
            signal = raw_input
            gate: AudioNode | None = None
            delay = 0
            for node in nodes:
                ChainExecutor.c_TellGateState(node, gate, delay)
                signal = node.m_process(signal)
                if isinstance(node, IGateStateSource):
                    gate, delay = node, 0
                elif gate is not None:
                    delay += ChainExecutor.c_GetNodeDelay(node)
                node.m_get_telemetry().m_update_levels(
                    peak_dbfs=LevelMeter.s_PeakDbfs(signal),
                    rms_dbfs=LevelMeter.s_BlockRmsDbfs(signal),
                )
                if tap is not None:
                    tap.m_offer(node.m_get_node_id(), signal)
            return signal
        except Exception as exc:
            raise RuntimeError("ChainExecutor.s_Run failed") from exc
        finally:
            pass

    @staticmethod
    def s_BindReference(
        nodes: tuple[AudioNode, ...],
        ref_buffer: np.ndarray | None,
        has_signal: bool,
        silence_buf: np.ndarray,
        block_len: int,
    ) -> bool:
        """Bind far-end reference buffer onto any IReferenceAwareNode cleanly."""
        bound: bool = False
        try:
            effective_ref = ref_buffer if ref_buffer is not None else silence_buf[:block_len]
            effective_sig = has_signal if ref_buffer is not None else False
            for node in nodes:
                if isinstance(node, IReferenceAwareNode):
                    node.m_set_reference_buffer(effective_ref, effective_sig)
                    bound = True
            return bound
        except Exception as exc:  # the node keeps an older reference
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return False
        finally:
            pass

    @staticmethod
    def c_TellGateState(node: AudioNode, gate: AudioNode | None, delay: int) -> bool:
        """Tell a node that can rest what the nearest gate before it did with this block."""
        try:
            if not isinstance(node, IUpstreamGateAware):
                return False
            if gate is None or not isinstance(gate, IGateStateSource):
                return node.m_set_upstream_gate(is_present=False, is_silent=False, delay_samples=0)
            return node.m_set_upstream_gate(gate.m_is_enabled(), gate.m_is_output_silent(), delay)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_GetNodeDelay(node: AudioNode) -> int:
        """Return a node's delay in samples; nodes without a delay do not report one."""
        try:
            if not isinstance(node, ILatencyReportingNode):
                return 0
            return node.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass
