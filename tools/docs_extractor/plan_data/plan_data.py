"""The whole roadmap as one value."""

from dataclasses import dataclass

from tools.docs_extractor.phase import Phase


@dataclass(frozen=True)
class PlanData:
    """Every phase of the roadmap, with its milestones and their tasks."""

    m_phases: tuple[Phase, ...]
