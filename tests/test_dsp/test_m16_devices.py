"""Which model runs where: the plan's device table, removed devices and missing files (16-004)."""

import pytest

from src.dsp_inference import (
    GpuAdapterInfo,
    GpuVendor,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InworldRuntimeState,
)
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineChoice,
    DenoiseEngineFactory,
    DenoiseEngineId,
)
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
    def c_Factory(
        devices: InferenceDeviceCatalog, inworld: bool = True, installed: tuple[str, ...] = ALL
    ) -> DenoiseEngineFactory:
        """Build the factory of a scripted PC."""
        try:
            state = InworldRuntimeState(inworld, "" if inworld else "Inworld is not installed")
            return DenoiseEngineFactory(devices, StubModelAssetLocator(installed), lambda: state)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Plan(factory: DenoiseEngineFactory, model: str, device: str) -> list[str]:
        """Return the plan as "model@device kind or key" texts."""
        try:
            choices = factory.m_plan(model, device).m_get_data()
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
            factory = self.c_Factory(devices, inworld)
            assert self.c_Plan(factory, model, card.m_key) == [f"{first}@{card.m_key}", *CPU]
            message = factory.m_plan(model, card.m_key).m_get_message()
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
            factory = self.c_Factory(devices)
            assert self.c_Plan(factory, "auto", "auto") == CPU
            assert self.c_Plan(factory, "auto", "cpu") == CPU
            assert self.c_Plan(factory, "dpdfnet8", card) == CPU
            assert self.c_Plan(factory, "dpdfnet2", card) == ["dpdfnet2@cpu"]
            assert factory.m_plan("dpdfnet8", card).m_get_message()
            assert self.c_Plan(factory, "auto", "npu") == ["fastenhancer_m@npu", *CPU]
        except Exception:
            raise
        finally:
            pass

    def test_removed_device_falls_back_with_a_reason(self) -> None:
        """A card that is gone, and a card without its model, both end on the processor."""
        try:
            gone = self.c_Factory(StubDeviceCatalog())
            assert self.c_Plan(gone, "auto", "gpu-anything-0") == CPU
            assert gone.m_plan("auto", "gpu-anything-0").m_get_message()
            devices = StubDeviceCatalog(self.c_Cards())
            card = devices.m_list()[3].m_key
            bare = self.c_Factory(devices, False, ("dpdfnet8", "dpdfnet2"))
            assert self.c_Plan(bare, "auto", card) == CPU
            assert bare.m_plan("auto", card).m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_missing_model_is_an_error_never_a_download(self) -> None:
        """Nothing installed: the reason comes back and no engine is planned."""
        try:
            planned = self.c_Factory(StubDeviceCatalog(), False, ()).m_plan("auto", "auto")
            assert planned.m_is_err() and planned.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_model_without_facts_is_an_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A model that has no row in the table is never built as another one."""
        try:
            factory = self.c_Factory(StubDeviceCatalog())
            monkeypatch.delitem(DenoiseConstants.MODELS, DenoiseEngineId.FASTENHANCER_M)
            choice = DenoiseEngineChoice(
                DenoiseEngineId.FASTENHANCER_M, InferenceDeviceInfo.s_Processor()
            )
            assert factory.m_create(choice).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_mac_uses_its_graphics_part_once_inworld_is_there(self) -> None:
        """Without Inworld the processor does the work."""
        try:
            devices = StubDeviceCatalog(is_apple=True)
            assert self.c_Plan(self.c_Factory(devices), "auto", "auto")[0] == "inworld@apple"
            assert self.c_Plan(self.c_Factory(devices, False), "auto", "auto") == CPU
        except Exception:
            raise
        finally:
            pass
