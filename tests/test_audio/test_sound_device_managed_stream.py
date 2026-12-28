"""The delay PortAudio reports for a real stream reaches the app in milliseconds."""

from types import SimpleNamespace

import pytest

from src.audio import SoundDeviceManagedStream


class TestSoundDeviceManagedStream:
    """PortAudio reports seconds."""

    @pytest.mark.parametrize(
        ("stream", "expected_ms"),
        [
            (SimpleNamespace(latency=0.012), 12.0),
            (SimpleNamespace(latency=-0.5), 0.0),
            (SimpleNamespace(latency=float("inf")), 0.0),
            (SimpleNamespace(latency=float("-inf")), 0.0),
            (SimpleNamespace(latency=float("nan")), 0.0),
            (SimpleNamespace(), 0.0),
        ],
    )
    def test_latency_is_given_in_milliseconds(self, stream: object, expected_ms: float) -> None:
        """A missing or negative value counts as no delay."""
        try:
            assert SoundDeviceManagedStream(stream).m_get_latency_ms() == pytest.approx(expected_ms)
        except Exception:
            raise
        finally:
            pass
