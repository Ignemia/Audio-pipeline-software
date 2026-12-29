"""Checks that the classes, methods and tests a finished plan names stand in the code."""

import ast
from pathlib import Path
from typing import Any

from tools.docs_extractor.enums import PlanTestStatus
from tools.docs_extractor.extractor_constants import ExtractorConstants


class PlanNameChecker:
    """Compares the names in a plan with the files it points at.

    Python files are read as code. Of any other file only its presence is checked, because the
    Vue and TypeScript sources have no parser here.
    """

    def __init__(self, repo_root: Path) -> None:
        """Bind the repository root used to resolve the paths of the plan."""
        try:
            self.__m_root: Path = repo_root
            self.__m_trees: dict[Path, ast.Module] = {}
            self.__m_class_files: dict[str, Path] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize PlanNameChecker") from exc
        finally:
            pass

    def m_check(self, doc: dict[str, Any]) -> list[str]:
        """Return one error for each class, method or written test that is not where it is said."""
        try:
            errors = [error for cls in doc["classes"] for error in self.__m_check_class(cls)]
            errors.extend(error for test in doc["tests"] for error in self.__m_check_test(test))
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_class(self, cls: dict[str, Any]) -> list[str]:
        """The file of a class exists and holds it, and it or a base has each method."""
        try:
            name, module = str(cls["name"]), str(cls["module"])
            path = self.__m_root / module
            if not path.is_file():
                return [f"class '{name}': file '{module}' does not exist"]
            if path.suffix != ExtractorConstants.PYTHON_SUFFIX:
                return []
            node = self.__m_find_class(path, name)
            if node is None:
                return [f"class '{name}' is not in '{module}'"]
            known = self.__m_method_names(node, set())
            return [
                f"class '{name}' has no method '{method['name']}'"
                for method in cls["methods"]
                if method["name"] not in known
            ]
        except Exception:
            raise
        finally:
            pass

    def __m_check_test(self, test: dict[str, Any]) -> list[str]:
        """A written Python test is a function of its file; a missing file is told elsewhere."""
        try:
            name, rel = str(test["name"]), str(test["file"])
            path = self.__m_root / rel
            if (
                test["status"] != PlanTestStatus.WRITTEN
                or path.suffix != ExtractorConstants.PYTHON_SUFFIX
                or not path.is_file()
            ):
                return []
            functions = {
                node.name
                for node in ast.walk(self.__m_read(path))
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            return [] if name in functions else [f"test '{test['id']}': no '{name}' in '{rel}'"]
        except Exception:
            raise
        finally:
            pass

    def __m_read(self, path: Path) -> ast.Module:
        """Return the parsed file; each file is parsed once."""
        try:
            tree = self.__m_trees.get(path)
            if tree is None:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.as_posix())
                self.__m_trees[path] = tree
            return tree
        except Exception:
            raise
        finally:
            pass

    def __m_find_class(self, path: Path, name: str) -> ast.ClassDef | None:
        """Return a class of the file, or nothing when it has none of that name."""
        try:
            for node in self.__m_read(path).body:
                if isinstance(node, ast.ClassDef) and node.name == name:
                    return node
            return None
        except Exception:
            raise
        finally:
            pass

    def __m_method_names(self, node: ast.ClassDef, seen: set[str]) -> set[str]:
        """Return the methods of a class and of its bases in this repository."""
        try:
            seen.add(node.name)
            names = {
                item.name
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            for base in node.bases:
                # A generic base such as Service[int] is the class before the bracket.
                target = base.value if isinstance(base, ast.Subscript) else base
                base_name = ast.unparse(target).rpartition(".")[2]
                path = self.__m_file_of(base_name)
                found = self.__m_find_class(path, base_name) if path is not None else None
                if found is not None and base_name not in seen:
                    names |= self.__m_method_names(found, seen)
            return names
        except Exception:
            raise
        finally:
            pass

    def __m_file_of(self, class_name: str) -> Path | None:
        """Return the file of a class: every class has a file of its own name."""
        try:
            if not self.__m_class_files:
                self.__m_class_files = {
                    path.stem.replace("_", ""): path
                    for scan_dir in ExtractorConstants.SCAN_DIRS
                    for path in (self.__m_root / scan_dir).rglob("*.py")
                    if path.stem == path.parent.name
                }
            return self.__m_class_files.get(class_name.lower())
        except Exception:
            raise
        finally:
            pass
