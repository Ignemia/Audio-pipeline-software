"""Parses POC_DEVELOPMENT_PLAN.md into structured phases, milestones, and metadata."""

import re
from pathlib import Path

from tools.docs_extractor.enums import MilestoneStatus
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.plan_markdown_parser.utils import Plan_Plain_Text


class PlanMarkdownParser:
    """Extracts the phases and milestones with their tasks from POC_DEVELOPMENT_PLAN.md."""

    __RE_PHASE: re.Pattern[str] = re.compile(r"^#\s+PHASE\s+(?P<number>\d+):\s+(?P<title>.+)$")
    __RE_GOAL: re.Pattern[str] = re.compile(r"^Goal:\s+(?P<goal>.+)$")
    __RE_MILESTONE: re.Pattern[str] = re.compile(
        r"^##\s+MILESTONE\s+(?P<mark>\d+|M-[A-Z]+):\s+(?P<title>.+)$"
    )
    __RE_TASK: re.Pattern[str] = re.compile(
        r"^###\s+(?:Task\s+)?(?P<task_id>[A-Za-z0-9_.\-]+):\s+(?P<title>.+)$"
    )
    __RE_ITEM: re.Pattern[str] = re.compile(r"^\s*[-*]\s+\[(?P<mark>x| )\]\s+(?P<text>.+)$")
    __RE_TABLE_ROW: re.Pattern[str] = re.compile(
        r"^\|\s*\*\*Phase\s+\d+[^|]*\|\s*\*\*(?P<mark>\d+|M-[A-Z]+)\*\*\s*\|"
        r"\s*(?P<title>[^|]+)\|\s*(?P<focus>[^|]+)\|\s*(?P<status>[^|]+)\|"
    )

    def __init__(self, repo_root: Path) -> None:
        """Bind repository root directory."""
        try:
            self.__m_repo_root: Path = repo_root.resolve()
        except Exception:
            raise
        finally:
            pass

    def m_parse_plan(self) -> dict[str, object]:
        """Parse POC_DEVELOPMENT_PLAN.md and return phases, milestones, and metadata dicts."""
        try:
            plan_path = self.__m_repo_root / ExtractorConstants.PLAN_MD_FILE
            if not plan_path.is_file():
                return {"phases": [], "milestones": [], "metadata": {}}
            lines = plan_path.read_text(encoding="utf-8").splitlines()
            status_map = self.__m_parse_summary_table(lines)
            phases, milestones = self.__m_parse_sections(lines, status_map)
            self.__m_attach_phase_rollups(phases, milestones)
            metadata: dict[str, object] = {
                "phase_count": len(phases),
                "milestone_count": len(milestones),
            }
            return {
                "phases": phases,
                "milestones": milestones,
                "metadata": metadata,
            }
        except Exception as exc:
            raise RuntimeError(f"Failed parsing plan markdown: {exc}") from exc
        finally:
            pass

    def __m_parse_summary_table(self, lines: list[str]) -> dict[str, dict[str, str]]:
        """Extract milestone overview statuses from the Markdown roadmap table."""
        status_by_label: dict[str, dict[str, str]] = {}
        try:
            for line in lines:
                row_match = self.__RE_TABLE_ROW.match(line.strip())
                if not row_match:
                    continue
                label = self.c_ToLabel(row_match.group("mark"))
                raw_status = row_match.group("status").strip()
                norm = self.__m_normalize_status(raw_status)
                status_by_label[label] = {
                    "title": Plan_Plain_Text(row_match.group("title")),
                    "focus": Plan_Plain_Text(row_match.group("focus")),
                    "status": norm,
                }
            return status_by_label
        except Exception:
            return status_by_label
        finally:
            pass

    @staticmethod
    def c_ToLabel(mark: str) -> str:
        """Return how a milestone is shown: M07 for number 7, or its name such as M-GUI."""
        try:
            return f"M{int(mark):02d}" if mark.isdigit() else mark
        except Exception as exc:
            raise ValueError(f"No milestone label for '{mark}': {exc}") from exc
        finally:
            pass

    def __m_normalize_status(self, raw_status: str) -> MilestoneStatus:
        """Map a status label to done / in_progress / pending; emoji decide before keywords."""
        result = MilestoneStatus.PENDING
        try:
            consts = ExtractorConstants
            ordered: tuple[tuple[tuple[str, ...], MilestoneStatus], ...] = (
                (consts.STATUS_PENDING_EMOJI, MilestoneStatus.PENDING),
                (consts.STATUS_PROGRESS_EMOJI, MilestoneStatus.IN_PROGRESS),
                (consts.STATUS_DONE_EMOJI, MilestoneStatus.DONE),
                (consts.STATUS_PROGRESS_KEYWORDS, MilestoneStatus.IN_PROGRESS),
                (consts.STATUS_DONE_KEYWORDS, MilestoneStatus.DONE),
            )
            for marks, status in ordered:
                if any(mark in raw_status for mark in marks):
                    result = status
                    return result
            return result
        except Exception:
            return MilestoneStatus.PENDING
        finally:
            pass

    def __m_parse_sections(
        self,
        lines: list[str],
        status_map: dict[str, dict[str, str]],
    ) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
        """Walk Markdown headings to extract phases, milestones, and deliverables."""
        phases: list[dict[str, object]] = []
        milestones: list[dict[str, object]] = []
        cur_phase_num = 1
        cur_milestone: dict[str, object] | None = None
        cur_task: dict[str, object] | None = None
        try:
            for raw in lines:
                line = raw.strip()
                if phase_match := self.__RE_PHASE.match(line):
                    cur_phase_num = int(phase_match.group("number"))
                    phases.append(self.c_PhaseRecord(phase_match))
                    cur_milestone = None
                    cur_task = None
                elif (goal_match := self.__RE_GOAL.match(line)) and phases and not cur_milestone:
                    phases[-1]["goal"] = Plan_Plain_Text(goal_match.group("goal"))
                elif milestone_match := self.__RE_MILESTONE.match(line):
                    cur_milestone = self.c_MilestoneRecord(
                        milestone_match, cur_phase_num, status_map
                    )
                    milestones.append(cur_milestone)
                    cur_task = None
                elif (task_match := self.__RE_TASK.match(line)) and cur_milestone:
                    cur_task = self.c_TaskRecord(task_match)
                    tasks_list = cur_milestone["tasks"]
                    if isinstance(tasks_list, list):
                        tasks_list.append(cur_task)
                elif (item_match := self.__RE_ITEM.match(raw)) and cur_task:
                    self.c_AddDeliverable(cur_task, item_match)
            return phases, milestones
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PhaseRecord(phase_match: re.Match[str]) -> dict[str, object]:
        """Return the record of a phase heading, without goal and milestones."""
        try:
            number = int(phase_match.group("number"))
            return {
                "id": f"phase-{number}",
                "number": number,
                "title": Plan_Plain_Text(phase_match.group("title")),
                "goal": "",
                "milestone_ids": [],
                "done_count": 0,
                "total_count": 0,
            }
        except Exception as exc:
            raise ValueError(f"Unreadable phase heading: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_MilestoneRecord(
        milestone_match: re.Match[str],
        phase_number: int,
        status_map: dict[str, dict[str, str]],
    ) -> dict[str, object]:
        """Return the record of a milestone heading, with focus and status of the table."""
        try:
            label = PlanMarkdownParser.c_ToLabel(milestone_match.group("mark"))
            meta = status_map.get(label, {})
            return {
                "id": label.lower(),
                "label": label,
                "phase_id": f"phase-{phase_number}",
                "title": Plan_Plain_Text(milestone_match.group("title")),
                "focus": meta.get("focus", ""),
                "status": meta.get("status", MilestoneStatus.PENDING),
                "tasks": [],
                "done_tasks": 0,
                "total_tasks": 0,
            }
        except Exception as exc:
            raise ValueError(f"Unreadable milestone heading: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_TaskRecord(task_match: re.Match[str]) -> dict[str, object]:
        """Return the record of a task heading, without its deliverables."""
        try:
            return {
                "id": task_match.group("task_id").strip(),
                "title": Plan_Plain_Text(task_match.group("title")),
                "done": 0,
                "total": 0,
                "deliverables": [],
            }
        except Exception as exc:
            raise ValueError(f"Unreadable task heading: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_AddDeliverable(task: dict[str, object], item_match: re.Match[str]) -> bool:
        """Add one checkbox line to its task and count it."""
        try:
            checked = item_match.group("mark").lower() == "x"
            deliverables = task["deliverables"]
            if isinstance(deliverables, list):
                text = Plan_Plain_Text(item_match.group("text"))
                deliverables.append({"done": checked, "text": text})
            task["total"] = int(str(task["total"])) + 1
            if checked:
                task["done"] = int(str(task["done"])) + 1
            return True
        except Exception as exc:
            raise ValueError(f"Unreadable task item: {exc}") from exc
        finally:
            pass

    def __m_attach_phase_rollups(
        self,
        phases: list[dict[str, object]],
        milestones: list[dict[str, object]],
    ) -> bool:
        """Compute per-milestone task counts and roll up status counts into phases."""
        try:
            phase_by_id = {str(phase["id"]): phase for phase in phases}
            for milestone in milestones:
                tasks_raw = milestone.get("tasks")
                tasks = tasks_raw if isinstance(tasks_raw, list) else []
                done = sum(
                    1
                    for task in tasks
                    if isinstance(task, dict)
                    and int(str(task.get("total", 0))) > 0
                    and int(str(task.get("done", 0))) == int(str(task.get("total", 0)))
                )
                milestone["done_tasks"] = done
                milestone["total_tasks"] = len(tasks)
                phase = phase_by_id.get(str(milestone["phase_id"]))
                if phase is not None:
                    milestone_ids = phase["milestone_ids"]
                    if isinstance(milestone_ids, list):
                        milestone_ids.append(milestone["id"])
                    phase["total_count"] = int(str(phase["total_count"])) + 1
                    if milestone.get("status") == MilestoneStatus.DONE:
                        phase["done_count"] = int(str(phase["done_count"])) + 1
            return True
        except Exception:
            return False
        finally:
            pass
