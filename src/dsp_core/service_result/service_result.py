"""Typed success/error result carrier."""

from typing import Generic, TypeVar

from src.dsp_core.enums import StatusCode
from src.dsp_core.service_result_keys import ServiceResultKeys

T = TypeVar("T")
U = TypeVar("U")


class ServiceResult(Generic[T]):
    """Encapsulates operation outcome, payload, message, and status code."""

    def __init__(
        self,
        success: bool,
        code: StatusCode,
        message: str,
        data: T | None = None,
    ) -> None:
        """Initialize ServiceResult container."""
        try:
            self.__m_success: bool = success
            self.__m_code: StatusCode = code
            self.__m_message: str = message
            self.__m_data: T | None = data
        except Exception as exc:
            raise ValueError("Failed to initialize ServiceResult") from exc
        finally:
            pass

    @staticmethod
    def s_Ok(data: T, message: str = "") -> "ServiceResult[T]":
        """Factory for successful service operations."""
        result: ServiceResult[T]
        try:
            result = ServiceResult(
                success=True,
                code=StatusCode.OK,
                message=message,
                data=data,
            )
            return result
        except Exception as exc:
            raise RuntimeError("Failed to construct OK ServiceResult") from exc
        finally:
            pass

    @staticmethod
    def s_Err(
        message: str,
        code: StatusCode = StatusCode.ERROR,
        data: T | None = None,
    ) -> "ServiceResult[T]":
        """Factory for failed service operations."""
        result: ServiceResult[T]
        try:
            result = ServiceResult(
                success=False,
                code=code,
                message=message,
                data=data,
            )
            return result
        except Exception as exc:
            raise RuntimeError("Failed to construct ERR ServiceResult") from exc
        finally:
            pass

    def m_is_ok(self) -> bool:
        """Return True if operation succeeded."""
        status: bool = False
        try:
            status = self.__m_success
            return status
        except Exception:
            return False
        finally:
            pass

    def m_is_err(self) -> bool:
        """Return True if operation failed."""
        status: bool = True
        try:
            status = not self.__m_success
            return status
        except Exception:
            return True
        finally:
            pass

    def m_get_data(self) -> T | None:
        """Return encapsulated payload or None."""
        payload: T | None = None
        try:
            payload = self.__m_data
            return payload
        except Exception:
            return None
        finally:
            pass

    def m_get_message(self) -> str:
        """Return result message or error description."""
        msg: str = ""
        try:
            msg = self.__m_message
            return msg
        except Exception:
            return ""
        finally:
            pass

    def m_get_code(self) -> StatusCode:
        """Return status code enum."""
        code: StatusCode = StatusCode.ERROR
        try:
            code = self.__m_code
            return code
        except Exception:
            return StatusCode.ERROR
        finally:
            pass

    def m_as_error(self, data: U | None = None) -> "ServiceResult[U]":
        """Hand this failure on with its message and code; data is what the caller returns."""
        try:
            code = StatusCode.ERROR if self.__m_success else self.__m_code
            return ServiceResult.s_Err(self.__m_message, code, data)
        except Exception as exc:
            raise RuntimeError("Failed to hand on a ServiceResult") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize result to a dictionary."""
        out: dict[str, object] = {}
        try:
            out = {
                ServiceResultKeys.SUCCESS: self.__m_success,
                ServiceResultKeys.CODE: self.__m_code.value,
                ServiceResultKeys.MESSAGE: self.__m_message,
                ServiceResultKeys.DATA: self.__m_data,
            }
            return out
        except Exception:
            return {
                ServiceResultKeys.SUCCESS: False,
                ServiceResultKeys.CODE: StatusCode.ERROR.value,
                ServiceResultKeys.MESSAGE: "Serialization failed",
                ServiceResultKeys.DATA: None,
            }
        finally:
            pass
