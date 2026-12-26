"""What the pages are told about the mouse, the keys and sizes."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PageEvent:
    """The same names as in tkinter's events, which the pages read."""

    widget: Any = None
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0
    state: int = 0
    delta: int = 0
