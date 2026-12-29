"""Bounded one-line error text shared by node and engine fault reporting."""

from src.dsp_core.node_fault_constants import NodeFaultConstants


class DspErrorText:
    """Formats an exception as a single line capped at MAX_ERROR_TEXT_CHARS (no logging)."""

    @staticmethod
    def s_Format(exc: BaseException) -> str:
        """Return 'ExceptionType: message' without newlines, truncated to bounded length."""
        result: str = NodeFaultConstants.NO_ERROR_TEXT
        try:
            if exc is None:
                return result
            text = f"{type(exc).__name__}: {exc}".replace("\n", " ")
            result = text[: NodeFaultConstants.MAX_ERROR_TEXT_CHARS]
            return result
        except Exception:
            return NodeFaultConstants.MSG_FORMATTING_FAILED
        finally:
            pass
