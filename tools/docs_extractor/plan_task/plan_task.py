"""What the roadmap says about one task."""

from dataclasses import dataclass

from tools.docs_extractor.deliverable import Deliverable


@dataclass(frozen=True)
class PlanTask:
    """A task with its checkbox lines."""

    m_id: str
    m_title: str
    m_deliverables: tuple[Deliverable, ...]
