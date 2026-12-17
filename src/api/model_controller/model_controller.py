"""REST handlers for the Silero model status and the explicit model download."""

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.model_download_service import ModelDownloadService
from src.dsp_core import ServiceResult, StatusCode


class ModelController(BaseApiController):
    """Exposes GET /api/models/silero and POST /api/models/silero/download."""

    def __init__(self, downloads: ModelDownloadService) -> None:
        """Bind the download service."""
        try:
            self.__m_downloads: ModelDownloadService = downloads
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the status and download routes."""
        try:
            ok = router.m_register_route(
                ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_MODEL_STATUS, self.m_get_status)
            )
            return ok and router.m_register_route(
                ApiRoute(
                    HttpMethod.POST, ApiRouteConstants.ROUTE_MODEL_DOWNLOAD, self.m_post_download
                )
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return state, present, sha256_ok, size_bytes, error and path."""
        try:
            return ServiceResult.s_Ok(
                self.__m_downloads.m_get_status_dict(), ModelDownloadService.MSG_STATUS
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model status failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_post_download(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Start the explicit background download (HTTP 409 while one is running)."""
        try:
            res = self.__m_downloads.m_start()
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), res.m_get_code())
            return ServiceResult.s_Ok(
                self.__m_downloads.m_get_status_dict(), ModelDownloadService.MSG_STARTED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model download failed: {exc}", StatusCode.ERROR)
        finally:
            pass
