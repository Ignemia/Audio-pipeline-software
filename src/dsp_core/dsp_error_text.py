"""Bounded one-line error text shared by node and engine fault reporting."""

from src.dsp_core.node_fault_constants import NodeFaultConstants


class DspErrorText:
    """Formats an exception as a single line capped at MAX_ERROR_TEXT_CHARS (no logging)."""

    @staticmethod
    def format(exc: BaseException) -> str:
        """Return 'ExceptionType: message' without newlines, truncated to the bounded length."""
        text = f"{type(exc).__name__}: {exc}".replace("\n", " ")
        return text[: NodeFaultConstants.MAX_ERROR_TEXT_CHARS]
