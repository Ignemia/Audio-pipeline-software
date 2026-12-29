"""Sample rate helper scoped to AudioPipelineService."""

from src.dsp_core import AudioNode, DspLog
from src.dsp_graph.graph_constants import GraphConstants


def Pipeline_Set_Node_Rate(node: AudioNode, sample_rate: int) -> bool:
    """Control thread: give the node a new rate; a refusal is logged with its reason."""
    try:
        result = node.m_set_sample_rate(sample_rate)
        if result.m_is_ok():
            return True
        DspLog.s_Warning(
            GraphConstants.MSG_RATE_REFUSED, node.m_get_node_id(), reason=result.m_get_message()
        )
        return False
    except Exception as exc:
        DspLog.s_Error(GraphConstants.MSG_RATE_REFUSED, node.m_get_node_id(), exc=exc)
        return False
    finally:
        pass
