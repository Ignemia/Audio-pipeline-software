"""How one model is downloaded and what takes it into use."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from src.dsp_core import ServiceResult


@dataclass(frozen=True)
class ModelDownloadSource:
    """The fetch into a directory, an own file location and the reload hook of one model."""

    m_fetch: Callable[[Path], ServiceResult[str]]
    m_path: str = ""  # empty: the model directory
    m_on_complete: Callable[[], ServiceResult[bool]] | None = None  # None: loaded when next used
