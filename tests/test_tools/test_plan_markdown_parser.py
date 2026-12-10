"""PlanMarkdownParser: roadmap status mapping and uncapped deliverable lists."""

from pathlib import Path

from tools.docs_extractor import PlanMarkdownParser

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
            milestones = data["milestones"]
            assert isinstance(milestones, list)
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

    def test_deliverables_are_not_truncated(self, tmp_path: Path) -> None:
        """A task with 20 checkbox items keeps all 20 deliverables."""
        try:
            assert self.c_WritePlan(tmp_path, 20)
            data = PlanMarkdownParser(tmp_path).m_parse_plan()
            milestones = data["milestones"]
            assert isinstance(milestones, list)
            task = milestones[0]["tasks"][0]
            assert task["total"] == 20
            assert len(task["deliverables"]) == 20
        except Exception:
            raise
        finally:
            pass
