"""PlanMarkdownParser: roadmap status mapping and uncapped deliverable lists."""

from pathlib import Path

import pytest

from tools.docs_extractor import PlanMarkdownParser, RoadmapBundleBuilder
from tools.docs_extractor.plan_markdown_parser.utils import Plan_Plain_Text

YELLOW = "\U0001f7e1"
GREEN = "\U0001f7e2"
WHITE = "\u26aa"


class TestPlanMarkdownParser:
    """A yellow marker wins over 'Implemented'; deliverables are never truncated."""

    @staticmethod
    def c_WritePlan(root: Path, deliverables: int) -> bool:
        """Write a minimal three-milestone POC plan into root and return True."""
        try:
            items = "\n".join(f"- [x] Item {i}" for i in range(deliverables))
            text = "\n".join(
                [
                    "| Phase | # | Milestone | Focus | Status |",
                    "| :--- | :- | :--- | :--- | :--- |",
                    f"| **Phase 1: P** | **01** | A | fa | {GREEN} Completed |",
                    f"| **Phase 1** | **02** | B | fb | {YELLOW} 2-001 Implemented (manual) |",
                    f"| **Phase 1** | **03** | C | fc | {WHITE} Pending |",
                    f"| **Phase 1** | **04** | D | fd | {GREEN} Done (Partial A/B pending) |",
                    "# PHASE 1: P",
                    "## MILESTONE 01: A",
                    "### Task 1-001: First",
                    items,
                    "## MILESTONE 02: B",
                    "## MILESTONE 03: C",
                    "## MILESTONE 04: D",
                ]
            )
            (root / "POC_DEVELOPMENT_PLAN.md").write_text(text, encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    def test_status_markers_map_to_normalized_status(self, tmp_path: Path) -> None:
        """Green -> done, yellow 'Implemented' -> in_progress, white -> pending."""
        try:
            assert self.c_WritePlan(tmp_path, 1)
            data = PlanMarkdownParser(tmp_path).m_parse_plan()
            milestones = RoadmapBundleBuilder().m_build_milestones(data)
            statuses = {str(m["id"]): m["status"] for m in milestones}
            assert statuses == {
                "m01": "done",
                "m02": "in_progress",
                "m03": "pending",
                "m04": "done",
            }
        except Exception:
            raise
        finally:
            pass

    def test_a_milestone_may_have_a_name_instead_of_a_number(self, tmp_path: Path) -> None:
        """M-GUI gets its own id, label, status and tasks, in the order of the file."""
        try:
            assert self.c_WritePlan(tmp_path, 1)
            plan = tmp_path / "POC_DEVELOPMENT_PLAN.md"
            row = f"| **Phase 1** | **M-GUI** | G | fg | {YELLOW} Review pending |\n"
            section = "\n## MILESTONE M-GUI: G\n### Task GUI-001: Look\n- [x] Done"
            plan.write_text(row + plan.read_text(encoding="utf-8") + section, encoding="utf-8")
            data = PlanMarkdownParser(tmp_path).m_parse_plan()
            milestones = data.m_phases[0].m_milestones
            assert [m.m_label for m in milestones] == ["M01", "M02", "M03", "M04", "M-GUI"]
            assert milestones[-1].m_tasks[0].m_id == "GUI-001"
            named = RoadmapBundleBuilder().m_build_milestones(data)[-1]
            assert (named["id"], named["status"], named["focus"]) == ("m-gui", "in_progress", "fg")
            tasks = named["tasks"]
            assert isinstance(tasks, list) and [(t["done"], t["total"]) for t in tasks] == [(1, 1)]
            phase = RoadmapBundleBuilder().m_build_phases(data)[0]
            all_milestones = RoadmapBundleBuilder().m_build_milestones(data)
            of_phase = [m["id"] for m in all_milestones if m["phase_id"] == phase["id"]]
            assert of_phase == ["m01", "m02", "m03", "m04", "m-gui"]
            assert phase["total_count"] == 5
        except Exception:
            raise
        finally:
            pass

    def test_a_phase_goal_is_read_from_its_goal_line(self, tmp_path: Path) -> None:
        """The goal is the 'Goal:' line under the phase heading, not a copy of the title."""
        try:
            assert self.c_WritePlan(tmp_path, 1)
            plan = tmp_path / "POC_DEVELOPMENT_PLAN.md"
            text = plan.read_text(encoding="utf-8")
            assert PlanMarkdownParser(tmp_path).m_parse_plan().m_phases[0].m_goal == ""
            goal_line = "# PHASE 1: P\n\nGoal: A clear voice."
            plan.write_text(text.replace("# PHASE 1: P", goal_line), encoding="utf-8")
            phase = PlanMarkdownParser(tmp_path).m_parse_plan().m_phases[0]
            assert (phase.m_title, phase.m_goal) == ("P", "A clear voice.")
        except Exception:
            raise
        finally:
            pass

    def test_formulas_become_plain_characters_outside_code(self) -> None:
        """A $...$ formula is turned into characters; a dollar inside a code span stays."""
        try:
            text = r"$5\text{ ms}$ fade, $\le 32$ and $45^\circ$ in `$HOME` $\to$ `$PATH`"
            expected = "5 ms fade, \u2264 32 and 45\u00b0 in `$HOME` \u2192 `$PATH`"
            assert Plan_Plain_Text(text) == expected
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_roadmap_is_an_error(self, tmp_path: Path) -> None:
        """Without the file there is no empty roadmap that would overwrite the deck."""
        try:
            with pytest.raises(RuntimeError, match=r"POC_DEVELOPMENT_PLAN\.md is missing"):
                PlanMarkdownParser(tmp_path).m_parse_plan()
        except Exception:
            raise
        finally:
            pass

    def test_a_milestone_without_a_table_row_is_an_error(self, tmp_path: Path) -> None:
        """A heading that the overview table does not name must not become 'pending'."""
        try:
            assert self.c_WritePlan(tmp_path, 1)
            plan = tmp_path / "POC_DEVELOPMENT_PLAN.md"
            text = plan.read_text(encoding="utf-8") + "\n## MILESTONE 05: E"
            plan.write_text(text, encoding="utf-8")
            with pytest.raises(RuntimeError, match="milestone M05 has no row"):
                PlanMarkdownParser(tmp_path).m_parse_plan()
        except Exception:
            raise
        finally:
            pass

    def test_a_capital_cross_ticks_and_an_unknown_box_is_an_error(self, tmp_path: Path) -> None:
        """'[X]' counts as done; '[~]' must not vanish from the deck; a link is no box."""
        try:
            assert self.c_WritePlan(tmp_path, 1)
            plan = tmp_path / "POC_DEVELOPMENT_PLAN.md"
            text = plan.read_text(encoding="utf-8").replace("- [x]", "- [X]")
            plan.write_text(text.replace("Item 0", "Item 0\n- [a](b) link"), encoding="utf-8")
            data = PlanMarkdownParser(tmp_path).m_parse_plan()
            tasks = RoadmapBundleBuilder().m_build_milestones(data)[0]["tasks"]
            assert isinstance(tasks, list) and (tasks[0]["total"], tasks[0]["done"]) == (1, 1)
            plan.write_text(text.replace("- [X]", "- [~]"), encoding="utf-8")
            with pytest.raises(RuntimeError, match="checkbox line not understood"):
                PlanMarkdownParser(tmp_path).m_parse_plan()
        except Exception:
            raise
        finally:
            pass

    def test_deliverables_are_not_truncated(self, tmp_path: Path) -> None:
        """A task with 20 checkbox items keeps all 20 deliverables."""
        try:
            assert self.c_WritePlan(tmp_path, 20)
            data = PlanMarkdownParser(tmp_path).m_parse_plan()
            assert len(data.m_phases[0].m_milestones[0].m_tasks[0].m_deliverables) == 20
            tasks = RoadmapBundleBuilder().m_build_milestones(data)[0]["tasks"]
            assert isinstance(tasks, list) and tasks[0]["total"] == 20
        except Exception:
            raise
        finally:
            pass
