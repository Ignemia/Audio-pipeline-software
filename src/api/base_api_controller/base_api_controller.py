"""Abstract contract for domain REST controllers registering onto ApiRouter."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from contextlib import AbstractContextManager, nullcontext

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter
from src.api.controller_constants import ControllerConstants
from src.config import ISettingsDocumentStore, UserSettingsDocument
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

    def m_hold_changes(
        self, store: ISettingsDocumentStore | None
    ) -> AbstractContextManager[object]:
        """Keep other changes out from making a change live until it is saved."""
        try:
            return nullcontext() if store is None else store.m_hold_changes()
        except Exception:
            raise
        finally:
            pass

    def m_check_saved(self, saved: ServiceResult[UserSettingsDocument]) -> ServiceResult[bool]:
        """Return the saving of a change that is live already; a failure in words for the user."""
        try:
            if saved.m_is_ok():
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(
                ControllerConstants.WARN_NOT_SAVED.format(saved.m_get_message()), data=False
            )
        except Exception:
            raise
        finally:
            pass

    def m_answer_live(
        self, data: dict[str, object], message: str, *side_results: ServiceResult[bool]
    ) -> ServiceResult[dict[str, object]]:
        """Answer a change that is live; what failed beside it is named in data.warning."""
        try:
            failed = [side.m_get_message() for side in side_results if side.m_is_err()]
            if failed:
                warning = ControllerConstants.WARNING_SEPARATOR.join(failed)
                data = {**data, ApiResponseKeys.WARNING: warning}
            return ServiceResult.s_Ok(data, self.m_add_warnings(message, *side_results))
        except Exception:
            raise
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
