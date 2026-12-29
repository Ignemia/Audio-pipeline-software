"""Validated CLI settings carrier for one node."""

from dataclasses import dataclass

from src.dsp_core import NodeConfigMode


@dataclass(frozen=True, eq=False)
class NodeSettings:
    """Validated settings for one node: enabled flag, mode, and parameter map."""

    m_enabled: bool
    m_mode: NodeConfigMode | None
    m_params: dict[str, object]
