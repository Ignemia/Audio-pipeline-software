"""Immutable route binding an HTTP verb, path regex, and controller callable."""

import re
from collections.abc import Callable

from src.api.enums import HttpMethod
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult


class ApiRoute:
    """Immutable route binding an HTTP verb, parameterized path regex, and controller callable."""

    def __init__(
        self,
        method: HttpMethod,
        template: str,
        handler: Callable[[dict[str, str], dict[str, object]], ServiceResult[dict[str, object]]],
        category: RuntimeEventCategory,
        is_polled: bool = False,
    ) -> None:
        """Initialize verb, compiled path regex and handler, and how requests are logged.

        ``category`` is the runtime log category of the route. ``is_polled`` marks a route the
        page asks for again and again: its successful reads are not logged.
        """
        try:
            self.__m_method: HttpMethod = method
            self.__m_template: str = template.rstrip("/") or "/"
            self.__m_handler: Callable[
                [dict[str, str], dict[str, object]],
                ServiceResult[dict[str, object]],
            ] = handler
            self.__m_regex: re.Pattern[str] = self.c_CompileTemplate(self.__m_template)
            self.__m_category: RuntimeEventCategory = category
            self.__m_is_polled: bool = is_polled
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CompileTemplate(template: str) -> re.Pattern[str]:
        """Convert '/api/nodes/<node_id>' into '^/api/nodes/(?P<node_id>[^/]+)$'."""
        try:
            parts: list[str] = []
            cursor = 0
            for match in re.finditer(r"<([A-Za-z_][A-Za-z0-9_]*)>", template):
                parts.append(re.escape(template[cursor : match.start()]))
                parts.append(f"(?P<{match.group(1)}>[^/]+)")
                cursor = match.end()
            parts.append(re.escape(template[cursor:]))
            return re.compile("^" + "".join(parts) + "$")
        except Exception as exc:
            raise ValueError(f"Invalid route template '{template}': {exc}") from exc
        finally:
            pass

    def m_get_method(self) -> HttpMethod:
        """Return HTTP verb."""
        try:
            return self.__m_method
        except Exception:
            return HttpMethod.GET
        finally:
            pass

    def m_get_template(self) -> str:
        """Return route template string."""
        try:
            return self.__m_template
        except Exception:
            return "/"
        finally:
            pass

    def m_get_category(self) -> RuntimeEventCategory:
        """Return the runtime log category of this route."""
        try:
            return self.__m_category
        except Exception:
            return RuntimeEventCategory.API
        finally:
            pass

    def m_is_polled(self) -> bool:
        """Return True when the page polls this route, so a successful read is not logged."""
        try:
            return self.__m_is_polled
        except Exception:
            return False
        finally:
            pass

    def m_matches_path(self, clean_path: str) -> bool:
        """Return True if clean_path matches this route's path regex regardless of verb."""
        try:
            return self.__m_regex.match(clean_path) is not None
        except Exception:
            return False
        finally:
            pass

    def m_match(self, method: HttpMethod, clean_path: str) -> dict[str, str] | None:
        """Return extracted path parameter dictionary if method and path match, else None."""
        try:
            if method != self.__m_method:
                return None
            matched = self.__m_regex.match(clean_path)
            if matched is None:
                return None
            return matched.groupdict()
        except Exception:
            return None
        finally:
            pass

    def m_invoke(
        self,
        path_params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Execute bound controller handler and return its ServiceResult."""
        try:
            return self.__m_handler(path_params, payload)
        except Exception as exc:
            return ServiceResult.s_Err(f"Route handler failed: {exc}")
        finally:
            pass
