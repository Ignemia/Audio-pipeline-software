"""Startup checks: a slow model gives way to the next one, never in the middle of a session."""

import time

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineChoice,
    DenoiseEngineId,
    DenoiseSpeedCheck,
)
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory as Factory


class TestDenoiseSpeedCheck:
    """Times are scripted; nothing real is measured."""

    def test_limits(self) -> None:
        """The whole 10 ms of a block, for every model."""
        try:
            fast = DenoiseSpeedCheck.s_IsFastEnough
            assert fast(9.9) and not fast(10.1)
            assert not fast(float("inf"))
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

    @pytest.mark.parametrize(
        ("slow_hops", "is_usable"),
        [
            (DenoiseConstants.SPEED_CHECK_HOPS, True),
            (DenoiseConstants.SPEED_CHECK_HOPS * DenoiseConstants.SPEED_CHECK_ATTEMPTS, False),
        ],
    )
    def test_short_load_at_startup_does_not_refuse_a_model(
        self, slow_hops: int, is_usable: bool
    ) -> None:
        """A busy first second is measured again; a model that stays slow is still refused."""
        try:
            engine = FakeDenoiseEngine()
            assert engine.m_start().m_is_ok()
            process_hop = engine.m_process_hop
            now = 0.0
            hops = 0

            def run_hop(hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
                """Let the scripted clock advance by what this block costs."""
                nonlocal now, hops
                now += 0.02 if hops < slow_hops else 0.001
                hops += 1
                return process_hop(hop_in, hop_out)

            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(engine, "m_process_hop", run_hop)
                patch.setattr(time, "perf_counter", lambda: now)
                p95_ms = DenoiseSpeedCheck(is_paced=False).m_measure(engine)
            assert DenoiseSpeedCheck.s_IsFastEnough(p95_ms) is is_usable
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("model", ["auto", "dpdfnet8"])
    def test_slow_model_gives_way(self, model: str) -> None:
        """T-16004-01: above 10 ms the lighter model runs, also when the slow one was picked."""
        try:
            factory = Factory(FakeDenoiseEngine())
            choices = tuple(
                DenoiseEngineChoice(engine, Factory.PROCESSOR)
                for engine in (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_2)
            )
            times = iter((11.0, 4.0))
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(factory, "m_plan", lambda *_: ServiceResult.s_Ok(choices))
                patch.setattr(DenoiseSpeedCheck, "m_measure", lambda *_: next(times))
                node = DenoiseHarness.s_Make(factory, {"model": model})
            status = node.m_publish_denoise_status()
            assert status.m_engine == "dpdfnet2" and "DPDFNet-8" in str(status.m_message)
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
            assert np.isfinite(DenoiseSpeedCheck().m_measure(engine))
            assert time.perf_counter() - began >= 0.9
        except Exception:
            raise
        finally:
            pass
