"""Checks one hand-authored plan document (schema 1) of the docs deck Plan tab."""

from pathlib import Path
from typing import Any, ClassVar

from tools.docs_extractor.enums import (
    PlanChange,
    PlanRelationKind,
    PlanStatus,
    PlanStereotype,
    PlanTestStatus,
)
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.plan_shape_checker import PlanShapeChecker


class PlanDocumentValidator:
    """Checks one plan document for schema and cross-references."""

    RESEARCH_KEYS: ClassVar[tuple[str, ...]] = ("id", "label", "url")
    REQUIRED_KEYS: ClassVar[tuple[str, ...]] = (
        "schema",
        "milestone_id",
        "task_id",
        "version",
        "status",
        "title",
        "summary",
        "source_md",
        "research",
        "classes",
        "relations",
        "sequences",
        "steps",
        "tests",
        "decisions",
    )

    def __init__(self, repo_root: Path) -> None:
        """Bind the repository root used to resolve source and test file paths."""
        try:
            self.__m_root: Path = repo_root
        except Exception as exc:
            raise RuntimeError("Failed to initialize PlanDocumentValidator") from exc
        finally:
            pass

    def m_validate_doc(self, doc: dict[str, Any]) -> list[str]:
        """Return every schema or cross-reference error in one plan document."""
        try:
            errors = [f"missing key '{key}'" for key in self.REQUIRED_KEYS if key not in doc]
            if not errors:
                errors = PlanShapeChecker().m_check(doc)
            if errors:
                return errors
            if doc["schema"] != ExtractorConstants.PLAN_SCHEMA_VERSION:
                errors.append(f"schema must be {ExtractorConstants.PLAN_SCHEMA_VERSION}")
            if doc["status"] not in frozenset(PlanStatus):
                errors.append(f"unknown status '{doc['status']}'")
            source_md = str(doc["source_md"])
            if not source_md or not (self.__m_root / source_md).is_file():
                errors.append(f"source_md '{source_md}' does not exist")
            names = {str(cls.get("name", "")) for cls in doc["classes"]}
            test_ids = {str(test.get("id", "")) for test in doc["tests"]}
            errors.extend(self.__m_check_research(doc["research"]))
            errors.extend(self.__m_check_classes(doc["classes"]))
            errors.extend(self.__m_check_relations(doc["relations"], names))
            errors.extend(self.__m_check_sequences(doc["sequences"], names))
            errors.extend(self.__m_check_tests(doc["tests"]))
            errors.extend(self.__m_check_steps(doc["steps"], test_ids))
            return errors
        except Exception as exc:
            return [f"malformed plan document: {exc}"]
        finally:
            pass

    def __m_check_research(self, research: list[dict[str, Any]]) -> list[str]:
        """Every research reference carries a non-empty id, label and url string."""
        try:
            if not isinstance(research, list):
                return ["research must be a list"]
            errors: list[str] = []
            for ref in research:
                if not isinstance(ref, dict):
                    errors.append("research entry must be an object")
                    continue
                for key in self.RESEARCH_KEYS:
                    value = ref.get(key)
                    if not isinstance(value, str) or not value.strip():
                        errors.append(f"research '{ref.get('id')}': missing {key}")
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_classes(self, classes: list[dict[str, Any]]) -> list[str]:
        """Flag empty or duplicated class names and unknown stereotype/change values."""
        try:
            errors: list[str] = []
            names: set[str] = set()
            for cls in classes:
                name = str(cls.get("name", ""))
                if not name or name in names:
                    errors.append(f"class name empty or duplicated: '{name}'")
                names.add(name)
                if cls.get("stereotype") not in frozenset(PlanStereotype):
                    errors.append(f"class '{name}': unknown stereotype")
                if cls.get("change") not in frozenset(PlanChange):
                    errors.append(f"class '{name}': unknown change kind")
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_relations(
        self, relations: list[dict[str, Any]], names: set[str]
    ) -> list[str]:
        """Every relation joins two declared classes with a known kind."""
        try:
            errors: list[str] = []
            for rel in relations:
                src, dst = rel.get("src"), rel.get("dst")
                if src not in names or dst not in names:
                    errors.append(f"relation {src} -> {dst}: undeclared class")
                if rel.get("kind") not in frozenset(PlanRelationKind):
                    errors.append(f"relation {src} -> {dst}: unknown kind")
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_sequences(
        self, sequences: list[dict[str, Any]], names: set[str]
    ) -> list[str]:
        """Messages reference declared participants; participants are declared classes."""
        try:
            errors: list[str] = []
            for seq in sequences:
                parts = set(seq.get("participants", []))
                for part in parts - names:
                    errors.append(f"sequence '{seq.get('id')}': undeclared participant '{part}'")
                for msg in seq.get("messages", []):
                    if msg.get("from") not in parts or msg.get("to") not in parts:
                        errors.append(f"sequence '{seq.get('id')}': message outside participants")
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_tests(self, tests: list[dict[str, Any]]) -> list[str]:
        """Flag empty or duplicated test ids; a written test points at an existing file."""
        try:
            errors: list[str] = []
            ids: set[str] = set()
            for test in tests:
                tid = str(test.get("id", ""))
                if not tid or tid in ids:
                    errors.append(f"test id empty or duplicated: '{tid}'")
                ids.add(tid)
                if test.get("status") not in frozenset(PlanTestStatus):
                    errors.append(f"test '{tid}': unknown status")
                rel = str(test.get("file", ""))
                is_written = test.get("status") == PlanTestStatus.WRITTEN
                if is_written and not (self.__m_root / rel).is_file():
                    errors.append(f"test '{tid}': file '{rel}' does not exist")
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_steps(self, steps: list[dict[str, Any]], test_ids: set[str]) -> list[str]:
        """Each step names known tests and relative, forward-slashed paths, each once."""
        try:
            errors: list[str] = []
            for step in steps:
                sid = step.get("id")
                for tid in step.get("tests", []):
                    if tid not in test_ids:
                        errors.append(f"step '{sid}': unknown test '{tid}'")
                for rel in step.get("files", []):
                    if not rel or "\\" in rel or rel.startswith("/") or ".." in rel:
                        errors.append(f"step '{sid}': malformed path '{rel}'")
                for named in (step.get("files", []), step.get("tests", [])):
                    for twice in sorted({one for one in named if named.count(one) > 1}):
                        errors.append(f"step '{sid}': '{twice}' is named twice")
            return errors
        except Exception:
            raise
        finally:
            pass
