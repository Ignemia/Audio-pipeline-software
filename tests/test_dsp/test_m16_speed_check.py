"""Startup checks: a slow model gives way to the next one, never in the middle of a session."""

import time
from functools import partial

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineChoice,
    DenoiseEngineId,
    DenoiseNode,
    DenoiseParamKeys,
    DenoiseSpeedCheck,
)
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory as Factory


class TestDenoiseSpeedCheck:
    """Times are scripted; nothing real is measured."""

    def test_limits(self) -> None:
        """The whole 10 ms of a block, for every model."""
        try:
            fast = partial(DenoiseSpeedCheck.s_IsFastEnough, budget=DenoiseSpeedBudget())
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
            measure = DenoiseSpeedCheck(is_paced=False).m_measure
            assert np.isfinite(measure(engine, DenoiseSpeedBudget()))
            engine.m_alive = False
            assert measure(engine, DenoiseSpeedBudget()) == float("inf")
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
                budget = DenoiseSpeedBudget()
                p95_ms = DenoiseSpeedCheck(is_paced=False).m_measure(engine, budget)
            assert DenoiseSpeedCheck.s_IsFastEnough(p95_ms, budget) is is_usable
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("block", "stability_ms", "hop_costs_ms", "is_usable"),
        [
            (256, 0.0, (8.0, 8.0), True),  # one hop at a time: 10 ms each
            (1024, 0.0, (8.0, 8.0), False),  # three hops in a block of 21.3 ms: 24 ms
            (1024, 0.0, (7.0, 7.0), True),
            (1024, 20.0, (8.0, 8.0), True),  # the stability buffer leaves 41.3 ms
            (1024, 20.0, (10.5, 10.5), False),  # never more than the length of the sound
            (1024, 0.0, (0.0, 10.0), True),  # hops in pairs: two of three can be the slow kind
            (1024, 0.0, (0.0, 12.0), False),
        ],
    )
    def test_all_hops_of_a_block_count(
        self,
        block: int,
        stability_ms: float,
        hop_costs_ms: tuple[float, float],
        is_usable: bool,
    ) -> None:
        """KD-073: a block of 1024 samples can bring three hops, due before the next block."""
        try:
            engine = FakeDenoiseEngine()
            assert engine.m_start().m_is_ok()
            process_hop = engine.m_process_hop
            now_ms = 0.0
            hops = 0

            def run_hop(hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
                """Let the scripted clock advance by what this hop costs."""
                nonlocal now_ms, hops
                now_ms += hop_costs_ms[hops % 2]
                hops += 1
                return process_hop(hop_in, hop_out)

            budget = DenoiseSpeedBudget.s_ForBlock(block, 48000, stability_ms)
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(engine, "m_process_hop", run_hop)
                patch.setattr(time, "perf_counter", lambda: now_ms / 1000.0)
                p95_ms = DenoiseSpeedCheck(is_paced=False).m_measure(engine, budget)
            assert DenoiseSpeedCheck.s_IsFastEnough(p95_ms, budget) is is_usable, (p95_ms, budget)
        except Exception:
            raise
        finally:
            pass

    def test_the_running_block_size_reaches_the_check(self) -> None:
        """The first block asks for the engine and says how large blocks are."""
        node = DenoiseNode(**DenoiseHarness.s_Parts(Factory(FakeDenoiseEngine())))
        budgets: list[DenoiseSpeedBudget] = []
        try:
            assert node.m_set_parameter(DenoiseParamKeys.STABILITY_MS, 0.0).m_is_ok()
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(
                    DenoiseSpeedCheck,
                    "m_measure",
                    lambda _self, _engine, budget: budgets.append(budget) or 1.0,
                )
                assert node.m_start_async_worker().m_is_ok()
                node.m_process(np.zeros(1024, dtype=np.float32))
                assert node.m_stop_async_worker().m_is_ok()  # a requested load is finished first
            assert budgets == [DenoiseSpeedBudget.s_ForBlock(1024, 48000, 0.0)]
            assert budgets[0].m_hops == 3
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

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
            status = node.m_get_denoise_status()
            assert status.m_engine == "dpdfnet2" and "DPDFNet-8" in str(status.m_message)
        except Exception:
            raise
        finally:
            pass

    def test_the_measured_times_are_kept_also_of_refused_models(self) -> None:
        """The hardware rating reads them from the status; a failed model has no time."""
        try:
            factory = Factory(FakeDenoiseEngine())
            choices = tuple(
                DenoiseEngineChoice(engine, Factory.PROCESSOR)
                for engine in (
                    DenoiseEngineId.FASTENHANCER_S,
                    DenoiseEngineId.DPDFNET_8,
                    DenoiseEngineId.DPDFNET_2,
                )
            )
            times = iter((float("inf"), 11.0, 4.0))
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(factory, "m_plan", lambda *_: ServiceResult.s_Ok(choices))
                patch.setattr(DenoiseSpeedCheck, "m_measure", lambda *_: next(times))
                node = DenoiseHarness.s_Make(factory)
            assert node.m_get_denoise_status().m_to_dict()["speed_results"] == [
                {"model": "fastenhancer_s", "device": "cpu", "p95_ms": None},
                {"model": "dpdfnet8", "device": "cpu", "p95_ms": 11.0},
                {"model": "dpdfnet2", "device": "cpu", "p95_ms": 4.0},
            ]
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
            assert np.isfinite(DenoiseSpeedCheck().m_measure(engine, DenoiseSpeedBudget()))
            assert time.perf_counter() - began >= 0.9
        except Exception:
            raise
        finally:
            pass
