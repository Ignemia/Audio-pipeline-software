"""The short processor test: DPDFNet-2 on the processor, closed again in every case."""

import pytest

from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseSpeedCheck, DenoiseYardstick
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestDenoiseYardstick:
    """A slow computer is a result; a model that is missing or fails is an error."""

    @pytest.mark.parametrize("p95_ms", [2.1, 25.0])
    def test_the_time_of_the_small_model_is_the_result(
        self, monkeypatch: pytest.MonkeyPatch, p95_ms: float
    ) -> None:
        """Also far above the limit that the real model has to keep."""
        try:
            monkeypatch.setattr(DenoiseSpeedCheck, "m_measure", lambda *_: p95_ms)
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine)
            speed = DenoiseYardstick(factory).m_measure().m_get_data()
            assert speed is not None
            assert (speed.m_model, speed.m_device, speed.m_p95_ms) == ("dpdfnet2", "cpu", p95_ms)
            assert factory.m_created == [DenoiseEngineId.DPDFNET_2] and factory.m_places == ["cpu"]
            assert engine.m_starts == 1 and not engine.m_alive
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_model_is_an_error(self) -> None:
        """The reason of the factory comes through."""
        try:
            measured = DenoiseYardstick(FakeDenoiseEngineFactory(None)).m_measure()
            assert measured.m_is_err() and measured.m_get_message() == "no model installed"
        except Exception:
            raise
        finally:
            pass

    def test_a_failing_model_is_an_error_and_closed(self) -> None:
        """Infinite is no speed of the computer."""
        try:
            engine = FakeDenoiseEngine()
            engine.m_late = True
            factory = FakeDenoiseEngineFactory(engine)
            measured = DenoiseYardstick(factory, DenoiseSpeedCheck(is_paced=False)).m_measure()
            assert measured.m_is_err() and measured.m_get_message()
            assert not engine.m_alive
        except Exception:
            raise
        finally:
            pass
