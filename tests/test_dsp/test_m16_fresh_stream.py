"""A start that gets no fresh stream or no shared memory is reported as failed."""

from unittest.mock import Mock

import pytest

from src.dsp_inference import HopChannelChild, HopChannelParent
from src.dsp_nodes.denoise import (
    DenoiseEngineChoice,
    DenoiseEngineId,
    DenoiseEngineQualifier,
)
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestFreshStream:
    """No model and no child process."""

    def test_warm_up_fails_without_a_fresh_stream(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The engine is closed and the start reports an error."""
        try:
            engine = FakeDenoiseEngine()
            assert engine.m_start().m_is_ok()
            monkeypatch.setattr(engine, "m_reset", Mock(return_value=False))
            assert engine.m_warm_up().m_is_err() and not engine.m_is_alive()
        except Exception:
            raise
        finally:
            pass

    def test_qualifier_refuses_without_a_fresh_stream(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A timed engine that cannot start over does not carry the voice."""
        try:
            engine = FakeDenoiseEngine()
            monkeypatch.setattr(engine, "m_reset", Mock(return_value=False))
            qualifier = DenoiseEngineQualifier(FakeDenoiseEngineFactory(engine))
            choice = DenoiseEngineChoice(
                DenoiseEngineId.DPDFNET_8, FakeDenoiseEngineFactory.PROCESSOR
            )
            assert qualifier.m_start(choice, is_timed=False).m_is_err()
            assert not engine.m_is_alive()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(not HopChannelParent.s_IsSupported(), reason="named events need Windows")
    def test_attach_fails_when_the_memory_does_not_fit(self) -> None:
        """A block that is too small for the hops is an error, not a silent success."""
        parent = HopChannelParent()
        child = HopChannelChild(100_000)
        try:
            name = str(parent.m_create().m_get_data())
            assert child.m_attach(name).m_is_err()
        except Exception:
            raise
        finally:
            child.m_close()
            parent.m_close()
