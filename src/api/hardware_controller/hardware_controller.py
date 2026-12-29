"""REST report about the parts of this computer and what may be too heavy for them."""

from collections.abc import Callable

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class HardwareController(BaseApiController):
    """Exposes GET /api/hardware."""

    def __init__(self, get_report: Callable[[], dict[str, object]]) -> None:
        """get_report returns the finished answer and never waits for the detection."""
        try:
            self.__m_get_report: Callable[[], dict[str, object]] = get_report
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the report route."""
        try:
            route = ApiRoute(
                HttpMethod.GET,
                ApiRouteConstants.ROUTE_HARDWARE,
                self.m_get_hardware,
                RuntimeEventCategory.API,
                is_polled=True,
            )
            return self.m_register_all(router, (route,))
        except Exception:
            return False
        finally:
            pass

    def m_get_hardware(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return parts, tier, model fits and warnings."""
        try:
            return ServiceResult.s_Ok(self.__m_get_report(), ControllerConstants.MSG_HARDWARE)
        except Exception as exc:
            return ServiceResult.s_Err(f"Hardware report failed: {exc}", StatusCode.ERROR)
        finally:
            pass
