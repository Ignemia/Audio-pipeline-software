"""REST handlers for model status and the explicit model downloads."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.model_download_constants import ModelDownloadConstants
from src.api.model_download_service import ModelDownloadService
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetCatalog


class ModelController(BaseApiController):
    """Exposes the models under GET /api/models, and starts or cancels a download of one."""

    def __init__(self, downloads: ModelDownloadService) -> None:
        """Bind the download service."""
        try:
            self.__m_downloads: ModelDownloadService = downloads
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the list, status, download and cancel routes."""
        try:
            routes = (
                (HttpMethod.GET, ApiRouteConstants.ROUTE_MODELS, self.m_get_all, False),
                (HttpMethod.GET, ApiRouteConstants.ROUTE_MODEL_BY_ID, self.m_get_status, True),
                (
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_MODEL_DOWNLOAD_BY_ID,
                    self.m_post_download,
                    False,
                ),
                (
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_MODEL_CANCEL_BY_ID,
                    self.m_post_cancel,
                    False,
                ),
            )
            return self.m_register_all(
                router,
                [
                    ApiRoute(method, path, handler, RuntimeEventCategory.API, is_polled)
                    for method, path, handler, is_polled in routes
                ],
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_all(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return the status of every catalog model."""
        try:
            models = [
                self.__m_downloads.m_get_status_dict(spec.m_model_id)
                for spec in ModelAssetCatalog.s_All()
            ]
            return ServiceResult.s_Ok(
                {ApiResponseKeys.MODELS: models}, ModelDownloadConstants.MSG_STATUS
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model list failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_get_status(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return one model's status (404 for an unknown id)."""
        try:
            model_id = params.get(ApiRouteConstants.PARAM_MODEL_ID, "")
            found = ModelAssetCatalog.s_Get(model_id)
            if found.m_is_err():
                return found.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_downloads.m_get_status_dict(model_id), ModelDownloadConstants.MSG_STATUS
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model status failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_post_download(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Start the explicit background download (HTTP 409 while one is running)."""
        try:
            model_id = params.get(ApiRouteConstants.PARAM_MODEL_ID, "")
            res = self.__m_downloads.m_start(model_id)
            if res.m_is_err():
                return res.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_downloads.m_get_status_dict(model_id), ModelDownloadConstants.MSG_STARTED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model download failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_post_cancel(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Give up a running download (HTTP 404 for an unknown id, 409 when none runs)."""
        try:
            model_id = params.get(ApiRouteConstants.PARAM_MODEL_ID, "")
            found = ModelAssetCatalog.s_Get(model_id)
            if found.m_is_err():
                return found.m_as_error()
            res = self.__m_downloads.m_cancel(model_id)
            if res.m_is_err():
                return res.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_downloads.m_get_status_dict(model_id), res.m_get_message()
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Model download cancel failed: {exc}", StatusCode.ERROR)
        finally:
            pass
