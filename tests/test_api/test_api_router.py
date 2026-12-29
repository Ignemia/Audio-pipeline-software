"""What ApiRouter answers when a controller raises."""

from http import HTTPStatus

import pytest

from src.api import ApiRoute, ApiRouter
from src.api.enums import HttpMethod
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class TestApiRouter:
    """A broken controller still gives the page an answer it can read."""

    @staticmethod
    def c_Explode(
        _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Stand in for a controller with a bug."""
        try:
            raise KeyError("boom")
        except Exception:
            raise
        finally:
            pass

    def test_a_controller_that_raises_gives_a_json_500(self, logged_failures: list[str]) -> None:
        """Status 500 and the usual result body in plain words; the log names the problem."""
        try:
            router = ApiRouter()
            assert router.m_register_route(
                ApiRoute(HttpMethod.GET, "/api/explode", self.c_Explode, RuntimeEventCategory.API)
            )
            status, body = router.m_dispatch(HttpMethod.GET, "/api/explode")
            assert status == HTTPStatus.INTERNAL_SERVER_ERROR
            assert body["success"] is False and body["code"] == StatusCode.ERROR.value
            assert LoggedFailure.MSG_UNEXPECTED in str(body["message"])
            assert "boom" not in str(body["message"])
            assert any("boom" in line for line in logged_failures)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("number", ["1e999", "-1e999", "Infinity", "NaN"])
    def test_a_number_no_browser_could_read_back_is_refused(self, number: str) -> None:
        """1e999 is valid JSON but becomes infinity in Python; it must not reach a controller."""
        try:
            router = ApiRouter()
            assert router.m_register_route(
                ApiRoute(HttpMethod.PUT, "/api/value", self.c_Explode, RuntimeEventCategory.API)
            )
            body = f'{{"params": {{"unknown": [{number}]}}}}'.encode()
            status, _reply = router.m_dispatch(HttpMethod.PUT, "/api/value", body)
            assert status == HTTPStatus.BAD_REQUEST
        except Exception:
            raise
        finally:
            pass
