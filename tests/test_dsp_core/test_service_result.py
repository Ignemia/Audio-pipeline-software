"""Unit tests verifying ServiceResult factory methods, accessors, and error handling."""

from src.dsp_core import ServiceResult, StatusCode


class TestServiceResult:
    """Test suite verifying ServiceResult factory methods, accessors, and error handling."""

    def test_ok_result(self) -> None:
        """Verify successful ServiceResult properties."""
        try:
            res: ServiceResult[int] = ServiceResult.s_Ok(42, "Operation completed")
            assert res.m_is_ok()
            assert not res.m_is_err()
            assert res.m_get_data() == 42
            assert res.m_get_code() == StatusCode.OK
            assert res.m_get_message() == "Operation completed"

            d = res.m_to_dict()
            assert d["success"] is True
            assert d["code"] == StatusCode.OK.value
            assert d["data"] == 42
        except Exception:
            raise
        finally:
            pass

    def test_err_result(self) -> None:
        """Verify failed ServiceResult properties and custom status codes."""
        try:
            res: ServiceResult[object] = ServiceResult.s_Err(
                "Invalid buffer size",
                code=StatusCode.INVALID_PARAMETER,
            )
            assert not res.m_is_ok()
            assert res.m_is_err()
            assert res.m_get_data() is None
            assert res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert res.m_get_message() == "Invalid buffer size"

            d = res.m_to_dict()
            assert d["success"] is False
            assert d["code"] == StatusCode.INVALID_PARAMETER.value
        except Exception:
            raise
        finally:
            pass

    def test_a_failure_is_handed_on_with_its_code(self) -> None:
        """Message and code stay; only the data is the caller's. A success becomes an ERROR."""
        try:
            refused: ServiceResult[int] = ServiceResult.s_Err("no", StatusCode.CONFLICT, 3)
            handed_on: ServiceResult[bool] = refused.m_as_error(False)
            assert handed_on.m_is_err() and handed_on.m_get_code() == StatusCode.CONFLICT
            assert handed_on.m_get_message() == "no" and handed_on.m_get_data() is False
            empty: ServiceResult[bool] = ServiceResult.s_Ok(None, "nothing").m_as_error()
            assert empty.m_is_err() and empty.m_get_code() == StatusCode.ERROR
        except Exception:
            raise
        finally:
            pass
