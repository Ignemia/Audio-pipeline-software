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

    def __init__(self, repo_root: Path | None = None) -> None:
        """Bind repository root directory."""
        try:
            self.__m_repo_root: Path = (
                repo_root.resolve()
                if repo_root is not None
                else Path(__file__).resolve().parents[3]
            )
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
                "project": "Simply Voice",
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
                m = self.__RE_TABLE_ROW.match(line.strip())
                if not m:
                    continue
                label = self.c_ToLabel(m.group("mark"))
                raw_status = m.group("status").strip()
                norm = self.__m_normalize_status(raw_status)
                status_by_label[label] = {
                    "title": Plan_Plain_Text(m.group("title")),
                    "focus": Plan_Plain_Text(m.group("focus")),
                    "status_label": raw_status,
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
                pm = self.__RE_PHASE.match(raw.strip())
                if pm:
                    cur_phase_num = int(pm.group("number"))
                    phases.append(
                        {
                            "id": f"phase-{cur_phase_num}",
                            "number": cur_phase_num,
                            "title": Plan_Plain_Text(pm.group("title")),
                            "goal": "",
                            "milestone_ids": [],
                            "done_count": 0,
                            "total_count": 0,
                        }
                    )
                    cur_milestone = None
                    cur_task = None
                    continue

                goal_match = self.__RE_GOAL.match(raw.strip())
                if goal_match and phases and cur_milestone is None:
                    phases[-1]["goal"] = Plan_Plain_Text(goal_match.group("goal"))
                    continue

                mm = self.__RE_MILESTONE.match(raw.strip())
                if mm:
                    label = self.c_ToLabel(mm.group("mark"))
                    meta = status_map.get(label, {})
                    cur_milestone = {
                        "id": label.lower(),
                        "label": label,
                        "phase_id": f"phase-{cur_phase_num}",
                        "title": Plan_Plain_Text(mm.group("title")),
                        "focus": meta.get("focus", ""),
                        "status": meta.get("status", MilestoneStatus.PENDING),
                        "status_label": meta.get("status_label", "Pending"),
                        "tasks": [],
                        "done_tasks": 0,
                        "total_tasks": 0,
                    }
                    milestones.append(cur_milestone)
                    cur_task = None
                    continue

                tm = self.__RE_TASK.match(raw.strip())
                if tm and cur_milestone is not None:
                    cur_task = {
                        "id": tm.group("task_id").strip(),
                        "title": Plan_Plain_Text(tm.group("title")),
                        "done": 0,
                        "total": 0,
                        "deliverables": [],
                    }
                    tasks_list = cur_milestone["tasks"]
                    if isinstance(tasks_list, list):
                        tasks_list.append(cur_task)
                    continue

                im = self.__RE_ITEM.match(raw)
                if im and cur_task is not None:
                    checked = im.group("mark").lower() == "x"
                    deliv = cur_task["deliverables"]
                    if isinstance(deliv, list):
                        deliv.append({"done": checked, "text": Plan_Plain_Text(im.group("text"))})
                    cur_task["total"] = int(str(cur_task["total"])) + 1
                    if checked:
                        cur_task["done"] = int(str(cur_task["done"])) + 1
            return phases, milestones
        except Exception:
            raise
        finally:
            pass

    def __m_attach_phase_rollups(
        self,
        phases: list[dict[str, object]],
        milestones: list[dict[str, object]],
    ) -> bool:
        """Compute per-milestone task counts and roll up status counts into phases."""
        try:
            phase_by_id = {str(p["id"]): p for p in phases}
            for ms in milestones:
                tasks_raw = ms.get("tasks")
                tasks = tasks_raw if isinstance(tasks_raw, list) else []
                done = sum(
                    1
                    for t in tasks
                    if isinstance(t, dict)
                    and int(str(t.get("total", 0))) > 0
                    and int(str(t.get("done", 0))) == int(str(t.get("total", 0)))
                )
                ms["done_tasks"] = done
                ms["total_tasks"] = len(tasks)
                p = phase_by_id.get(str(ms["phase_id"]))
                if p is not None:
                    mids = p["milestone_ids"]
                    if isinstance(mids, list):
                        mids.append(ms["id"])
                    p["total_count"] = int(str(p["total_count"])) + 1
                    if ms.get("status") == MilestoneStatus.DONE:
                        p["done_count"] = int(str(p["done_count"])) + 1
            return True
        except Exception:
            return False
        finally:
            pass
