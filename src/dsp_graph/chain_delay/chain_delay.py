"""How many samples the nodes of a chain hold the sound back."""

from src.dsp_core import AudioNode, ILatencyReportingNode


class ChainDelay:
    """Counts only what delays the sound now; allocates nothing, so the audio thread may ask."""

    @staticmethod
    def s_GetNodeSamples(node: AudioNode) -> int:
        """Return a node's delay; 0 while it is off or was switched off after a fault."""
        try:
            if not isinstance(node, ILatencyReportingNode) or not node.m_is_enabled():
                return 0
            if node.m_get_fault_state().m_is_tripped() and not node.m_keeps_delay_when_tripped():
                return 0
            return node.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError("Node delay unavailable") from exc
        finally:
            pass

    @staticmethod
    def s_GetSamples(nodes: tuple[AudioNode, ...]) -> int:
        """Return the delay from the input of the first node to the output of the last."""
        try:
            samples = 0
            for node in nodes:
                samples += ChainDelay.s_GetNodeSamples(node)
            return samples
        except Exception:
            raise
        finally:
            pass
