"""Single decision point for whether WASAPI loopback should run and on which endpoint."""

from src.audio.loopback import WasapiLoopbackConstants
from src.dsp_core import AudioNode, ILoopbackConsumer


class LoopbackTarget:
    """Resolved loopback endpoint and run flag."""

    def __init__(self, device: str, should_run: bool) -> None:
        self.device: str = device
        self.should_run: bool = should_run


class LoopbackTargetResolver:
    """Maps a loopback-consuming node plus an 'in use' flag to a loopback target."""

    @classmethod
    def resolve(cls, node: AudioNode | None, in_use: bool) -> LoopbackTarget:
        """Return the target; non-consumers yield the idle default, consumers keep their own
        endpoint.
        """
        if node is None or not isinstance(node, ILoopbackConsumer):
            return LoopbackTarget(WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID, False)
        return LoopbackTarget(
            node.m_get_reference_device(), (in_use and node.m_is_loopback_required())
        )
