"""REST access to the first-start question "What do you mostly do?"."""

from __future__ import annotations

import threading

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.config import (
    SettingsSchemaConstants,
    UsageProfile,
    UsageProfileCatalog,
    UsageProfileService,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class ProfileController(BaseApiController):
    """Exposes GET /api/profiles and POST /api/profiles/apply."""

    def __init__(
        self,
        service: UsageProfileService,
        write_lock: threading.RLock | None = None,
    ) -> None:
        """Bind the profile service.

        write_lock is shared with the other settings writers: a profile is built from the
        saved settings, so a change made before it is applied would be lost.
        """
        try:
            self.__m_service: UsageProfileService = service
            self.__m_write_lock: threading.RLock = (
                write_lock if write_lock is not None else threading.RLock()
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProfileController") from exc
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register both routes."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_PROFILES,
                        self.m_get_profiles,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_PROFILES_APPLY,
                        self.m_apply,
                        RuntimeEventCategory.SETTINGS,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_profiles(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return the choices and the saved answer."""
        try:
            choices = [
                {
                    ApiResponseKeys.PROFILE_ID: profile.value,
                    ApiResponseKeys.PROFILE_TITLE: entry.m_title,
                    ApiResponseKeys.PROFILE_TEXT: entry.m_text,
                    ApiResponseKeys.PROFILE_ASKS_EARBUDS: entry.m_asks_for_earbuds,
                }
                for profile, entry in UsageProfileCatalog.s_Profiles().items()
            ]
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.PROFILES: choices,
                    ApiResponseKeys.PROFILE_CURRENT: self.__m_service.m_get_current(),
                },
                "",
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Profiles query failed: {exc}")
        finally:
            pass

    def m_apply(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Set up the chain of a profile, or remember that the user keeps their settings."""
        try:
            profile = UsageProfile.s_TryFromStr(payload.get(ApiResponseKeys.PROFILE))
            earbuds = payload.get(ApiResponseKeys.EARBUDS, False)
            if profile in (None, UsageProfile.NOT_ASKED) or not isinstance(earbuds, bool):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_PROFILE, StatusCode.INVALID_PARAMETER
                )
            with self.__m_write_lock:
                applied = self.__m_service.m_apply(profile, earbuds)
            if applied.m_is_err():
                return applied
            return ServiceResult.s_Ok(
                applied.m_get_data() or {}, ControllerConstants.MSG_PROFILE_APPLIED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Profile failed: {exc}")
        finally:
            pass
