"""A part that refuses a sample rate or a setting is reported to the caller."""

from collections.abc import Callable
from typing import Any

import pytest

from src.dsp_core import AudioNode, NodeConfigMode, StatusCode
from src.dsp_math import DcBlockerFilter
from src.dsp_nodes.compressor import CompressorBallisticsSmoother, CompressorNode
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_output_controls import CeilingCap, SafetyLimiter


class TestRefusedNodeSettings:
    """The answer is an error, so the caller can go back to the old settings."""

    RATE: int = 44100

    @pytest.mark.parametrize(
        ("node_class", "part"),
        [
            (CompressorNode, CompressorBallisticsSmoother),
            (PeakLimiterNode, SafetyLimiter),
            (MicInputNode, DcBlockerFilter),
            (VirtualOutputNode, CeilingCap),
        ],
    )
    def test_a_refused_sample_rate_is_an_error(
        self, monkeypatch: pytest.MonkeyPatch, node_class: Callable[[], AudioNode], part: type
    ) -> None:
        """One part that keeps the old rate is enough."""
        try:
            node = node_class()
            monkeypatch.setattr(part, "m_configure", lambda *_args, **_kwargs: False)
            result = node.m_set_sample_rate(self.RATE)
            assert result.m_is_err()
            assert result.m_get_code() == StatusCode.ERROR
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_compressor_value_leaves_the_old_one(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The shown value and the value in use stay the same as before."""
        try:
            node = CompressorNode()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            before = node.m_get_all_parameters()
            original = CompressorBallisticsSmoother.m_configure
            used: list[float] = []

            def configure(part: CompressorBallisticsSmoother, **settings: Any) -> bool:
                """Refuse an attack of 33 ms only."""
                try:
                    used.append(settings["attack_ms"])
                    return settings["attack_ms"] != 33.0 and original(part, **settings)
                finally:
                    pass

            monkeypatch.setattr(CompressorBallisticsSmoother, "m_configure", configure)
            assert node.m_set_parameter(CompressorParamKeys.ATTACK, 33.0).m_is_err()
            assert used[-1] == before[CompressorParamKeys.ATTACK]
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_compressor_mode_is_reported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A mode whose settings were not taken over is not a success."""
        try:
            node = CompressorNode()
            monkeypatch.setattr(
                CompressorBallisticsSmoother, "m_configure", lambda *_args, **_kwargs: False
            )
            assert not node.m_set_config_mode(NodeConfigMode.ADVANCED)
        except Exception:
            raise
        finally:
            pass
