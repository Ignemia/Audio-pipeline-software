"""Unit tests for ConfiguredNodeFactory fresh-instance settings application."""

from src.dsp_cli import ConfiguredNodeFactory, NodeSettings
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.support import SampleAudioConstants


class TestConfiguredNodeFactory:
    """Factory applies settings to a fresh instance each call."""

    def test_fresh_instances_with_settings_applied(self) -> None:
        """Verify factory builds distinct configured instances per call."""
        try:
            settings = NodeSettings(True, NodeConfigMode.ADVANCED, {GateParamKeys.THRESH: -40.0})
            factory = ConfiguredNodeFactory(NoiseGateNode, SampleAudioConstants.RATE, settings)
            first, second = factory(), factory()
            assert first is not second
            assert first.m_get_all_parameters()[GateParamKeys.THRESH] == -40.0
            assert first.m_get_sample_rate() == SampleAudioConstants.RATE
        except Exception:
            raise
        finally:
            pass
