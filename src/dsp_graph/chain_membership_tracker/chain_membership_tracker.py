"""Tracks which nodes left or joined the voice chain."""

from src.dsp_core import DspLog, IVoiceActivitySource, VoiceActivityReason
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.graph_constants import GraphConstants


class ChainMembershipTracker:
    """Releases the key of a speech source that left and resumes a node that came back."""

    def __init__(self) -> None:
        """Start before the first plan: no node came back yet."""
        try:
            self.__m_followed_plan: CompiledExecutionPlan | None = None
            self.__m_wired_ids: frozenset[str] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChainMembershipTracker") from exc
        finally:
            pass

    def m_follow(self, plan: CompiledExecutionPlan) -> bool:
        """DSP thread, every block: after a topology change release and resume nodes once.

        A node that was out of the chain keeps old audio in its memory; one that comes back
        resumes like after a bypass (KD-024).
        """
        try:
            if plan is self.__m_followed_plan:
                return True
            wired = plan.m_get_ordered_ids() if plan.m_has_complete_path() else ()
            before = self.__m_wired_ids
            for node in plan.m_get_all_nodes():
                node_id = node.m_get_node_id()
                if isinstance(node, IVoiceActivitySource) and node_id not in wired:
                    node.m_release_vad(VoiceActivityReason.BYPASS)
                if before is not None and node_id in wired and node_id not in before:
                    node.m_resume_after_gap()
            self.__m_wired_ids = frozenset(wired)
            self.__m_followed_plan = plan
            return True
        except Exception as exc:  # tried again with the next block
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return False
        finally:
            pass
