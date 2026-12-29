"""Which model runs where: the plan's device table, removed devices and missing files (16-004)."""

from unittest.mock import Mock

import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    GpuAdapterInfo,
    GpuVendor,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InworldChildProcess,
    InworldRuntimeState,
    OnnxSessionHost,
)
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineChoice,
    DenoiseEngineFactory,
    DenoiseEngineId,
    DenoiseEnginePlanner,
    DpdfNetEngine,
    FastEnhancerEngine,
    InworldEngine,
    MlxInworldEngine,
)
from src.dsp_nodes.denoise.denoise_engine_factory import denoise_engine_factory
from tests.support.stub_device_catalog import StubDeviceCatalog
from tests.support.stub_model_asset_locator import StubModelAssetLocator

ALL: tuple[str, ...] = ("dpdfnet8", "dpdfnet2", "fastenhancer_s", "fastenhancer_m")
CPU: list[str] = ["dpdfnet8@cpu", "dpdfnet2@cpu"]


class TestDenoiseDevices:
    """A PC with an NVIDIA card for games, a second NVIDIA card, and built-in graphics."""

    @staticmethod
    def c_Cards() -> tuple[GpuAdapterInfo, ...]:
        """Return the three cards."""
        try:
            card = StubDeviceCatalog.s_Card
            return (
                card(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000, 5),
                card(1, "NVIDIA GeForce RTX 3060", GpuVendor.NVIDIA, 12000, 1),
                card(2, "AMD Radeon(TM) Graphics", GpuVendor.AMD, 512, 9),
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Planner(
        devices: InferenceDeviceCatalog, inworld: bool = True, installed: tuple[str, ...] = ALL
    ) -> DenoiseEnginePlanner:
        """Build the planner of a scripted PC."""
        try:
            state = InworldRuntimeState(inworld, "" if inworld else "Inworld is not installed")
            return DenoiseEnginePlanner(devices, StubModelAssetLocator(installed), lambda: state)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Plan(planner: DenoiseEnginePlanner, model: str, device: str) -> list[str]:
        """Return the plan as "model@device kind or key" texts."""
        try:
            choices = planner.m_plan(model, device).m_get_data()
            assert choices is not None
            return [f"{item.m_engine_id.value}@{item.m_device.m_key}" for item in choices]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("position", "model", "inworld", "first"),
        [
            (0, "auto", True, "fastenhancer_s"),
            (0, "fastenhancer_m", True, "fastenhancer_m"),
            (0, "inworld", True, "inworld"),
            (0, "inworld", False, "fastenhancer_s"),
            (1, "auto", True, "inworld"),
            (1, "auto", False, "fastenhancer_m"),
            (2, "auto", True, "fastenhancer_m"),
            (2, "inworld", True, "fastenhancer_m"),
        ],
    )
    def test_model_on_each_card(self, position: int, model: str, inworld: bool, first: str) -> None:
        """One model on the card, then the processor; Inworld on the game's card only by hand."""
        try:
            devices = StubDeviceCatalog(self.c_Cards())
            card = devices.m_list()[position + 1]
            planner = self.c_Planner(devices, inworld)
            assert self.c_Plan(planner, model, card.m_key) == [f"{first}@{card.m_key}", *CPU]
            message = planner.m_plan(model, card.m_key).m_get_message()
            assert bool(message) == (model not in ("auto", first))
        except Exception:
            raise
        finally:
            pass

    def test_automatic_and_dpdfnet_stay_on_the_processor(self) -> None:
        """Automatic never takes a card, and DPDFNet never runs on one."""
        try:
            devices = StubDeviceCatalog(self.c_Cards(), (StubDeviceCatalog.INTEL_NPU,))
            card = devices.m_list()[1].m_key
            planner = self.c_Planner(devices)
            assert self.c_Plan(planner, "auto", "auto") == CPU
            assert self.c_Plan(planner, "auto", "cpu") == CPU
            assert self.c_Plan(planner, "dpdfnet8", card) == CPU
            assert self.c_Plan(planner, "dpdfnet2", card) == ["dpdfnet2@cpu"]
            assert planner.m_plan("dpdfnet8", card).m_get_message()
            assert self.c_Plan(planner, "auto", "npu") == ["fastenhancer_m@npu", *CPU]
        except Exception:
            raise
        finally:
            pass

    def test_removed_device_falls_back_with_a_reason(self) -> None:
        """A card that is gone, and a card without its model, both end on the processor."""
        try:
            gone = self.c_Planner(StubDeviceCatalog())
            assert self.c_Plan(gone, "auto", "gpu-anything-0") == CPU
            assert gone.m_plan("auto", "gpu-anything-0").m_get_message()
            devices = StubDeviceCatalog(self.c_Cards())
            card = devices.m_list()[3].m_key
            bare = self.c_Planner(devices, False, ("dpdfnet8", "dpdfnet2"))
            assert self.c_Plan(bare, "auto", card) == CPU
            assert bare.m_plan("auto", card).m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_missing_dpdfnet2_is_replaced(self) -> None:
        """Chosen but not downloaded, or damaged: DPDFNet-8 removes the noise, with the reason."""
        try:
            planner = self.c_Planner(StubDeviceCatalog(), False, ("dpdfnet8",))
            assert self.c_Plan(planner, "dpdfnet2", "auto") == ["dpdfnet8@cpu"]
            name = DenoiseEngineChoice.s_Name("dpdfnet2")
            replaced = DenoiseConstants.MSG_REPLACED.format(requested=name)
            assert planner.m_plan("dpdfnet2", "auto").m_get_message().startswith(replaced)
        except Exception:
            raise
        finally:
            pass

    def test_missing_model_is_an_error_never_a_download(self) -> None:
        """Nothing installed: the reason comes back and no engine is planned."""
        try:
            planned = self.c_Planner(StubDeviceCatalog(), False, ()).m_plan("auto", "auto")
            assert planned.m_is_err() and planned.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_model_without_facts_is_an_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A model that has no row in the table is never built as another one."""
        try:
            planner = self.c_Planner(StubDeviceCatalog())
            monkeypatch.delitem(DenoiseConstants.MODELS, DenoiseEngineId.FASTENHANCER_M)
            choice = DenoiseEngineChoice(
                DenoiseEngineId.FASTENHANCER_M, InferenceDeviceInfo.s_Processor()
            )
            assert DenoiseEngineFactory(planner).m_create(choice).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_mac_uses_its_graphics_part_once_inworld_is_there(self) -> None:
        """Without Inworld the processor does the work."""
        try:
            devices = StubDeviceCatalog(is_apple=True)
            assert self.c_Plan(self.c_Planner(devices), "auto", "auto")[0] == "inworld@apple"
            assert self.c_Plan(self.c_Planner(devices, False), "auto", "auto") == CPU
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("engine_id", "position", "kind", "latency"),
        [
            (DenoiseEngineId.DPDFNET_8, 0, DpdfNetEngine, 2400),
            (DenoiseEngineId.DPDFNET_2, 0, DpdfNetEngine, 2400),
            (DenoiseEngineId.FASTENHANCER_S, 1, FastEnhancerEngine, 992),
            (DenoiseEngineId.FASTENHANCER_M, 4, FastEnhancerEngine, 864),
        ],
    )
    def test_factory_builds_the_onnx_engine_of_a_choice(
        self,
        monkeypatch: pytest.MonkeyPatch,
        engine_id: DenoiseEngineId,
        position: int,
        kind: type[DpdfNetEngine | FastEnhancerEngine],
        latency: int,
    ) -> None:
        """Class, latency, model file and (FastEnhancer) device; nothing is loaded."""
        try:
            devices = StubDeviceCatalog(self.c_Cards(), (StubDeviceCatalog.INTEL_NPU,))
            device = devices.m_list()[position]
            planner = self.c_Planner(devices)
            built = DenoiseEngineFactory(planner).m_create(
                DenoiseEngineChoice(engine_id, device)
            )
            engine = built.m_get_data()
            assert isinstance(engine, kind), built.m_get_message()
            assert engine.m_get_core_latency_samples() == latency
            refusal = ServiceResult.s_Err("not loaded in this test", StatusCode.ERROR, False)
            load = Mock(return_value=refusal)
            monkeypatch.setattr(OnnxSessionHost, "m_load_checked", load)
            assert engine.m_start().m_is_err()
            asked = load.call_args.args
            assert asked[0] == planner.m_model_path(engine_id.value).m_get_data()
            if kind is FastEnhancerEngine:
                assert asked[3] == device
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("position", "cuda_index"), [(1, 1), (2, 0)])
    def test_factory_gives_inworld_the_card_in_bus_order(
        self, monkeypatch: pytest.MonkeyPatch, position: int, cuda_index: int
    ) -> None:
        """The NVIDIA number follows the slot, not DirectML's list; no process is started."""
        try:
            child = Mock(side_effect=InworldChildProcess)
            monkeypatch.setattr(denoise_engine_factory, "InworldChildProcess", child)
            devices = StubDeviceCatalog(self.c_Cards())
            choice = DenoiseEngineChoice(DenoiseEngineId.INWORLD, devices.m_list()[position])
            built = DenoiseEngineFactory(self.c_Planner(devices)).m_create(choice)
            assert isinstance(built.m_get_data(), InworldEngine), built.m_get_message()
            child.assert_called_once_with(cuda_index=cuda_index)
        except Exception:
            raise
        finally:
            pass

    def test_factory_picks_the_apple_engine_and_reports_a_missing_file(self) -> None:
        """The Mac's graphics part has its own engine; without the file there is only a reason."""
        try:
            apple = StubDeviceCatalog(is_apple=True)
            planner = self.c_Planner(apple)
            choice = planner.m_plan("auto", "auto").m_get_data()
            assert choice is not None
            built = DenoiseEngineFactory(planner).m_create(choice[0])
            assert isinstance(built.m_get_data(), MlxInworldEngine), built.m_get_message()
            bare = self.c_Planner(StubDeviceCatalog(), False, ())
            refused = DenoiseEngineFactory(bare).m_create(
                DenoiseEngineChoice(DenoiseEngineId.DPDFNET_8, InferenceDeviceInfo.s_Processor())
            )
            assert refused.m_is_err() and refused.m_get_message() == "missing"
        except Exception:
            raise
        finally:
            pass
