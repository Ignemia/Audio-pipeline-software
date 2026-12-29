"""One model per session: chosen at startup, kept when late, changed only by a restart."""

import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineChoice,
    DenoiseEngineId,
    DenoiseEngineLoader,
    DenoiseHealth,
    DenoiseInferenceWorker,
    DenoiseNode,
    DenoiseParamKeys,
    DenoisePriorityController,
    DenoiseSpeedCheck,
)
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestDenoiseFixedModel:
    """No automatic switching (user decision, 2026-12-22)."""

    def test_gpu_priority_follows_the_model(self) -> None:
        """Automatic: on for the two demanding models only; on and off always win."""
        try:
            resolve = DenoisePriorityController.s_IsPriorityOn
            engines = ("inworld", "fastenhancer_m", "fastenhancer_s")
            assert [resolve("auto", engine) for engine in engines] == [
                True,
                True,
                False,
            ]
            assert resolve("on", "fastenhancer_s") and not resolve("off", "inworld")
        except Exception:
            raise
        finally:
            pass

    def test_engine_chosen_once_at_start(self) -> None:
        """The factory is asked once, and the status names the engine that runs."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(), DenoiseEngineId.DPDFNET_2)
            node = DenoiseHarness.s_Make(factory)
            DenoiseHarness.s_Run(node, DenoiseHarness.s_Tone(1.0), 512)
            assert factory.m_planned == ["auto@auto"]
            assert factory.m_created == [DenoiseEngineId.DPDFNET_2]
            assert node.m_get_denoise_status().m_engine == "dpdfnet2"
        except Exception:
            raise
        finally:
            pass

    def test_loading_lasts_until_the_node_is_ready(self) -> None:
        """No "keeps failing" between the loaded model and the first clean block."""
        try:
            worker = DenoiseInferenceWorker()
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
            loader = DenoiseEngineLoader(
                factory, factory, worker, DenoiseSpeedCheck(is_paced=False)
            )
            seen: list[DenoiseHealth] = []

            def on_loaded() -> bool:
                """Look at the state while the node gets ready."""
                seen.append(loader.m_get_idle_health())
                return True

            assert loader.m_load("auto", "auto", 48000, on_loaded).m_is_ok()
            assert seen == [DenoiseHealth.WARMING_UP] and not loader.m_is_loading()
        except Exception:
            raise
        finally:
            pass

    def test_an_engine_that_cannot_be_switched_in_is_an_error(self) -> None:
        """The model does not count as loaded, and the reason is kept for the panel."""
        try:
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine)
            loader = DenoiseEngineLoader(
                factory, factory, DenoiseInferenceWorker(), DenoiseSpeedCheck(is_paced=False)
            )
            result = loader.m_load("auto", "auto", 48000, lambda: False)
            assert result.m_is_err() and loader.m_get_choice() is None
            assert loader.m_get_message() == result.m_get_message()
            assert loader.m_get_idle_health() == DenoiseHealth.FAULT
            assert loader.m_forget_failure()  # a new attempt is possible
        except Exception:
            raise
        finally:
            pass

    def test_a_reset_to_automatic_allows_another_load(self) -> None:
        """The chosen model failed; back at the defaults, the app tries again without a restart."""
        try:
            engine = FakeDenoiseEngine()
            engine.m_can_start = False
            parts = DenoiseHarness.s_Parts(FakeDenoiseEngineFactory(engine))
            node = DenoiseNode(**parts)
            assert node.m_set_parameter(DenoiseParamKeys.MODEL, "dpdfnet2").m_is_ok()
            assert node.m_load_engine().m_is_err()
            assert node.m_get_denoise_status().m_health == DenoiseHealth.FAULT.value
            assert node.m_clear_parameters()
            assert node.m_set_parameter(DenoiseParamKeys.MODEL, "auto").m_is_ok()
            assert node.m_get_denoise_status().m_health == DenoiseHealth.OFF.value
        except Exception:
            raise
        finally:
            pass

    def test_a_worker_that_does_not_start_fails_the_load(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The node is not ready without its thread, and says so."""
        refused = ServiceResult.s_Err("no thread", StatusCode.ERROR, False)
        monkeypatch.setattr(DenoiseInferenceWorker, "m_start", lambda _: refused)
        parts = DenoiseHarness.s_Parts(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
        node = DenoiseNode(**parts)
        try:
            assert node.m_start_async_worker().m_is_ok()  # nothing to run yet
            loaded = node.m_load_engine()
            assert loaded.m_is_err() and node.m_get_engine_id() is None
            assert node.m_get_latency_samples() == 0
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_no_switch_when_late(self) -> None:
        """Ten seconds of trouble change the health, never the engine."""
        try:
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine)
            node = DenoiseHarness.s_Make(factory)
            tone = DenoiseHarness.s_Tone(1.0)
            DenoiseHarness.s_Run(node, tone, 480)
            assert node.m_get_denoise_status().m_health == DenoiseHealth.RUNNING.value
            engine.m_late = True
            for _ in range(10):
                DenoiseHarness.s_Run(node, tone, 480)
            status = node.m_get_denoise_status()
            assert status.m_health == DenoiseHealth.DRY.value and status.m_engine == "dpdfnet8"
            assert status.m_late_percent > 90.0
            engine.m_late = False
            for _ in range(3):
                DenoiseHarness.s_Run(node, tone, 480)
            status = node.m_get_denoise_status()
            assert (
                status.m_health == DenoiseHealth.RUNNING.value and status.m_engine == "dpdfnet8"
            )
            assert len(factory.m_created) == 1 and engine.m_starts == 1
        except Exception:
            raise
        finally:
            pass

    def test_model_change_restarts_app(self) -> None:
        """Another model or device asks for a restart; the running engine stays."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
            node = DenoiseHarness.s_Make(factory)
            assert node.m_is_restart_required() is False
            for key, other in (
                (DenoiseParamKeys.MODEL, "dpdfnet2"),
                (DenoiseParamKeys.DEVICE, "gpu-other-0"),
            ):
                assert node.m_set_parameter(key, other).m_is_ok()
                assert node.m_is_restart_required() is True
                DenoiseHarness.s_Run(node, DenoiseHarness.s_Tone(0.2), 480)
                assert node.m_get_denoise_status().m_engine == "dpdfnet8"
                assert node.m_set_parameter(key, "auto").m_is_ok()
                assert node.m_is_restart_required() is False
            for key, value in (
                (DenoiseParamKeys.LIMIT, 12.0),
                (DenoiseParamKeys.FAIL_POLICY, "mute"),
                (DenoiseParamKeys.GPU_PRIORITY, "off"),
            ):
                assert node.m_set_parameter(key, value).m_is_ok()
                assert node.m_is_restart_required() is False
            assert len(factory.m_created) == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("starts", [True, False])
    def test_a_download_of_the_asked_model_restarts_the_app(
        self, monkeypatch: pytest.MonkeyPatch, starts: bool
    ) -> None:
        """A substitute gives way once the chosen model is here, unless that was refused before."""
        try:
            processor = FakeDenoiseEngineFactory.PROCESSOR
            small, large = (
                DenoiseEngineChoice(engine, processor)
                for engine in (DenoiseEngineId.DPDFNET_2, DenoiseEngineId.DPDFNET_8)
            )
            choices = [small] if starts else [large, small]
            engine, broken = FakeDenoiseEngine(), FakeDenoiseEngine()
            broken.m_can_start = False
            factory = FakeDenoiseEngineFactory(engine)
            monkeypatch.setattr(factory, "m_plan", lambda *_: ServiceResult.s_Ok(tuple(choices)))
            monkeypatch.setattr(
                factory,
                "m_create",
                lambda choice: ServiceResult.s_Ok(broken if choice is large else engine),
            )
            node = DenoiseHarness.s_Make(factory, {DenoiseParamKeys.MODEL: "dpdfnet8"})
            assert node.m_get_denoise_status().m_engine == "dpdfnet2"
            assert node.m_is_restart_required() is False
            choices[:] = [large, small]  # downloaded
            assert node.m_is_restart_required() is starts
        except Exception:
            raise
        finally:
            pass

    def test_choosing_what_already_runs_needs_no_restart(self) -> None:
        """Automatic running DPDFNet-8, then DPDFNet-8 picked by hand: nothing changes."""
        try:
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            assert node.m_set_parameter(DenoiseParamKeys.MODEL, "dpdfnet8").m_is_ok()
            assert node.m_is_restart_required() is False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("processor_works", [True, False])
    def test_a_garbled_npu_is_closed_and_the_next_choice_tried(
        self, monkeypatch: pytest.MonkeyPatch, processor_works: bool
    ) -> None:
        """Half the level on the NPU: the processor carries the voice, or a reason is given."""
        try:
            npu = InferenceDeviceInfo(InferenceDevice.NPU, "npu", "NPU")
            processor = InferenceDeviceInfo.s_Processor()
            built: list[FakeDenoiseEngine] = []
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
            choices = tuple(
                DenoiseEngineChoice(DenoiseEngineId.FASTENHANCER_M, place)
                for place in (npu, processor)
            )

            def create(choice: DenoiseEngineChoice) -> ServiceResult[FakeDenoiseEngine]:
                """The NPU halves the level; the processor is right, when it starts at all."""
                try:
                    is_npu = choice.m_device.m_kind == InferenceDevice.NPU
                    engine = FakeDenoiseEngine(gain=0.5 if is_npu else 1.0)
                    # Built in order: the NPU engine, its reference, then the processor's turn.
                    engine.m_can_start = processor_works or len(built) < 2
                    built.append(engine)
                    return ServiceResult.s_Ok(engine, "")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(factory, "m_create", create)
            monkeypatch.setattr(factory, "m_plan", lambda *_: ServiceResult.s_Ok(choices, ""))
            loader = DenoiseEngineLoader(
                factory, factory, DenoiseInferenceWorker(), DenoiseSpeedCheck(is_paced=False)
            )
            result = loader.m_load("auto", "auto", 48000)
            assert result.m_is_ok() == processor_works
            tried, reference, used = built
            assert not tried.m_alive and not reference.m_alive
            if processor_works:
                assert loader.m_get_choice() == choices[1] and used.m_alive
                assert DenoiseConstants.MSG_WRONG_OUTPUT in result.m_get_message()
            else:
                assert loader.m_get_choice() is None
                assert result.m_get_message().startswith(DenoiseConstants.MSG_STAYS_OFF)
                assert "scripted start failure" in result.m_get_message()
        except Exception:
            raise
        finally:
            pass
