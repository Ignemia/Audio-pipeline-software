"""Architecture test: docs/deck_data/plans/ plan data stays schema-valid and cross-referenced."""

import copy
import json
from pathlib import Path

from tools.docs_extractor import PlanDataValidator


class TestPlanData:
    """PlanDataValidator passes on the repository and rejects broken references."""

    REPO_ROOT: Path = Path(__file__).resolve().parents[2]
    M10_PLAN: str = "docs/deck_data/plans/m10.json"

    def m_load_m10(self) -> dict:
        """Load the committed M10 plan document."""
        try:
            return json.loads((self.REPO_ROOT / self.M10_PLAN).read_text(encoding="utf-8"))
        except Exception:
            raise
        finally:
            pass

    def test_repository_plan_data_is_valid(self) -> None:
        """Verify every indexed plan validates with zero errors."""
        try:
            result = PlanDataValidator(self.REPO_ROOT).m_validate_all()
            assert result.m_is_ok(), (result.m_get_message(), result.m_get_data())
        except Exception:
            raise
        finally:
            pass

    def test_broken_or_missing_plan_data_is_an_error_result(self, tmp_path: Path) -> None:
        """Errors in a plan and a missing index both make the result fail."""
        try:
            missing = PlanDataValidator(tmp_path).m_validate_all()
            assert missing.m_is_err() and "plan index missing" in missing.m_get_message()
            plans = tmp_path / "docs" / "deck_data" / "plans"
            plans.mkdir(parents=True)
            index = {"schema": 1, "plans": [{"milestone_id": "m01", "file": "plans/gone.json"}]}
            (plans / "index.json").write_text(json.dumps(index), encoding="utf-8")
            broken = PlanDataValidator(tmp_path).m_validate_all()
            assert broken.m_is_err()
            assert broken.m_get_data() == ["index.json: missing plan file 'plans/gone.json'"]
        except Exception:
            raise
        finally:
            pass

    def test_dangling_relation_is_rejected(self) -> None:
        """Verify a relation to an undeclared class is reported."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["relations"].append({"src": "Nope", "dst": "AlsoNope", "kind": "uses", "label": ""})
            errors = PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc)
            assert any("undeclared class" in err for err in errors)
        except Exception:
            raise
        finally:
            pass

    def test_missing_written_test_file_is_rejected(self) -> None:
        """Verify a 'written' test that points at a missing file is reported."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["tests"][0]["file"] = "tests/does_not_exist.py"
            errors = PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc)
            assert any("does not exist" in err for err in errors)
        except Exception:
            raise
        finally:
            pass

    def test_step_with_unknown_test_is_rejected(self) -> None:
        """Verify a step that names a test absent from tests[] is reported."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["steps"][0]["tests"].append("T-NOPE-99")
            errors = PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc)
            assert any("unknown test" in err for err in errors)
        except Exception:
            raise
        finally:
            pass

    def test_missing_source_md_is_rejected(self) -> None:
        """Verify a plan whose source_md file does not exist is reported."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["source_md"] = "docs/plans/does_not_exist.md"
            errors = PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc)
            assert any("source_md" in err for err in errors)
        except Exception:
            raise
        finally:
            pass

    def test_entries_the_page_cannot_show_are_rejected(self) -> None:
        """Verify a test among the steps, a method as text and an attribute as object fail."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["steps"].append(copy.deepcopy(doc["tests"][0]))
            doc["classes"][0]["methods"] = ["m_run"]
            doc["classes"][1]["attributes"] = [{"name": "m_index", "type": "int", "doc": ""}]
            errors = "\n".join(PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc))
            assert "files must be a list of texts" in errors
            assert "methods[0] must be an object, not 'm_run'" in errors
            assert "attributes must be a list of texts" in errors
        except Exception:
            raise
        finally:
            pass

    def test_malformed_research_entry_is_rejected(self) -> None:
        """Verify a research reference without a url is reported."""
        try:
            doc = copy.deepcopy(self.m_load_m10())
            doc["research"].append({"id": "X-1", "label": "No url"})
            errors = PlanDataValidator(self.REPO_ROOT).m_validate_doc(doc)
            assert any("missing url" in err for err in errors)
        except Exception:
            raise
        finally:
            pass

