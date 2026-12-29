"""What ApiRouter answers when a controller raises."""

from http import HTTPStatus

from src.api import ApiRoute, ApiRouter
from src.api.enums import HttpMethod
from src.diagnostics import RuntimeEventCategory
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

    def test_a_controller_that_raises_gives_a_json_500(self) -> None:
        """Status 500 and the usual result body that names the problem."""
        try:
            router = ApiRouter()
            assert router.m_register_route(
                ApiRoute(HttpMethod.GET, "/api/explode", self.c_Explode, RuntimeEventCategory.API)
            )
            status, body = router.m_dispatch(HttpMethod.GET, "/api/explode")
            assert status == HTTPStatus.INTERNAL_SERVER_ERROR
            assert body["success"] is False and body["code"] == StatusCode.ERROR.value
            assert "boom" in str(body["message"])
        except Exception:
            raise
        finally:
            pass
