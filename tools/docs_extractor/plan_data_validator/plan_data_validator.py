"""Validates hand-authored milestone plan data (schema 1) used by the docs deck Plan tab."""

import json
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.docs_extractor.enums import PlanStatus
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.plan_document_validator import PlanDocumentValidator
from tools.docs_extractor.plan_name_checker import PlanNameChecker


class PlanDataValidator:
    """Checks plans/index.json against the plan folder, each plan and the roadmap."""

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
            version = ExtractorConstants.PLAN_SCHEMA_VERSION
            if index.get("schema") != version:
                errors.append(f"{index_name}: schema must be {version}")
            tasks_by_milestone = self.__m_load_tasks()
            listed_files: set[str] = set()
            seen_tasks: set[tuple[str, str]] = set()
            documents = PlanDocumentValidator(self.__m_root)
            names = PlanNameChecker(self.__m_root)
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
                doc_errors = documents.m_validate_doc(doc)
                if not doc_errors:
                    doc_errors = self.__m_check_names(names, doc, rel)
                errors.extend(f"{rel}: {err}" for err in doc_errors)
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

    def __m_check_names(self, names: PlanNameChecker, doc: dict[str, Any], rel: str) -> list[str]:
        """A finished plan names what is in the code, unless it is listed as one that lags."""
        try:
            if doc["status"] != PlanStatus.DONE:
                return []
            errors = names.m_check(doc)
            if rel not in ExtractorConstants.PLANS_WITH_OLD_NAMES:
                return errors
            return [] if errors else ["its names are right, so take it out of PLANS_WITH_OLD_NAMES"]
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
