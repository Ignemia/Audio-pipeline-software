"""One model per session: chosen at startup, kept when late, changed only by a restart."""

import pytest

from src.dsp_nodes.denoise import (
    DenoiseEngineId,
    DenoiseGpuTier,
    DenoiseHardwareAdvisor,
    DenoiseHealth,
    DenoiseParameterConfig,
)
from src.dsp_nodes.denoise import DenoiseParamKeys as P
from tests.support.denoise_harness import DenoiseHarness as H
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

BOTH = frozenset({"dpdfnet8", "dpdfnet2"})
SMALL = frozenset({"dpdfnet2"})
NOTHING: frozenset[str] = frozenset()


class TestDenoiseFixedModel:
    """No automatic switching (user decision, 2026-12-22)."""

    @pytest.mark.parametrize(
        ("tier", "requested", "inworld", "installed", "expected"),
        [
            (DenoiseGpuTier.HIGH_NVIDIA, "auto", True, BOTH, DenoiseEngineId.INWORLD),
            (DenoiseGpuTier.HIGH_NVIDIA, "auto", False, BOTH, DenoiseEngineId.DPDFNET_8),
            (DenoiseGpuTier.HIGH, "auto", False, BOTH, DenoiseEngineId.DPDFNET_8),
            (DenoiseGpuTier.HIGH, "auto", False, SMALL, DenoiseEngineId.DPDFNET_2),
            (DenoiseGpuTier.MEDIUM, "auto", False, BOTH, DenoiseEngineId.DPDFNET_8),
            (DenoiseGpuTier.ENTRY, "auto", False, BOTH, DenoiseEngineId.DPDFNET_2),
            (DenoiseGpuTier.ENTRY, "dpdfnet8", False, BOTH, DenoiseEngineId.DPDFNET_8),
            (DenoiseGpuTier.NONE, "auto", False, BOTH, DenoiseEngineId.DPDFNET_2_CPU),
            (DenoiseGpuTier.NONE, "dpdfnet8", False, BOTH, DenoiseEngineId.DPDFNET_2_CPU),
            (DenoiseGpuTier.HIGH_NVIDIA, "dpdfnet2", True, BOTH, DenoiseEngineId.DPDFNET_2),
            (DenoiseGpuTier.HIGH, "inworld", False, BOTH, DenoiseEngineId.DPDFNET_8),
            (DenoiseGpuTier.MEDIUM, "auto", False, NOTHING, None),
        ],
    )
    def test_pick_table(
        self,
        tier: DenoiseGpuTier,
        requested: str,
        inworld: bool,
        installed: frozenset[str],
        expected: DenoiseEngineId | None,
    ) -> None:
        """Every tier, manual choice and set of installed models gives one engine or none."""
        try:
            assert DenoiseHardwareAdvisor.s_Pick(tier, requested, inworld, installed) == expected
        except Exception:
            raise
        finally:
            pass

    def test_gpu_priority_follows_the_model(self) -> None:
        """Automatic: on for the two demanding models only; on and off always win."""
        try:
            resolve = DenoiseParameterConfig.s_IsPriorityOn
            assert [resolve("auto", e) for e in ("inworld", "dpdfnet8", "dpdfnet2")] == [
                True,
                True,
                False,
            ]
            assert resolve("on", "dpdfnet2") and not resolve("off", "inworld")
        except Exception:
            raise
        finally:
            pass

    def test_engine_chosen_once_at_start(self) -> None:
        """The factory is asked once, and the status names the engine that runs."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(), DenoiseEngineId.DPDFNET_2)
            node = H.s_Make(factory)
            H.s_Run(node, H.s_Tone(1.0), 512)
            assert factory.m_selected == ["auto@auto"]
            assert factory.m_created == [DenoiseEngineId.DPDFNET_2]
            assert node.m_get_denoise_status()["engine"] == "dpdfnet2"
        except Exception:
            raise
        finally:
            pass

    def test_no_switch_when_late(self) -> None:
        """Ten seconds of trouble change the health, never the engine."""
        try:
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine)
            node = H.s_Make(factory)
            tone = H.s_Tone(1.0)
            H.s_Run(node, tone, 480)
            assert node.m_get_denoise_status()["health"] == DenoiseHealth.RUNNING.value
            engine.m_late = True
            for _ in range(10):
                H.s_Run(node, tone, 480)
            status = node.m_get_denoise_status()
            assert status["health"] == DenoiseHealth.DRY.value and status["engine"] == "dpdfnet8"
            assert float(str(status["late_percent"])) > 90.0
            engine.m_late = False
            for _ in range(3):
                H.s_Run(node, tone, 480)
            status = node.m_get_denoise_status()
            assert (
                status["health"] == DenoiseHealth.RUNNING.value and status["engine"] == "dpdfnet8"
            )
            assert len(factory.m_created) == 1 and engine.m_starts == 1
        except Exception:
            raise
        finally:
            pass

    def test_model_change_restarts_app(self) -> None:
        """Another model or graphics card asks for a restart; the running engine stays."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
            node = H.s_Make(factory)
            assert node.m_is_restart_required() is False
            for key, other in ((P.MODEL, "dpdfnet2"), (P.ADAPTER, "1")):
                assert node.m_set_parameter(key, other).m_is_ok()
                assert node.m_is_restart_required() is True
                H.s_Run(node, H.s_Tone(0.2), 480)
                assert node.m_get_denoise_status()["engine"] == "dpdfnet8"
                assert node.m_set_parameter(key, "auto").m_is_ok()
                assert node.m_is_restart_required() is False
            for key, value in ((P.LIMIT, 12.0), (P.FAIL_POLICY, "mute"), (P.GPU_PRIORITY, "off")):
                assert node.m_set_parameter(key, value).m_is_ok()
                assert node.m_is_restart_required() is False
            assert len(factory.m_created) == 1
        except Exception:
            raise
        finally:
            pass

    def test_choosing_what_already_runs_needs_no_restart(self) -> None:
        """Automatic running DPDFNet-8, then DPDFNet-8 picked by hand: nothing changes."""
        try:
            node = H.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            assert node.m_set_parameter(P.MODEL, "dpdfnet8").m_is_ok()
            assert node.m_is_restart_required() is False
        except Exception:
            raise
        finally:
            pass
