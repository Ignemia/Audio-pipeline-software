"""Maps domain ServiceResult status codes and messages into HTTP status integers."""

from src.api.api_route_constants import ApiRouteConstants
from src.dsp_core import ServiceResult, StatusCode


class HttpStatusMapper:
    """Maps domain ServiceResult status codes & messages into HTTP status integers."""

    @staticmethod
    def s_MapStatus(result: ServiceResult[dict[str, object]]) -> int:
        """Translate a ServiceResult into 200, 400, 404, 409, or 500."""
        try:
            if result.m_is_ok():
                return ApiRouteConstants.HTTP_OK
            msg_lower = result.m_get_message().lower()
            if result.m_get_code() == StatusCode.CONFLICT:
                return ApiRouteConstants.HTTP_CONFLICT
            if ApiRouteConstants.NOT_FOUND_TOKEN in msg_lower:
                return ApiRouteConstants.HTTP_NOT_FOUND
            if result.m_get_code() == StatusCode.INVALID_PARAMETER:
                return ApiRouteConstants.HTTP_BAD_REQUEST
            return ApiRouteConstants.HTTP_INTERNAL_ERROR
        except Exception:
            return ApiRouteConstants.HTTP_INTERNAL_ERROR
        finally:
            pass
