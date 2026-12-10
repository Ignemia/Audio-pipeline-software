"""Execution chain helpers scoped to AudioPipelineService."""

import numpy as np

from src.dsp_core import AudioNode, IAudioTapSink, IReferenceAwareNode
from src.dsp_math import LevelMeter


def Pipeline_Inject_Reference(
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
    except Exception:
        return False
    finally:
        pass


def Pipeline_Evaluate_Chain(
    raw_input: np.ndarray,
    nodes: tuple[AudioNode, ...],
    tap: IAudioTapSink | None = None,
) -> np.ndarray:
    """Run an ordered tuple of AudioNodes sequentially, record dBFS, offer outputs to a tap."""
    try:
        signal = raw_input
        for node in nodes:
            signal = node.m_process(signal)
            node.m_get_telemetry().m_update_levels(
                peak_dbfs=LevelMeter.s_PeakDbfs(signal),
                rms_dbfs=LevelMeter.s_RmsDbfs(signal),
            )
            if tap is not None:
                tap.m_offer(node.m_get_node_id(), signal)
        return signal
    except Exception as exc:
        raise RuntimeError("Pipeline_Evaluate_Chain failed") from exc
    finally:
        pass

