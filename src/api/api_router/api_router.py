"""Central REST route registry and dispatcher returning (http_status, response_dict)."""

import json

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.enums import HttpMethod
from src.api.http_status_mapper import HttpStatusMapper
from src.dsp_core import ServiceResult, StatusCode


class ApiRouter:
    """Central REST route registry and dispatcher returning (http_status, response_dict)."""

    def __init__(self) -> None:
        """Initialize empty API route list."""
        try:
            self.m_routes: list[ApiRoute] = []
        except Exception:
            raise
        finally:
            pass

    def m_register_route(self, route: ApiRoute) -> bool:
        """Register an ApiRoute into the routing table."""
        try:
            self.m_routes.append(route)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_routes(self) -> list[ApiRoute]:
        """Return shallow copy of registered ApiRoute entries."""
        try:
            return list(self.m_routes)
        except Exception:
            return []
        finally:
            pass

    def m_get_route_count(self) -> int:
        """Return number of registered API routes."""
        try:
            return len(self.m_routes)
        except Exception:
            return 0
        finally:
            pass

    def m_has_path(self, clean_path: str) -> bool:
        """Return True if any registered route matches clean_path under any HTTP method."""
        try:
            return any(route.m_matches_path(clean_path) for route in self.m_routes)
        except Exception:
            return False
        finally:
            pass

    def m_find_route(self, method: HttpMethod, raw_path: str) -> ApiRoute | None:
        """Return the route that answers ``method`` on ``raw_path``, or None without one."""
        try:
            clean_path = self.c_CleanPath(raw_path)
            for route in self.m_routes:
                if route.m_match(method, clean_path) is not None:
                    return route
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def c_CleanPath(raw_path: str) -> str:
        """Strip query, fragment and trailing slash."""
        try:
            return raw_path.split("?")[0].split("#")[0].rstrip("/") or "/"
        except Exception:
            return "/"
        finally:
            pass

    @staticmethod
    def c_RejectNonFiniteConstant(raw_token: str) -> object:
        """Reject non-standard NaN/Infinity JSON constants cleanly."""
        try:
            raise ValueError(f"{ApiRouteConstants.MSG_NON_FINITE_JSON}: {raw_token}")
        except ValueError:
            raise
        finally:
            pass

    def __m_decode_json_body(
        self,
        method: HttpMethod,
        body_bytes: bytes,
    ) -> ServiceResult[dict[str, object]]:
        """Safely decode JSON object payloads for write methods."""
        try:
            if method not in (HttpMethod.POST, HttpMethod.PUT) or len(body_bytes) == 0:
                return ServiceResult.s_Ok({})
            if len(body_bytes) > ApiRouteConstants.MAX_BODY_BYTES:
                return ServiceResult.s_Err(
                    ApiRouteConstants.MSG_PAYLOAD_TOO_LARGE,
                    code=StatusCode.INVALID_PARAMETER,
                )
            try:
                decoded = json.loads(
                    body_bytes.decode("utf-8"),
                    parse_constant=self.c_RejectNonFiniteConstant,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
                return ServiceResult.s_Err(
                    ApiRouteConstants.MSG_MALFORMED_JSON,
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not isinstance(decoded, dict):
                return ServiceResult.s_Err(
                    ApiRouteConstants.MSG_JSON_OBJECT_REQUIRED,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(decoded)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to decode JSON body: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    def m_dispatch(
        self,
        method: HttpMethod,
        raw_path: str,
        body_bytes: bytes = b"",
    ) -> tuple[int, dict[str, object]]:
        """Match route, parse JSON payload, invoke controller, and map result to HTTP status."""
        try:
            clean_path = self.c_CleanPath(raw_path)

            decode_res = self.__m_decode_json_body(method, body_bytes)
            payload = decode_res.m_get_data()
            if decode_res.m_is_err() or payload is None:
                return (ApiRouteConstants.HTTP_BAD_REQUEST, decode_res.m_to_dict())

            for route in self.m_routes:
                params = route.m_match(method, clean_path)
                if params is not None:
                    try:
                        res = route.m_invoke(params, payload)
                    except Exception as exc:
                        err_res: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                            f"Unhandled API controller error: {exc}",
                            code=StatusCode.ERROR,
                        )
                        return (ApiRouteConstants.HTTP_INTERNAL_ERROR, err_res.m_to_dict())
                    status_code = HttpStatusMapper.s_MapStatus(res)
                    return (status_code, res.m_to_dict())

            if self.m_has_path(clean_path):
                err_405: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                    ApiRouteConstants.MSG_METHOD_NOT_ALLOWED,
                    code=StatusCode.ERROR,
                )
                return (ApiRouteConstants.HTTP_METHOD_NOT_ALLOWED, err_405.m_to_dict())

            err_404: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                f"{ApiRouteConstants.MSG_ENDPOINT_NOT_FOUND}: {clean_path}",
                code=StatusCode.ERROR,
            )
            return (ApiRouteConstants.HTTP_NOT_FOUND, err_404.m_to_dict())
        except Exception as exc:
            err_500: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                f"Unhandled router error: {exc}",
                code=StatusCode.ERROR,
            )
            return (ApiRouteConstants.HTTP_INTERNAL_ERROR, err_500.m_to_dict())
        finally:
            pass
