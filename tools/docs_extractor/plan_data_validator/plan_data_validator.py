"""Validates hand-authored milestone plan data (schema 1) used by the docs deck Plan tab."""

import json
from pathlib import Path
from typing import Any, ClassVar

from src.dsp_core import ServiceResult, StatusCode
from tools.docs_extractor.enums import (
    PlanChange,
    PlanRelationKind,
    PlanStatus,
    PlanStereotype,
    PlanTestStatus,
)
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.plan_shape_checker import PlanShapeChecker


class PlanDataValidator:
    """Checks plans/index.json and every plan document for schema and cross-references."""

    SCHEMA_VERSION: int = 1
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
        """Bind the repository root used to resolve plan and test file paths."""
        try:
            self.__m_root: Path = repo_root
        except Exception as exc:
            raise RuntimeError("Failed to initialize PlanDataValidator") from exc
        finally:
            pass

    def m_validate_all(self) -> ServiceResult[list[str]]:
        """Validate the index and each listed plan; an error result carries the errors as data."""
        try:
            deck_dir = self.__m_root / ExtractorConstants.DECK_DATA_REL
            index_name = ExtractorConstants.PLANS_INDEX_FILE
            index_path = deck_dir / ExtractorConstants.PLANS_SUBDIR / index_name
            if not index_path.is_file():
                missing = f"plan index missing: {index_path.as_posix()}"
                return ServiceResult.s_Err(missing, StatusCode.ERROR, [])
            index = json.loads(index_path.read_text(encoding="utf-8"))
            errors: list[str] = []
            if index.get("schema") != self.SCHEMA_VERSION:
                errors.append(f"{index_name}: schema must be {self.SCHEMA_VERSION}")
            tasks_by_milestone = self.__m_load_tasks()
            listed_files: set[str] = set()
            seen_tasks: set[tuple[str, str]] = set()
            for entry in index.get("plans", []):
                rel = str(entry.get("file", ""))
                listed_files.add(rel)
                path = deck_dir / rel
                if not path.is_file():
                    errors.append(f"{index_name}: missing plan file '{rel}'")
                    continue
                try:
                    doc = self.__m_read_doc(path)
                except (OSError, ValueError) as exc:
                    errors.append(f"{rel}: not readable: {exc}")
                    continue
                milestone_id = str(entry.get("milestone_id", ""))
                if doc.get("milestone_id") != milestone_id:
                    errors.append(f"{rel}: milestone_id does not match index entry")
                if tasks_by_milestone and milestone_id not in tasks_by_milestone:
                    errors.append(f"{rel}: unknown milestone '{milestone_id}'")
                elif tasks_by_milestone:
                    tasks = tasks_by_milestone[milestone_id]
                    errors.extend(f"{rel}: {err}" for err in self.__m_check_progress(doc, tasks))
                task_key = (milestone_id, str(doc.get("task_id", "")))
                if task_key in seen_tasks:
                    errors.append(f"{rel}: duplicate plan for {task_key[0]} task {task_key[1]}")
                seen_tasks.add(task_key)
                errors.extend(f"{rel}: {err}" for err in self.m_validate_doc(doc))
            for path in sorted(index_path.parent.glob("*.json")):
                rel = path.relative_to(deck_dir).as_posix()
                if path != index_path and rel not in listed_files:
                    errors.append(f"{index_name}: '{rel}' is not listed")
            if errors:
                invalid = f"plan data invalid: {len(errors)} errors"
                return ServiceResult.s_Err(invalid, StatusCode.ERROR, errors)
            return ServiceResult.s_Ok(errors)
        except Exception as exc:
            return ServiceResult.s_Err(f"plan data unreadable: {exc}", StatusCode.ERROR, [])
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
            if doc["schema"] != self.SCHEMA_VERSION:
                errors.append(f"schema must be {self.SCHEMA_VERSION}")
            if doc["status"] not in frozenset(PlanStatus):
                errors.append(f"unknown status '{doc['status']}'")
            source_md = str(doc["source_md"])
            if not source_md or not (self.__m_root / source_md).is_file():
                errors.append(f"source_md '{source_md}' does not exist")
            self.__m_check_research(doc["research"], errors)
            names = self.__m_check_classes(doc["classes"], errors)
            self.__m_check_relations(doc["relations"], names, errors)
            self.__m_check_sequences(doc["sequences"], names, errors)
            test_ids = self.__m_check_tests(doc["tests"], errors)
            self.__m_check_steps(doc["steps"], test_ids, errors)
            return errors
        except Exception as exc:
            return [f"malformed plan document: {exc}"]
        finally:
            pass

    def __m_read_doc(self, path: Path) -> dict[str, Any]:
        """Return the plan of a file; raise ValueError when it is no JSON object."""
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise ValueError("not a JSON object")
            return doc
        except Exception:
            raise
        finally:
            pass

    def __m_load_tasks(self) -> dict[str, dict[str, bool]]:
        """Return per milestone its task ids in order, True when every box of a task is ticked.

        The result is empty when milestones.json is absent.
        """
        try:
            deck_dir = self.__m_root / ExtractorConstants.DECK_DATA_REL
            path = deck_dir / ExtractorConstants.MILESTONES_FILE
            if not path.is_file():
                return {}
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                return {}
            return {
                str(item.get("id", "")): {
                    str(task["id"]): 0 < task["total"] == task["done"] for task in item["tasks"]
                }
                for item in data
            }
        except Exception:
            raise
        finally:
            pass

    def __m_check_progress(self, doc: dict[str, Any], tasks: dict[str, bool]) -> list[str]:
        """The plan names tasks of the roadmap and is done once all of them are ticked."""
        try:
            order = list(tasks)
            covered: list[str] = []
            for part in str(doc.get("task_id", "")).split("/"):
                first, _, last = part.partition("..")
                ends = (first, last or first)
                if not all(task_id in tasks for task_id in ends):
                    return [f"task '{part}' is not in the roadmap"]
                covered.extend(order[order.index(ends[0]) : order.index(ends[1]) + 1])
            if doc.get("status") != PlanStatus.DONE and all(tasks[one] for one in covered):
                return [f"status is '{doc.get('status')}', but every task of it is ticked"]
            return []
        except Exception:
            raise
        finally:
            pass

    def __m_check_research(self, research: list[dict[str, Any]], errors: list[str]) -> bool:
        """Every research reference carries a non-empty id, label and url string."""
        try:
            if not isinstance(research, list):
                errors.append("research must be a list")
                return False
            for ref in research:
                if not isinstance(ref, dict):
                    errors.append("research entry must be an object")
                    continue
                for key in self.RESEARCH_KEYS:
                    value = ref.get(key)
                    if not isinstance(value, str) or not value.strip():
                        errors.append(f"research '{ref.get('id')}': missing {key}")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_check_classes(self, classes: list[dict[str, Any]], errors: list[str]) -> set[str]:
        """Collect declared class names; flag duplicates and unknown stereotype/change values."""
        try:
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
            return names
        except Exception:
            raise
        finally:
            pass

    def __m_check_relations(
        self, relations: list[dict[str, Any]], names: set[str], errors: list[str]
    ) -> bool:
        """Every relation joins two declared classes with a known kind."""
        try:
            for rel in relations:
                src, dst = rel.get("src"), rel.get("dst")
                if src not in names or dst not in names:
                    errors.append(f"relation {src} -> {dst}: undeclared class")
                if rel.get("kind") not in frozenset(PlanRelationKind):
                    errors.append(f"relation {src} -> {dst}: unknown kind")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_check_sequences(
        self, sequences: list[dict[str, Any]], names: set[str], errors: list[str]
    ) -> bool:
        """Messages reference declared participants; participants are declared classes."""
        try:
            for seq in sequences:
                parts = set(seq.get("participants", []))
                for part in parts - names:
                    errors.append(f"sequence '{seq.get('id')}': undeclared participant '{part}'")
                for msg in seq.get("messages", []):
                    if msg.get("from") not in parts or msg.get("to") not in parts:
                        errors.append(f"sequence '{seq.get('id')}': message outside participants")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_check_tests(self, tests: list[dict[str, Any]], errors: list[str]) -> set[str]:
        """Collect test ids; a written test must point at an existing file."""
        try:
            ids: set[str] = set()
            for test in tests:
                tid = str(test.get("id", ""))
                if not tid or tid in ids:
                    errors.append(f"test id empty or duplicated: '{tid}'")
                ids.add(tid)
                if test.get("status") not in frozenset(PlanTestStatus):
                    errors.append(f"test '{tid}': unknown status")
                rel = str(test.get("file", ""))
                if test.get("status") == "written" and not (self.__m_root / rel).is_file():
                    errors.append(f"test '{tid}': file '{rel}' does not exist")
            return ids
        except Exception:
            raise
        finally:
            pass

    def __m_check_steps(
        self, steps: list[dict[str, Any]], test_ids: set[str], errors: list[str]
    ) -> bool:
        """Each step names known tests and relative, forward-slashed paths, each once."""
        try:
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
            return True
        except Exception:
            raise
        finally:
            pass
