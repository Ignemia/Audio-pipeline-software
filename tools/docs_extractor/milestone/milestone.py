"""What the roadmap says about one milestone."""

from dataclasses import dataclass

from tools.docs_extractor.enums import MilestoneStatus
from tools.docs_extractor.plan_task import PlanTask


@dataclass(frozen=True)
class Milestone:
    """A milestone with the focus and status of the overview table, and its tasks."""

    # M07 for number 7, or a name such as M-GUI
    m_label: str
    m_title: str
    m_focus: str
    m_status: MilestoneStatus
    m_tasks: tuple[PlanTask, ...]
