"""The documentation deck can be generated from the code, and its tracked data is current."""

import json
from pathlib import Path

from tools.docs_extractor import (
    DeckBundleWriter,
    PlanMarkdownParser,
    PythonAstScanner,
)


class TestDocsExtractorSync:
    """The bundles are not in git, so the generator itself is checked on the whole project."""

    REPO_ROOT: Path = Path(__file__).resolve().parents[2]

    def test_every_class_gets_its_place_and_flowcharts(self, tmp_path: Path) -> None:
        """The generator writes one flowchart file per class with all its methods, and no more."""
        try:
            files = PythonAstScanner(self.REPO_ROOT).m_scan()
            plan_data = PlanMarkdownParser(self.REPO_ROOT).m_parse_plan()
            writer = DeckBundleWriter(tmp_path)
            assert writer.m_check_bundles(files, plan_data) == []
            assert writer.m_write_bundles(files, plan_data)
            deck_data = tmp_path / "docs" / "deck_data"
            classes = [record for file in files for record in file.m_classes]
            assert len(classes) > 500, "the scan found the project"
            for record in classes:
                chart = deck_data / "cfg" / f"{record.m_class_id}.json"
                methods = json.loads(chart.read_text(encoding="utf-8"))["methods"]
                assert set(methods) == {method.m_name for method in record.m_methods}
            assert len(list((deck_data / "cfg").iterdir())) == len(classes)
            metadata = json.loads((deck_data / "metadata.json").read_text(encoding="utf-8"))
            assert metadata["edge_count"] > 0 and metadata["milestone_count"] > 0
            generated = {"cfg", "uml.bundle.json", "modules.bundle.json", "metadata.json"}
            assert {path.name for path in deck_data.iterdir()} == generated
        except Exception:
            raise
        finally:
            pass

    def test_milestones_and_phases_match_poc_plan(self) -> None:
        """Verify phases.json and milestones.json equal a fresh parse of POC_DEVELOPMENT_PLAN.md."""
        try:
            plan_data = PlanMarkdownParser(self.REPO_ROOT).m_parse_plan()
            drifts = DeckBundleWriter(self.REPO_ROOT).m_verify_plan_sync(plan_data)
            assert drifts == [], (
                "phases/milestones drifted from the POC plan; run "
                "`py tools/docs_extractor/__init__.py`:\n" + "\n".join(drifts)
            )
        except Exception:
            raise
        finally:
            pass
