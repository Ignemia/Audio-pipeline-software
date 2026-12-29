"""What the roadmap says about one phase."""

from dataclasses import dataclass

from tools.docs_extractor.milestone import Milestone


@dataclass(frozen=True)
class Phase:
    """A phase with its goal and its milestones in the order of the file."""

    m_number: int
    m_title: str
    m_goal: str
    m_milestones: tuple[Milestone, ...]
