"""Works out which model runs where on this computer, and builds it."""

import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InworldRuntimeLocator,
    MlxRuntimeLocator,
    ModelAssetCatalog,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_hardware_advisor import DenoiseHardwareAdvisor
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.dpdf_net_engine import DpdfNetEngine
from src.dsp_nodes.denoise.enums import DenoiseEngineId
from src.dsp_nodes.denoise.fast_enhancer_engine import FastEnhancerEngine
from src.dsp_nodes.denoise.inworld_engine import InworldEngine
from src.dsp_nodes.denoise.mlx_inworld_engine import MlxInworldEngine


class DenoiseEngineFactory:
    """Never downloads anything: a missing model is an error with a reason."""

    MODEL_IDS: tuple[str, ...] = (
        InferenceConstants.ID_DPDFNET8,
        InferenceConstants.ID_DPDFNET2,
        InferenceConstants.ID_FASTENHANCER_S,
        InferenceConstants.ID_FASTENHANCER_M,
    )

    def __init__(
        self,
        devices: InferenceDeviceCatalog | None = None,
        locator: ModelAssetLocator | None = None,
        inworld_state: Callable[[], dict[str, object]] | None = None,
    ) -> None:
        """Tests pass scripted parts; None uses the real PC."""
        try:
            self.__m_devices: InferenceDeviceCatalog = devices or InferenceDeviceCatalog()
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
            locator = MlxRuntimeLocator() if sys.platform == "darwin" else InworldRuntimeLocator()
            return locator.m_probe().m_get_data() or {}
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_Name(engine: str) -> str:
        """Return the name people know a model by."""
        try:
            return C.ENGINE_NAMES.get(engine, engine)
        except Exception:
            return engine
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

    def __m_is_installed(self, engine: DenoiseEngineId, inworld_usable: bool) -> bool:
        """Return True when the files of a model are here."""
        try:
            if engine == DenoiseEngineId.INWORLD:
                return inworld_usable
            return self.__m_model_path(engine.value).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def __m_place(self, model: str, device: str, inworld_usable: bool) -> InferenceDeviceInfo:
        """Return the wanted device, or the processor.

        Automatic is the processor, which never competes with a game; on a Mac it is the graphics
        part, once Inworld is installed there.
        """
        try:
            processor = InferenceDeviceInfo(
                InferenceDevice.CPU, InferenceConstants.KEY_PROCESSOR, C.NAME_THE_PROCESSOR
            )
            if DenoiseModelMatrix.s_IsProcessorModel(model):
                return processor
            if device != C.DEVICE_AUTO:
                return self.__m_devices.m_find(device) or processor
            apple = self.__m_devices.m_find(InferenceConstants.KEY_APPLE)
            return apple if apple is not None and inworld_usable else processor
        except Exception as exc:
            raise RuntimeError("Failed to choose a device") from exc
        finally:
            pass

    def __m_explain(
        self, model: str, device: str, place: InferenceDeviceInfo, first: DenoiseEngineChoice
    ) -> str:
        """Return why something else than the request runs, or an empty string."""
        try:
            automatic = (C.DEVICE_AUTO, InferenceConstants.KEY_PROCESSOR)
            if model == DenoiseEngineId.INWORLD.value and first.m_engine_id.value != model:
                reason = self.__m_inworld_state().get("reason") or C.MSG_INWORLD_CARD
                return f"{reason}. {C.MSG_USED.format(choice=first.m_describe())}"
            on_processor = place.m_kind == InferenceDevice.CPU
            if DenoiseModelMatrix.s_IsProcessorModel(model) and device not in automatic:
                return C.MSG_PROCESSOR_ONLY
            if on_processor and device not in automatic:
                return f"{C.MSG_DEVICE_GONE}. {C.MSG_USED.format(choice=first.m_describe())}"
            if first.m_device.m_key != place.m_key:
                return f"{C.MSG_NO_CARD_MODEL}. {C.MSG_USED.format(choice=first.m_describe())}"
            if model not in (DenoiseEngineId.AUTO.value, first.m_engine_id.value):
                name = DenoiseEngineFactory.s_Name(model)
                used = C.MSG_USED.format(choice=first.m_describe())
                return f"{C.MSG_REPLACED.format(requested=name)}. {used}"
            return ""
        except Exception:
            return ""
        finally:
            pass

    def m_plan(self, model: str, device: str) -> ServiceResult[tuple[DenoiseEngineChoice, ...]]:
        """Return what to try at startup, best first; the processor always comes last.

        On a card or NPU only one model is tried. The message says why the first entry is not
        what was asked for.
        """
        try:
            usable = DenoiseHardwareAdvisor.s_IsInworldUsable(self.__m_inworld_state())
            place = self.__m_place(model, device, usable)
            order = DenoiseHardwareAdvisor.s_Order(place, usable)
            allowed = DenoiseModelMatrix.s_ModelsFor(place)
            wanted = [item for item in allowed if item.value == model]
            if wanted == [DenoiseEngineId.DPDFNET_2]:
                order = tuple(wanted)
            elif wanted:
                order = (*wanted, *(item for item in order if item not in wanted))
            ready = [item for item in order if self.__m_is_installed(item, usable)]
            processor = InferenceDeviceInfo(
                InferenceDevice.CPU, InferenceConstants.KEY_PROCESSOR, C.NAME_THE_PROCESSOR
            )
            choices = [DenoiseEngineChoice(item, place) for item in ready]
            if place.m_kind != InferenceDevice.CPU:
                choices = choices[:1]
                choices += [
                    DenoiseEngineChoice(item, processor)
                    for item in DenoiseHardwareAdvisor.s_Order(processor, usable)
                    if self.__m_is_installed(item, usable)
                ]
            if not choices:
                return ServiceResult.s_Err(C.MSG_NO_MODEL, StatusCode.ERROR)
            return ServiceResult.s_Ok(
                tuple(choices), self.__m_explain(model, device, place, choices[0])
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine of a choice."""
        try:
            engine_id = choice.m_engine_id
            if choice.m_device.m_kind == InferenceDevice.APPLE_GPU:
                return ServiceResult.s_Ok(MlxInworldEngine())
            if engine_id == DenoiseEngineId.INWORLD:
                return ServiceResult.s_Ok(InworldEngine(cuda_index=choice.m_device.m_cuda_index))
            path = self.__m_model_path(engine_id.value)
            if path.m_is_err():
                return ServiceResult.s_Err(path.m_get_message(), StatusCode.ERROR)
            file = str(path.m_get_data())
            if DenoiseModelMatrix.s_IsProcessorModel(engine_id.value):
                return ServiceResult.s_Ok(DpdfNetEngine(file))
            small = engine_id == DenoiseEngineId.FASTENHANCER_S
            hop = C.FASTENHANCER_S_HOP if small else C.FASTENHANCER_M_HOP
            return ServiceResult.s_Ok(FastEnhancerEngine(file, hop, choice.m_device))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_create_speed_check(self) -> DenoiseSpeedCheck:
        """Return the startup timer."""
        try:
            return DenoiseSpeedCheck()
        except Exception as exc:
            raise RuntimeError("Failed to create the speed check") from exc
        finally:
            pass
