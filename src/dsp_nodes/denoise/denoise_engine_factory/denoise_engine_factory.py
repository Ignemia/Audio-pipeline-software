"""Chooses the one engine for this PC and builds it."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    GpuAdapterInfo,
    GpuAdapterProbe,
    InferenceConstants,
    InferenceDevice,
    InworldRuntimeLocator,
    ModelAssetCatalog,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_hardware_advisor import DenoiseHardwareAdvisor
from src.dsp_nodes.denoise.dpdf_net_engine import DpdfNetEngine
from src.dsp_nodes.denoise.enums import DenoiseEngineId
from src.dsp_nodes.denoise.inworld_engine import InworldEngine


class DenoiseEngineFactory:
    """Never downloads anything: a missing model is an error with a reason."""

    MODEL_IDS: tuple[str, ...] = (
        InferenceConstants.ID_DPDFNET8,
        InferenceConstants.ID_DPDFNET2,
    )

    def __init__(
        self,
        adapter_probe: GpuAdapterProbe | None = None,
        locator: ModelAssetLocator | None = None,
        inworld_state: Callable[[], dict[str, object]] | None = None,
    ) -> None:
        """Tests pass scripted parts; None uses the real PC."""
        try:
            self.__m_probe: GpuAdapterProbe = adapter_probe or GpuAdapterProbe()
            self.__m_locator: ModelAssetLocator = locator or ModelAssetLocator()
            self.__m_inworld_state: Callable[[], dict[str, object]] = (
                inworld_state or DenoiseEngineFactory.s_ProbeInworld
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineFactory") from exc
        finally:
            pass

    @staticmethod
    def s_ProbeInworld() -> dict[str, object]:
        """Return the state of the installed Inworld runtime."""
        try:
            return InworldRuntimeLocator().m_probe().m_get_data() or {}
        except Exception:
            return {}
        finally:
            pass

    def __m_adapter(self, adapter: str) -> GpuAdapterInfo | None:
        """Return the chosen card, or the best one for "auto" and for a card that is gone."""
        try:
            for info in self.__m_probe.m_list_adapters():
                if str(info.m_index) == adapter:
                    return info
            return self.__m_probe.m_pick_best()
        except Exception:
            return None
        finally:
            pass

    def __m_model_path(self, model_id: str) -> ServiceResult[str]:
        """Return the verified file of a model."""
        try:
            spec = ModelAssetCatalog.s_Get(model_id).m_get_data()
            if spec is None:
                return ServiceResult.s_Err(C.MSG_NO_MODEL, StatusCode.ERROR, "")
            return self.__m_locator.m_resolve(spec)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, "")
        finally:
            pass

    def m_get_adapter_index(self, adapter: str) -> int:
        """Return the DirectML number of the chosen card."""
        try:
            info = self.__m_adapter(adapter)
            return info.m_index if info is not None else 0
        except Exception:
            return 0
        finally:
            pass

    def m_select(self, requested: str, adapter: str) -> ServiceResult[DenoiseEngineId]:
        """Pick the engine; the message says why a manual choice was replaced."""
        try:
            tier = DenoiseHardwareAdvisor.s_Tier(self.__m_adapter(adapter))
            runtime = self.__m_inworld_state()
            usable = DenoiseHardwareAdvisor.s_IsInworldUsable(tier, runtime)
            installed = frozenset(
                model_id for model_id in self.MODEL_IDS if self.__m_model_path(model_id).m_is_ok()
            )
            engine = DenoiseHardwareAdvisor.s_Pick(tier, requested, usable, installed)
            if engine is None:
                return ServiceResult.s_Err(C.MSG_NO_MODEL, StatusCode.ERROR)
            if requested in (DenoiseEngineId.AUTO.value, engine.value):
                return ServiceResult.s_Ok(engine, "")
            message = C.MSG_REPLACED.format(requested=requested, engine=engine.value)
            if requested == DenoiseEngineId.INWORLD.value:
                message = f"{message}: {runtime.get('reason') or C.MSG_INWORLD_CARD}"
            return ServiceResult.s_Ok(engine, message)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_create(
        self, engine_id: DenoiseEngineId, adapter_index: int
    ) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine; PROCESSOR_INDEX runs a DPDFNet model on the CPU."""
        try:
            if engine_id == DenoiseEngineId.INWORLD:
                return ServiceResult.s_Ok(InworldEngine(), "")
            small_on_cpu = engine_id == DenoiseEngineId.DPDFNET_2_CPU
            on_cpu = small_on_cpu or adapter_index == C.PROCESSOR_INDEX
            model_id = InferenceConstants.ID_DPDFNET2 if small_on_cpu else engine_id.value
            path = self.__m_model_path(model_id)
            if path.m_is_err():
                return ServiceResult.s_Err(path.m_get_message(), StatusCode.ERROR)
            device = InferenceDevice.CPU if on_cpu else InferenceDevice.DIRECTML
            slow = engine_id == DenoiseEngineId.DPDFNET_8
            engine = DpdfNetEngine(
                str(path.m_get_data()),
                device,
                max(adapter_index, 0),
                headroom_samples=C.DPDFNET_8_HEADROOM_SAMPLES if slow else 0,
            )
            return ServiceResult.s_Ok(engine, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
