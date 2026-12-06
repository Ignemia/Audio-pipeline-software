"""Structured violation record emitted by standards scanners."""

from tests.architecture.standards_validator.standards_config import (
    StandardsRuleId,
    ViolationSeverity,
)


class StandardsViolation:
    """Immutable record describing one coding standard violation."""

    def __init__(
        self,
        rule: StandardsRuleId,
        severity: ViolationSeverity,
        path: str,
        line: int,
        message: str,
    ) -> None:
        """Initialize a standards violation record."""
        try:
            self.m_rule: StandardsRuleId = rule
            self.m_severity: ViolationSeverity = severity
            self.m_path: str = path
            self.m_line: int = line
            self.m_message: str = message
        except Exception as exc:
            raise ValueError("Failed to construct StandardsViolation") from exc
        finally:
            pass

    def m_format(self) -> str:
        """Return single-line formatted diagnostic string."""
        output: str = ""
        try:
            output = (
                f"[{self.m_severity.value}][{self.m_rule.value}] "
                f"{self.m_path}:{self.m_line}: {self.m_message}"
            )
            return output
        except Exception:
            return f"[ERROR] {self.m_path}:{self.m_line}"
        finally:
            pass

    def m_is_error(self) -> bool:
        """Return True if violation severity is ERROR."""
        is_err: bool = False
        try:
            is_err = self.m_severity == ViolationSeverity.ERROR
            return is_err
        except Exception:
            return True
        finally:
            pass
