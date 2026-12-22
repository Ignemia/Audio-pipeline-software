"""Startup checks: a slow model gives way to the next one, never in the middle of a session."""

import time

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise import DenoiseEngineChoice, DenoiseEngineId, DenoiseSpeedCheck
from tests.support.denoise_harness import DenoiseHarness as H
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory as Factory


class TestDenoiseSpeedCheck:
    """Times are scripted; nothing real is measured."""

    def test_limits(self) -> None:
        """5 ms of 10 ms, 8 ms when nothing lighter is left, twice that for 20 ms blocks."""
        try:
            fast = DenoiseSpeedCheck.s_IsFastEnough
            assert fast(4.9, False) and not fast(5.1, False)
            assert fast(7.9, True) and not fast(8.1, True)
            assert fast(9.9, False, 20.0) and not fast(float("inf"), True)
        except Exception:
            raise
        finally:
            pass

    def test_failing_engine_is_never_fast(self) -> None:
        """Dropped blocks count as "not usable", however quick they are."""
        try:
            engine = FakeDenoiseEngine()
            assert engine.m_start().m_is_ok()
            assert np.isfinite(DenoiseSpeedCheck(is_paced=False).m_measure(engine))
            engine.m_alive = False
            assert DenoiseSpeedCheck(is_paced=False).m_measure(engine) == float("inf")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("model", ["auto", "dpdfnet8"])
    def test_slow_model_gives_way(self, model: str) -> None:
        """T-16004-01: at 6 ms Automatic moves on; a model picked by hand is kept."""
        try:
            factory = Factory(FakeDenoiseEngine())
            choices = tuple(
                DenoiseEngineChoice(engine, Factory.PROCESSOR)
                for engine in (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_2)
            )
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(factory, "m_plan", lambda *_: ServiceResult.s_Ok(choices))
                patch.setattr(DenoiseSpeedCheck, "m_measure", lambda *_: 6.0)
                node = H.s_Make(factory, {"model": model})
            status = node.m_get_denoise_status()
            if model == "auto":
                assert status["engine"] == "dpdfnet2" and "DPDFNet-8" in str(status["message"])
            else:
                assert status["engine"] == "dpdfnet8" and status["message"] == ""
        except Exception:
            raise
        finally:
            pass

    def test_paced_check_takes_as_long_as_the_audio(self) -> None:
        """Pauses between blocks let power saving show up in the times."""
        try:
            engine = FakeDenoiseEngine()
            assert engine.m_start().m_is_ok()
            began = time.perf_counter()
            assert DenoiseSpeedCheck().m_measure(engine) < 10.0
            assert time.perf_counter() - began >= 0.9
        except Exception:
            raise
        finally:
            pass
