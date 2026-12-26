"""What one reading of the trainings found."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TrialNews:
    """Finished for drawing: nothing is worked out in the window's thread."""

    m_column: str
    m_picked: str
    m_lines: tuple[tuple[str, tuple[str, ...], str], ...]
    m_title: str = ""
    m_message: str = ""  # in place of a network
    m_view: dict[str, Any] | None = None
    m_mark: tuple[Any, ...] = ()  # the same as before: the same network
    m_progress: tuple[int, int] | None = None  # networks tested of the generation, of how many
    m_read_ms: float = 0.0
