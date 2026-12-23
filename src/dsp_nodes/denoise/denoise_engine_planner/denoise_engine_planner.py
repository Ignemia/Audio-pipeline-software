"""Works out which model runs where on this computer."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceDevice,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InferenceDeviceKey,
    InworldRuntimeProbe,
    ModelAssetCatalog,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_hardware_advisor import DenoiseHardwareAdvisor
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseEnginePlanner:
    """Device placement, fallback order and the words that explain a substitution."""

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
                inworld_state or InworldRuntimeProbe.s_Probe
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEnginePlanner") from exc
        finally:
            pass

    @staticmethod
    def s_Name(engine: str) -> str:
        """Return the name people know a model by."""
        try:
            return DenoiseConstants.ENGINE_NAMES.get(engine, engine)
        except Exception:
            return engine
        finally:
            pass

    def m_model_path(self, model_id: str) -> ServiceResult[str]:
        """Return the verified file of a model."""
        try:
            spec = ModelAssetCatalog.s_Get(model_id).m_get_data()
            if spec is None:
                return ServiceResult.s_Err(DenoiseConstants.MSG_NO_MODEL, StatusCode.ERROR, "")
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
            return self.m_model_path(engine.value).m_is_ok()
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
            processor = InferenceDeviceInfo.s_Processor(DenoiseConstants.NAME_THE_PROCESSOR)
            if DenoiseModelMatrix.s_IsProcessorModel(model):
                return processor
            if device != InferenceDeviceKey.AUTO.value:
                return self.__m_devices.m_find(device) or processor
            apple = self.__m_devices.m_find(InferenceDeviceKey.APPLE.value)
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
            automatic = (InferenceDeviceKey.AUTO.value, InferenceDeviceKey.CPU.value)
            if model == DenoiseEngineId.INWORLD.value and first.m_engine_id.value != model:
                reason = self.__m_inworld_state().get("reason") or DenoiseConstants.MSG_INWORLD_CARD
                return f"{reason}. {DenoiseConstants.MSG_USED.format(choice=first.m_describe())}"
            on_processor = place.m_kind == InferenceDevice.CPU
            if DenoiseModelMatrix.s_IsProcessorModel(model) and device not in automatic:
                return DenoiseConstants.MSG_PROCESSOR_ONLY
            if on_processor and device not in automatic:
                used = DenoiseConstants.MSG_USED.format(choice=first.m_describe())
                return f"{DenoiseConstants.MSG_DEVICE_GONE}. {used}"
            if first.m_device.m_key != place.m_key:
                used = DenoiseConstants.MSG_USED.format(choice=first.m_describe())
                return f"{DenoiseConstants.MSG_NO_CARD_MODEL}. {used}"
            if model not in (DenoiseEngineId.AUTO.value, first.m_engine_id.value):
                name = DenoiseEnginePlanner.s_Name(model)
                used = DenoiseConstants.MSG_USED.format(choice=first.m_describe())
                return f"{DenoiseConstants.MSG_REPLACED.format(requested=name)}. {used}"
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
            usable = bool(self.__m_inworld_state().get("installed"))
            place = self.__m_place(model, device, usable)
            order = DenoiseHardwareAdvisor.s_Order(place, usable)
            allowed = DenoiseModelMatrix.s_ModelsFor(place)
            wanted = [item for item in allowed if item.value == model]
            if wanted == [DenoiseEngineId.DPDFNET_2]:
                order = tuple(wanted)
            elif wanted:
                order = (*wanted, *(item for item in order if item not in wanted))
            ready = [item for item in order if self.__m_is_installed(item, usable)]
            processor = InferenceDeviceInfo.s_Processor(DenoiseConstants.NAME_THE_PROCESSOR)
            choices = [DenoiseEngineChoice(item, place) for item in ready]
            if place.m_kind != InferenceDevice.CPU:
                choices = choices[:1]
                choices += [
                    DenoiseEngineChoice(item, processor)
                    for item in DenoiseHardwareAdvisor.s_Order(processor, usable)
                    if self.__m_is_installed(item, usable)
                ]
            if not choices:
                return ServiceResult.s_Err(DenoiseConstants.MSG_NO_MODEL, StatusCode.ERROR)
            return ServiceResult.s_Ok(
                tuple(choices), self.__m_explain(model, device, place, choices[0])
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
