"""REST status of the AI denoise stage: hardware, models, Inworld runtime and the node."""

from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import DenoiseStatus, ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InferenceDeviceKey,
    InworldRuntimeState,
    ModelAssetCatalog,
    ModelAssetLocator,
    WindowsMlCatalog,
)
from src.dsp_nodes.denoise import (
    DenoiseEngineId,
    DenoiseHardwareAdvisor,
    DenoiseHealth,
    DenoiseModelMatrix,
)


class DenoiseController(BaseApiController):
    """Exposes GET /api/denoise/status."""

    def __init__(
        self,
        devices: InferenceDeviceCatalog,
        read_inworld_state: Callable[[], InworldRuntimeState],
        read_node_status: Callable[[], DenoiseStatus],
        locator: ModelAssetLocator | None = None,
    ) -> None:
        """Bind the device list, the Inworld runtime probe and the live node status."""
        try:
            self.__m_devices: InferenceDeviceCatalog = devices
            self.__m_read_inworld_state: Callable[[], InworldRuntimeState] = read_inworld_state
            self.__m_read_node_status: Callable[[], DenoiseStatus] = read_node_status
            self.__m_locator: ModelAssetLocator = locator or ModelAssetLocator()
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the status route."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_DENOISE_STATUS,
                        self.m_get_status,
                        RuntimeEventCategory.API,
                        is_polled=True,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Describe(device: InferenceDeviceInfo, inworld_usable: bool) -> dict[str, object]:
        """Return a device with the models it may run, the preselected one first."""
        try:
            order = DenoiseHardwareAdvisor.s_Order(device, inworld_usable)
            others = [item for item in DenoiseModelMatrix.s_ModelsFor(device) if item not in order]
            return {
                **device.m_to_dict(),
                ApiResponseKeys.MODELS: [engine.value for engine in (*order, *others)],
            }
        except Exception as exc:
            raise RuntimeError(f"A device could not be described: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Npu(devices: tuple[InferenceDeviceInfo, ...]) -> dict[str, object]:
        """Return whether NPU support still has to be installed."""
        try:
            present = any(item.m_kind == InferenceDevice.NPU for item in devices)
            return {
                ApiResponseKeys.PRESENT: present,
                ApiResponseKeys.INSTALLED: present and WindowsMlCatalog.s_IsInstalled(),
                ApiResponseKeys.INSTALL_COMMAND: InferenceConstants.NPU_INSTALL_COMMAND,
            }
        except Exception as exc:
            raise RuntimeError(f"NPU support could not be checked: {exc}") from exc
        finally:
            pass

    def __m_resolved(
        self, devices: tuple[InferenceDeviceInfo, ...], inworld_usable: bool
    ) -> dict[str, str]:
        """Return which device each saved choice that names none stands for; empty for none."""
        try:
            card = self.__m_devices.m_find(InferenceDeviceKey.ANY_CARD.value)
            automatic = DenoiseHardwareAdvisor.s_Automatic(devices, inworld_usable)
            return {
                InferenceDeviceKey.AUTO.value: automatic.m_key,
                InferenceDeviceKey.ANY_CARD.value: card.m_key if card is not None else "",
            }
        except Exception as exc:
            raise RuntimeError(f"The device choices could not be resolved: {exc}") from exc
        finally:
            pass

    def __m_models(self) -> list[dict[str, object]]:
        """Return each denoise model with whether a verified copy is installed."""
        try:
            models: list[dict[str, object]] = []
            denoise_ids = {engine.value for engine in DenoiseEngineId}
            for spec in ModelAssetCatalog.s_All():
                if spec.m_model_id not in denoise_ids:  # for example the speech gate's model
                    continue
                installed = self.__m_locator.m_resolve(spec).m_is_ok()
                models.append({**spec.m_to_dict(), ApiResponseKeys.INSTALLED: installed})
            return models
        except Exception as exc:
            raise RuntimeError(f"The denoise models could not be listed: {exc}") from exc
        finally:
            pass

    def __m_node(self) -> dict[str, object]:
        """Return the live node status, or a fault when it cannot be read."""
        try:
            return self.__m_read_node_status().m_to_dict()
        except Exception:
            return DenoiseStatus(DenoiseHealth.FAULT.value).m_to_dict()
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return the devices with their models, the recommendation, Inworld and node state."""
        try:
            devices = self.__m_devices.m_list()
            inworld = self.__m_read_inworld_state()
            usable = inworld.m_installed
            free = DenoiseHardwareAdvisor.s_Recommend(devices)
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.DEVICES: [
                        self.c_Describe(device, usable) for device in devices
                    ],
                    ApiResponseKeys.RECOMMENDED_DEVICE: free.m_key if free is not None else "",
                    ApiResponseKeys.RESOLVED_DEVICES: self.__m_resolved(devices, usable),
                    ApiResponseKeys.MODELS: self.__m_models(),
                    ApiResponseKeys.INWORLD: inworld.m_to_dict(),
                    ApiResponseKeys.NPU: self.c_Npu(devices),
                    ApiResponseKeys.NODE: self.__m_node(),
                },
                ControllerConstants.MSG_DENOISE_STATUS,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Denoise status failed: {exc}", StatusCode.ERROR)
        finally:
            pass
