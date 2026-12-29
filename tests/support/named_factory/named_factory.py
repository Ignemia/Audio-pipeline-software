"""Factory applying loaded node settings to a named PassthroughAudioNode."""

from src.dsp_cli import NodeSettings, NodeSettingsLoader
from src.dsp_core import AudioNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.sample_audio_constants import SampleAudioConstants


class NamedFactory:
    """Builds a PassthroughAudioNode with the given settings applied."""

    def __init__(self, settings: NodeSettings) -> None:
        """Keep the settings to apply."""
        try:
            self.__m_settings: NodeSettings = settings
        except Exception:
            raise
        finally:
            pass

    def __call__(self) -> AudioNode:
        """Create PassthroughAudioNode with the settings applied."""
        try:
            node = PassthroughAudioNode(
                node_id="probe", name="probe", sample_rate=SampleAudioConstants.RATE
            )
            NodeSettingsLoader.s_Apply(node, self.__m_settings)
            return node
        except Exception:
            raise
        finally:
            pass
