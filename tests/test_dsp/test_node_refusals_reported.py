"""A gate or echo canceller that could not be set up says so instead of reporting success."""

import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import BypassCrossfader
from src.dsp_nodes.aec import EchoCancellationNode, PbfdafEchoCanceller
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode


class TestNodeRefusalsReported:
    """One part of a node refuses; the node's own answer must be a failure."""

    @pytest.mark.parametrize(
        "node_class", [EchoCancellationNode, NoiseGateNode, HighPassFilterNode]
    )
    def test_a_refused_bypass_fade_stops_the_constructor(
        self, monkeypatch: pytest.MonkeyPatch, node_class: type
    ) -> None:
        """Without the fade the bypass would click, so the node is not built."""
        try:
            monkeypatch.setattr(BypassCrossfader, "m_configure", lambda *_: False)
            with pytest.raises(RuntimeError):
                node_class()
        except Exception:
            raise
        finally:
            pass

    def test_echo_canceller_reports_a_refused_filter_set_up(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Sample rate and defaults answer with a failure when the filter refuses."""
        try:
            node = EchoCancellationNode()
            monkeypatch.setattr(PbfdafEchoCanceller, "m_configure", lambda *_: False)
            assert node.m_set_sample_rate(44100).m_is_err()
            assert node.m_clear_parameters() is False
        except Exception:
            raise
        finally:
            pass

    def test_gate_reports_a_refused_engine_set_up(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Sample rate, mode, defaults and calibration answer with a failure."""
        try:
            node = NoiseGateNode()
            monkeypatch.setattr(node.m_get_detector(), "m_configure", lambda **_: False)
            monkeypatch.setattr(node.m_get_floor_tracker(), "m_start_calibration", lambda _: False)
            assert node.m_set_sample_rate(44100).m_is_err()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED) is False
            assert node.m_clear_parameters() is False
            assert node.m_start_calibration(1000.0).m_is_err()
        except Exception:
            raise
        finally:
            pass
