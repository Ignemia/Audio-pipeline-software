"""Maps a loopback-consuming node plus an active flag onto a LoopbackTarget."""

from src.audio.loopback_target import LoopbackTarget
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import AudioNode, ILoopbackConsumer, NodeIds
from src.dsp_graph import AudioPipelineService


class LoopbackTargetResolver:
    """Maps a loopback-consuming node plus an 'in use' flag to a loopback target."""

    @staticmethod
    def s_ResolveForEcho(pipeline: AudioPipelineService) -> LoopbackTarget:
        """Return the speaker the echo canceller needs now: it is in use when wired or auditioned.

        A solo of an echo canceller without wires still needs its reference signal.
        """
        try:
            graph = pipeline.m_get_graph()
            used_ids = (
                *graph.m_get_active_plan().m_get_ordered_ids(),
                *pipeline.m_get_audition_selection().m_get_selected_ids(),
            )
            return LoopbackTargetResolver.s_Resolve(
                graph.m_get_node(NodeIds.AEC).m_get_data(), NodeIds.AEC in used_ids
            )
        except Exception as exc:
            raise RuntimeError(f"Speaker capture target unknown: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Resolve(node: AudioNode | None, in_use: bool) -> LoopbackTarget:
        """Return target; non-consumers yield idle default, consumers keep their endpoint."""
        try:
            if node is None or not isinstance(node, ILoopbackConsumer):
                return LoopbackTarget(
                    m_device=WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID,
                    m_should_run=False,
                )
            return LoopbackTarget(
                m_device=node.m_get_reference_device(),
                m_should_run=in_use and node.m_is_loopback_required(),
            )
        except Exception:
            return LoopbackTarget(
                m_device=WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID,
                m_should_run=False,
            )
        finally:
            pass
