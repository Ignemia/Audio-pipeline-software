"""Callable AudioNode factory for OfflineBlockRenderer unit tests."""

from src.dsp_core import AudioNode
from tests.support.sample_audio_constants import SampleAudioConstants


class UnitFactory:
    """Callable node factories for renderer tests."""

    def __init__(self, node_class: type) -> None:
        """Store target AudioNode subclass."""
        try:
            self.__m_node_class: type = node_class
        except Exception:
            raise
        finally:
            pass

    def __call__(self) -> AudioNode:
        """Instantiate node with probe id/name at SampleAudioConstants.RATE."""
        try:
            return self.__m_node_class(
                node_id="probe", name="probe", sample_rate=SampleAudioConstants.RATE
            )
        except Exception:
            raise
        finally:
            pass
