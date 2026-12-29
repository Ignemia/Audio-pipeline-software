"""Turns the roadmap into the phase and milestone data of the deck."""

from tools.docs_extractor.enums import MilestoneStatus
from tools.docs_extractor.milestone import Milestone
from tools.docs_extractor.phase import Phase
from tools.docs_extractor.plan_data import PlanData
from tools.docs_extractor.plan_task import PlanTask


class RoadmapBundleBuilder:
    """Adds ids and counts to the phases, milestones and tasks that the page shows."""

    def m_build_phases(self, plan: PlanData) -> list[dict[str, object]]:
        """Return each phase with how many milestones it has and how many are done."""
        try:
            return [
                {
                    "id": self.__m_phase_id(phase),
                    "number": phase.m_number,
                    "title": phase.m_title,
                    "goal": phase.m_goal,
                    "done_count": sum(
                        item.m_status == MilestoneStatus.DONE for item in phase.m_milestones
                    ),
                    "total_count": len(phase.m_milestones),
                }
                for phase in plan.m_phases
            ]
        except Exception as exc:
            raise RuntimeError(f"Cannot build the phases: {exc}") from exc
        finally:
            pass

    def m_build_milestones(self, plan: PlanData) -> list[dict[str, object]]:
        """Return the milestones of all phases with their tasks."""
        try:
            return [
                self.__m_build_milestone(milestone, self.__m_phase_id(phase))
                for phase in plan.m_phases
                for milestone in phase.m_milestones
            ]
        except Exception as exc:
            raise RuntimeError(f"Cannot build the milestones: {exc}") from exc
        finally:
            pass

    def __m_phase_id(self, phase: Phase) -> str:
        """Return the id under which milestones and the address name a phase."""
        try:
            return f"phase-{phase.m_number}"
        except Exception:
            raise
        finally:
            pass

    def __m_build_milestone(self, milestone: Milestone, phase_id: str) -> dict[str, object]:
        """Return one milestone with its tasks."""
        try:
            return {
                "id": milestone.m_label.lower(),
                "label": milestone.m_label,
                "phase_id": phase_id,
                "title": milestone.m_title,
                "focus": milestone.m_focus,
                "status": milestone.m_status,
                "tasks": [self.__m_build_task(task) for task in milestone.m_tasks],
            }
        except Exception:
            raise
        finally:
            pass

    def __m_build_task(self, task: PlanTask) -> dict[str, object]:
        """Return one task with its deliverables and how many are done."""
        try:
            return {
                "id": task.m_id,
                "title": task.m_title,
                "done": sum(item.m_done for item in task.m_deliverables),
                "total": len(task.m_deliverables),
                "deliverables": [
                    {"done": item.m_done, "text": item.m_text} for item in task.m_deliverables
                ],
            }
        except Exception:
            raise
        finally:
            pass
