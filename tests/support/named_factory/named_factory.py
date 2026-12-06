"""Adapter factory binding ConfiguredNodeFactory settings onto PassthroughAudioNode."""

from src.dsp_cli import ConfiguredNodeFactory, NodeSettingsLoader
from src.dsp_core import AudioNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.sample_audio_constants import SampleAudioConstants


class NamedFactory:
    """Adapts ConfiguredNodeFactory for PassthroughAudioNode."""

    def __init__(self, inner: ConfiguredNodeFactory) -> None:
        """Bind ConfiguredNodeFactory settings source."""
        try:
            self.__m_inner: ConfiguredNodeFactory = inner
        except Exception:
            raise
        finally:
            pass

    def __call__(self) -> AudioNode:
        """Create PassthroughAudioNode with inner factory settings applied."""
        try:
            node = PassthroughAudioNode(
                node_id="probe", name="probe", sample_rate=SampleAudioConstants.RATE
            )
            NodeSettingsLoader.s_Apply(node, self.__m_inner.m_get_settings())
            return node
        except Exception:
            raise
        finally:
            pass
