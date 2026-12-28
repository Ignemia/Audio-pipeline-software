"""Abstract contract for domain REST controllers registering onto ApiRouter."""

from abc import ABC, abstractmethod
from collections.abc import Iterable

from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter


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
