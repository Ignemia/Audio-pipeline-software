"""Typed success/error result carrier."""

from typing import Generic, TypeVar


T = TypeVar("T")

from src.dsp_core.status_code import StatusCode


class ServiceResult(Generic[T]):
    """Encapsulates operation outcome, payload, message, and status code (Rust Result parity)."""

    def __init__(
        self,
        success: bool,
        code: StatusCode,
        message: str,
        data: T | None = None,
    ) -> None:
        self._success: bool = success
        self._code: StatusCode = code
        self._message: str = message
        self._data: T | None = data

    @classmethod
    def ok(cls, data: T, message: str = "") -> "ServiceResult[T]":
        """Factory for successful service operations."""
        return cls(success=True, code=StatusCode.OK, message=message, data=data)

    @classmethod
    def err(
        cls,
        message: str,
        code: StatusCode = StatusCode.ERROR,
        data: T | None = None,
    ) -> "ServiceResult[T]":
        """Factory for failed service operations."""
        return cls(success=False, code=code, message=message, data=data)

    def is_ok(self) -> bool:
        """Return True if operation succeeded."""
        return self._success

    def is_err(self) -> bool:
        """Return True if operation failed."""
        return not self._success

    def get_data(self) -> T | None:
        """Return encapsulated payload or None."""
        return self._data

    def get_message(self) -> str:
        """Return result message or error description."""
        return self._message

    def get_code(self) -> StatusCode:
        """Return status code enum."""
        return self._code

    def to_dict(self) -> dict[str, object]:
        """Serialize result to a dictionary."""
        return {
            "success": self._success,
            "code": self._code.value,
            "message": self._message,
            "data": self._data,
        }
