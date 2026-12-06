"""Maps a loopback-consuming node plus an active flag onto a LoopbackTarget."""

from src.audio.loopback_target import LoopbackTarget
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import AudioNode, ILoopbackConsumer


class LoopbackTargetResolver:
    """Maps a loopback-consuming node plus an 'in use' flag to a loopback target."""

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
