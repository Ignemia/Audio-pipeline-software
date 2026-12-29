"""Parses POC_DEVELOPMENT_PLAN.md into the records of its phases, milestones and tasks."""

import re
from pathlib import Path

from tools.docs_extractor.deliverable import Deliverable
from tools.docs_extractor.enums import MilestoneStatus
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.milestone import Milestone
from tools.docs_extractor.phase import Phase
from tools.docs_extractor.plan_data import PlanData
from tools.docs_extractor.plan_markdown_parser.utils import Plan_Plain_Text
from tools.docs_extractor.plan_task import PlanTask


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
    __RE_ITEM: re.Pattern[str] = re.compile(r"^\s*[-*]\s+\[(?P<mark>[xX ])\]\s+(?P<text>.+)$")
    # a list line with a box of at most one character; "[a](url)" is a link, not a box
    __RE_BOX: re.Pattern[str] = re.compile(r"^\s*[-*]\s+\[[^\]]?\](?!\()")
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

    def m_parse_plan(self) -> PlanData:
        """Parse POC_DEVELOPMENT_PLAN.md and return its phases with milestones and tasks."""
        try:
            plan_path = self.__m_repo_root / ExtractorConstants.PLAN_MD_FILE
            if not plan_path.is_file():
                raise FileNotFoundError(f"{plan_path} is missing")
            lines = plan_path.read_text(encoding="utf-8").splitlines()
            table = self.__m_parse_summary_table(lines)
            before, sections = self.__m_split(lines, self.__RE_PHASE)
            if any(self.__RE_MILESTONE.match(line.strip()) for line in before):
                raise ValueError("a milestone stands before the first phase")
            return PlanData(
                tuple(self.__m_parse_phase(heading, body, table) for heading, body in sections)
            )
        except Exception as exc:
            raise RuntimeError(f"Failed parsing plan markdown: {exc}") from exc
        finally:
            pass

    def __m_split(
        self, lines: list[str], heading: re.Pattern[str]
    ) -> tuple[list[str], list[tuple[re.Match[str], list[str]]]]:
        """Return the lines before the first such heading, then each heading with its lines."""
        before: list[str] = []
        sections: list[tuple[re.Match[str], list[str]]] = []
        try:
            for line in lines:
                if match := heading.match(line.strip()):
                    sections.append((match, []))
                elif sections:
                    sections[-1][1].append(line)
                else:
                    before.append(line)
            return before, sections
        except Exception:
            raise
        finally:
            pass

    def __m_parse_summary_table(self, lines: list[str]) -> dict[str, tuple[str, MilestoneStatus]]:
        """Return focus and status of each milestone label from the overview table."""
        try:
            rows = [self.__RE_TABLE_ROW.match(line.strip()) for line in lines]
            return {
                self.c_ToLabel(row.group("mark")): (
                    Plan_Plain_Text(row.group("focus")),
                    self.__m_normalize_status(row.group("status").strip()),
                )
                for row in rows
                if row
            }
        except Exception:
            raise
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
            raise
        finally:
            pass

    def __m_parse_phase(
        self,
        heading: re.Match[str],
        body: list[str],
        table: dict[str, tuple[str, MilestoneStatus]],
    ) -> Phase:
        """Return a phase; its goal is the 'Goal:' line above its first milestone."""
        try:
            before, sections = self.__m_split(body, self.__RE_MILESTONE)
            goals = [goal for line in before if (goal := self.__RE_GOAL.match(line.strip()))]
            return Phase(
                m_number=int(heading.group("number")),
                m_title=Plan_Plain_Text(heading.group("title")),
                m_goal=Plan_Plain_Text(goals[-1].group("goal")) if goals else "",
                m_milestones=tuple(
                    self.__m_parse_milestone(milestone, lines, table)
                    for milestone, lines in sections
                ),
            )
        except Exception:
            raise
        finally:
            pass

    def __m_parse_milestone(
        self,
        heading: re.Match[str],
        body: list[str],
        table: dict[str, tuple[str, MilestoneStatus]],
    ) -> Milestone:
        """Return a milestone with its tasks, and with focus and status of the table."""
        try:
            label = self.c_ToLabel(heading.group("mark"))
            if label not in table:
                raise ValueError(f"milestone {label} has no row in the overview table")
            focus, status = table[label]
            _before, sections = self.__m_split(body, self.__RE_TASK)
            return Milestone(
                m_label=label,
                m_title=Plan_Plain_Text(heading.group("title")),
                m_focus=focus,
                m_status=status,
                m_tasks=tuple(self.__m_parse_task(task, lines) for task, lines in sections),
            )
        except Exception:
            raise
        finally:
            pass

    def __m_parse_task(self, heading: re.Match[str], body: list[str]) -> PlanTask:
        """Return a task with every checkbox line below its heading."""
        try:
            items = []
            for line in body:
                if item := self.__RE_ITEM.match(line):
                    items.append(item)
                elif self.__RE_BOX.match(line):
                    raise ValueError(f"checkbox line not understood: '{line.strip()}'")
            return PlanTask(
                m_id=heading.group("task_id").strip(),
                m_title=Plan_Plain_Text(heading.group("title")),
                m_deliverables=tuple(
                    Deliverable(item.group("mark") != " ", Plan_Plain_Text(item.group("text")))
                    for item in items
                ),
            )
        except Exception:
            raise
        finally:
            pass
