"""HttpStatusMapper: the status code alone decides about the HTTP answer."""

import pytest

from src.api.http_status_mapper import HttpStatusMapper
from src.dsp_core import ServiceResult, StatusCode


class TestHttpStatusMapper:
    """One row for each answer, and wording that once changed it."""

    @pytest.mark.parametrize(
        ("code", "message", "status"),
        [
            (StatusCode.NOT_FOUND, "Unknown id", 404),
            (StatusCode.INVALID_PARAMETER, "ResonantVAD-CNN model file not found", 400),
            (StatusCode.ERROR, "The driver says: device not found", 500),
            (StatusCode.CONFLICT, "Busy", 409),
        ],
    )
    def test_errors_map_by_their_code(self, code: StatusCode, message: str, status: int) -> None:
        """Words in the message have no effect."""
        try:
            result: ServiceResult[dict[str, object]] = ServiceResult.s_Err(message, code)
            assert HttpStatusMapper.s_MapStatus(result) == status
        except Exception:
            raise
        finally:
            pass
