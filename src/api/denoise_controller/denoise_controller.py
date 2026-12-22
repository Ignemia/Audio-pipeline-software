"""REST status of the AI denoise stage: hardware, models, Inworld runtime and the node."""

from collections.abc import Callable

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    GpuAdapterProbe,
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseGpuTier,
    DenoiseHardwareAdvisor,
    DenoiseHealth,
)


class DenoiseController(BaseApiController):
    """Exposes GET /api/denoise/status."""

    DOWNLOADABLE_IDS: tuple[str, ...] = (
        InferenceConstants.ID_DPDFNET8,
        InferenceConstants.ID_DPDFNET2,
    )
    MSG_STATUS: str = "Denoise status"

    def __init__(
        self,
        adapter_probe: GpuAdapterProbe,
        inworld_state: Callable[[], dict[str, object]],
        node_status: Callable[[], dict[str, object]] | None = None,
        locator: ModelAssetLocator | None = None,
    ) -> None:
        """Bind the hardware probe, the Inworld runtime probe and the live node status."""
        try:
            self.__m_probe: GpuAdapterProbe = adapter_probe
            self.__m_inworld_state: Callable[[], dict[str, object]] = inworld_state
            self.__m_node_status: Callable[[], dict[str, object]] | None = node_status
            self.__m_locator: ModelAssetLocator = locator or ModelAssetLocator()
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the status route."""
        try:
            return router.m_register_route(
                ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_DENOISE_STATUS, self.m_get_status)
            )
        except Exception:
            return False
        finally:
            pass

    def __m_models(self) -> list[dict[str, object]]:
        """Return each denoise model with whether a verified copy is installed."""
        try:
            models: list[dict[str, object]] = []
            for model_id in self.DOWNLOADABLE_IDS:
                spec = ModelAssetCatalog.s_Get(model_id).m_get_data()
                if spec is None:
                    continue
                installed = self.__m_locator.m_resolve(spec).m_is_ok()
                models.append({**spec.m_to_dict(), "installed": installed})
            return models
        except Exception:
            return []
        finally:
            pass

    def __m_node(self) -> dict[str, object]:
        """Return the live node status, or "not built" while the node is still a stub."""
        try:
            if self.__m_node_status is not None:
                return self.__m_node_status()
            return {
                "health": DenoiseHealth.NOT_BUILT.value,
                "message": DenoiseConstants.MSG_NOT_BUILT,
            }
        except Exception:
            return {"health": DenoiseHealth.FAULT.value, "message": ""}
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return adapters, tier, recommended engines, models, Inworld and node state."""
        try:
            adapters = self.__m_probe.m_list_adapters()
            best = self.__m_probe.m_pick_best()
            tier = DenoiseHardwareAdvisor.s_Tier(best)
            inworld = dict(self.__m_inworld_state())
            usable = bool(inworld.get("installed")) and tier == DenoiseGpuTier.HIGH_NVIDIA
            usable = usable and not inworld.get("reason")
            inworld["usable"] = usable
            chain = DenoiseHardwareAdvisor.s_Candidates(tier, usable)
            return ServiceResult.s_Ok(
                {
                    "adapters": [adapter.m_to_dict() for adapter in adapters],
                    "gpu": best.m_to_dict() if best is not None else None,
                    "tier": tier.value,
                    "recommended": [engine.value for engine in chain],
                    "models": self.__m_models(),
                    "inworld": inworld,
                    "node": self.__m_node(),
                },
                self.MSG_STATUS,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Denoise status failed: {exc}", StatusCode.ERROR)
        finally:
            pass
