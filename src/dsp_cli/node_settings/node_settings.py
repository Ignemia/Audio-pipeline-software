"""Validated CLI settings carrier for one node."""

from src.dsp_core import NodeConfigMode


class NodeSettings:
    """Validated settings for one node: enabled flag, mode, and parameter map."""

    def __init__(
        self, enabled: bool, mode: NodeConfigMode | None, params: dict[str, object]
    ) -> None:
        """Initialize node settings carrier."""
        try:
            self.m_enabled: bool = enabled
            self.m_mode: NodeConfigMode | None = mode
            self.m_params: dict[str, object] = params
        except Exception as exc:
            raise ValueError("Failed to initialize NodeSettings") from exc
        finally:
            pass

