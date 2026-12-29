"""What one checkbox line of the roadmap says."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Deliverable:
    """One thing a task delivers, and whether its box is ticked."""

    m_done: bool
    m_text: str
