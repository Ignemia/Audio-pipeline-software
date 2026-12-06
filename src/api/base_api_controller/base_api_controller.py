"""Abstract contract for domain REST controllers registering onto ApiRouter."""

from abc import ABC, abstractmethod

from src.api.api_router import ApiRouter


class BaseApiController(ABC):
    """Abstract contract for domain REST controllers registering onto ApiRouter."""

    @abstractmethod
    def m_register_routes(self, router: ApiRouter) -> bool:
        """Bind all controller endpoints onto router."""
        ...
