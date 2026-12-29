"""Abstract contract for domain REST controllers registering onto ApiRouter."""

from abc import ABC, abstractmethod
from collections.abc import Iterable

from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter
from src.api.controller_constants import ControllerConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult


class BaseApiController(ABC):
    """Abstract contract for domain REST controllers registering onto ApiRouter."""

    @abstractmethod
    def m_register_routes(self, router: ApiRouter) -> bool:
        """Bind all controller endpoints onto router."""
        ...

    def m_register_all(self, router: ApiRouter, routes: Iterable[ApiRoute]) -> bool:
        """Register every route on router and return whether all were accepted."""
        try:
            accepted = [router.m_register_route(route) for route in routes]
            return all(accepted)
        except Exception:
            return False
        finally:
            pass

    def m_add_warnings(self, message: str, *side_results: ServiceResult[bool]) -> str:
        """Return the message of an answer with what failed beside the request; logs that too."""
        try:
            failed = [side.m_get_message() for side in side_results if side.m_is_err()]
            for text in failed:
                RuntimeLog.s_Warning(text, RuntimeEventCategory.API)
            return ControllerConstants.WARNING_SEPARATOR.join((message, *failed))
        except Exception:
            return message
        finally:
            pass
