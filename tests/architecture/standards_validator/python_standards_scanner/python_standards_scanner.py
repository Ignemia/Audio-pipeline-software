"""Python AST standards scanner verifying layout, line limits, naming, returns, and control flow."""

import ast
import re
from pathlib import Path

from tests.architecture.standards_validator.python_naming_scanner import PythonNamingScanner
from tests.architecture.standards_validator.python_standards_scanner.utils import (
    Ast_Check_Try_Except_Finally,
    Ast_Has_Decorator,
    Ast_Has_Docstring,
    Ast_Is_Enum_Class,
    Naming_To_Snake_Case,
)
from tests.architecture.standards_validator.standards_config import (
    StandardsConfig,
    StandardsRuleId,
    ViolationSeverity,
)
from tests.architecture.standards_validator.standards_violation import StandardsViolation


class PythonStandardsScanner:
    """Scans Python files against Simply Voice's strict OOP & control-flow standards."""

    __RE_STATIC: re.Pattern[str] = re.compile(r"^s_[A-Z][A-Za-z0-9]*$")
    __RE_CLASS_STATIC: re.Pattern[str] = re.compile(r"^c_[A-Z][A-Za-z0-9]*$")
    __RE_MEMBER: re.Pattern[str] = re.compile(r"^m_[a-z][a-z0-9_]*$")
    __RE_PRIV_MEMBER: re.Pattern[str] = re.compile(r"^__m_[a-z][a-z0-9_]*$")
    __RE_UTIL_FN: re.Pattern[str] = re.compile(r"^[A-Z][a-z0-9]*(?:_[A-Z0-9][a-z0-9]*)+$")

    def __init__(self, repo_root: Path | None = None) -> None:
        """Initialize scanner anchored at repository root."""
        try:
            self.__m_naming_scanner: PythonNamingScanner = PythonNamingScanner()
            self.__m_repo_root: Path = (
                repo_root.resolve()
                if repo_root is not None
                else StandardsConfig.s_GetRepoRoot()
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize PythonStandardsScanner") from exc
        finally:
            pass

    def m_scan_roots(self, rel_roots: tuple[str, ...]) -> list[StandardsViolation]:
        """Scan all Python files under rel_roots and return violations."""
        violations: list[StandardsViolation] = []
        try:
            if not rel_roots:
                return violations
            for rel in rel_roots:
                target = self.__m_repo_root / rel
                if not target.exists():
                    continue
                if target.is_file() and target.suffix == ".py":
                    violations.extend(self.m_scan_file(target))
                elif target.is_dir():
                    for py_file in sorted(target.rglob("*.py")):
                        violations.extend(self.m_scan_file(py_file))
            return violations
        except Exception as exc:
            raise RuntimeError(f"Root scan failed: {exc}") from exc
        finally:
            pass

    def m_scan_file(self, py_path: Path) -> list[StandardsViolation]:
        """Scan one Python file and return all detected violations."""
        violations: list[StandardsViolation] = []
        try:
            if not py_path.is_file():
                return violations
            rel_str = py_path.relative_to(self.__m_repo_root).as_posix()
            text = py_path.read_text(encoding="utf-8")
            line_count = len(text.splitlines())
            if line_count > StandardsConfig.HARD_PY_LINES:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.LINE_LIMIT,
                        ViolationSeverity.ERROR,
                        rel_str,
                        line_count,
                        f"File has {line_count} lines (hard limit {StandardsConfig.HARD_PY_LINES})",
                    )
                )
            elif line_count > StandardsConfig.SOFT_PY_LINES:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.LINE_LIMIT,
                        ViolationSeverity.WARNING,
                        rel_str,
                        line_count,
                        f"File has {line_count} lines "
                        f"(soft target {StandardsConfig.SOFT_PY_LINES})",
                    )
                )
            tree = ast.parse(text, filename=rel_str)
            self.__m_check_layout(py_path, rel_str, tree, violations)
            self.__m_check_functions(rel_str, tree, violations)
            violations.extend(self.__m_naming_scanner.m_scan(rel_str, tree))
            return violations
        except SyntaxError as exc:
            rel_str = py_path.as_posix()
            violations.append(
                StandardsViolation(
                    StandardsRuleId.CONTROL_FLOW,
                    ViolationSeverity.ERROR,
                    rel_str,
                    exc.lineno or 1,
                    f"SyntaxError: {exc.msg}",
                )
            )
            return violations
        finally:
            pass

    def __m_check_layout(
        self,
        py_path: Path,
        rel_str: str,
        tree: ast.Module,
        violations: list[StandardsViolation],
    ) -> bool:
        """Validate directory-per-class and one-class-per-file rules."""
        ok: bool = True
        try:
            top_classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
            non_enum = [c for c in top_classes if not Ast_Is_Enum_Class(c)]
            fname = py_path.name
            if fname in ("__init__.py", "__main__.py"):
                if top_classes:
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.ONE_CLASS_PER_FILE,
                            ViolationSeverity.ERROR,
                            rel_str,
                            top_classes[0].lineno,
                            f"{fname} must not declare classes",
                        )
                    )
                    ok = False
                return ok
            if fname == "enums.py":
                if non_enum:
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.ONE_CLASS_PER_FILE,
                            ViolationSeverity.ERROR,
                            rel_str,
                            non_enum[0].lineno,
                            "enums.py may only declare Enum subclasses",
                        )
                    )
                    ok = False
                return ok
            if fname in StandardsConfig.s_GetAllowedSupportingFiles():
                if non_enum:
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.ONE_CLASS_PER_FILE,
                            ViolationSeverity.ERROR,
                            rel_str,
                            non_enum[0].lineno,
                            f"Supporting file {fname} must not hold classes "
                            f"unless split to own dir",
                        )
                    )
                    ok = False
                return ok
            if fname == "main.py" or fname.startswith("test_"):
                if len(non_enum) > 1:
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.ONE_CLASS_PER_FILE,
                            ViolationSeverity.ERROR,
                            rel_str,
                            non_enum[1].lineno,
                            f"Expected <= 1 class in {fname}, found {len(non_enum)}",
                        )
                    )
                    ok = False
                return ok
            if len(non_enum) != 1:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.ONE_CLASS_PER_FILE,
                        ViolationSeverity.ERROR,
                        rel_str,
                        non_enum[1].lineno if len(non_enum) > 1 else 1,
                        f"Expected exactly 1 class in {fname}, found {len(non_enum)}",
                    )
                )
                return False
            expected = Naming_To_Snake_Case(non_enum[0].name)
            if py_path.stem != expected or py_path.parent.name != expected:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.DIR_PER_CLASS,
                        ViolationSeverity.ERROR,
                        rel_str,
                        non_enum[0].lineno,
                        f"Class {non_enum[0].name} must live at {expected}/{expected}.py",
                    )
                )
                ok = False
            return ok
        except Exception:
            return False
        finally:
            pass

    def __m_check_functions(
        self,
        rel_str: str,
        tree: ast.Module,
        violations: list[StandardsViolation],
    ) -> bool:
        """Validate naming, return annotations, docstrings, and try/except/finally."""
        ok: bool = True
        try:
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not self.__m_validate_function(rel_str, node, None, violations):
                        ok = False
                elif isinstance(node, ast.ClassDef) and not Ast_Is_Enum_Class(node):
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not (
                            self.__m_validate_function(rel_str, item, node, violations)
                        ):
                            ok = False
            return ok
        except Exception:
            return False
        finally:
            pass

    def __m_validate_function(
        self,
        rel_str: str,
        func_node: ast.FunctionDef | ast.AsyncFunctionDef,
        cls_node: ast.ClassDef | None,
        violations: list[StandardsViolation],
    ) -> bool:
        """Check naming, return type, docstring, and control flow for one function/method."""
        is_valid: bool = True
        try:
            name = func_node.name
            is_dunder = name.startswith("__") and name.endswith("__")
            is_exempt = is_dunder or (
                cls_node is not None and name in StandardsConfig.s_GetLibraryNames(cls_node)
            )
            if cls_node is None:
                if not name.startswith("test_") and not self.__RE_UTIL_FN.match(name):
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.NAMING_CONVENTION,
                            ViolationSeverity.ERROR,
                            rel_str,
                            func_node.lineno,
                            f"Top-level function '{name}' must use Capital_Snake_Case",
                        )
                    )
                    is_valid = False
            elif not is_exempt and not name.startswith("test_"):
                if Ast_Has_Decorator(func_node, "staticmethod"):
                    if not (
                        self.__RE_STATIC.match(name) or self.__RE_CLASS_STATIC.match(name)
                    ):
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.NAMING_CONVENTION,
                                ViolationSeverity.ERROR,
                                rel_str,
                                func_node.lineno,
                                f"Static method '{name}' must use "
                                f"s_UpperCamelCase or c_UpperCamelCase",
                            )
                        )
                        is_valid = False
                elif Ast_Has_Decorator(func_node, "classmethod"):
                    if not self.__RE_CLASS_STATIC.match(name):
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.NAMING_CONVENTION,
                                ViolationSeverity.ERROR,
                                rel_str,
                                func_node.lineno,
                                f"Class method '{name}' must use c_UpperCamelCase",
                            )
                        )
                        is_valid = False
                else:
                    if name.startswith(f"_{cls_node.name}__"):
                        pass
                    elif not (
                        self.__RE_MEMBER.match(name) or self.__RE_PRIV_MEMBER.match(name)
                    ):
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.NAMING_CONVENTION,
                                ViolationSeverity.ERROR,
                                rel_str,
                                func_node.lineno,
                                f"Instance method '{name}' must use m_snake_case or __m_snake_case",
                            )
                        )
                        is_valid = False
            if name != "__init__" and not name.startswith("test_"):
                return_annotation = func_node.returns
                is_none_ret = (
                    return_annotation is None
                    or (
                        isinstance(return_annotation, ast.Constant)
                        and return_annotation.value is None
                    )
                )
                if is_none_ret:
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.RETURN_TYPE,
                            ViolationSeverity.ERROR,
                            rel_str,
                            func_node.lineno,
                            f"'{name}' must declare an explicit non-None return annotation",
                        )
                    )
                    is_valid = False
            if not Ast_Has_Decorator(func_node, "overload") and not Ast_Has_Docstring(func_node):
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.CONTROL_FLOW,
                        ViolationSeverity.ERROR,
                        rel_str,
                        func_node.lineno,
                        f"'{name}' must begin with a docstring",
                    )
                )
                is_valid = False
            control_flow_ok, control_flow_message = Ast_Check_Try_Except_Finally(func_node)
            if not control_flow_ok:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.CONTROL_FLOW,
                        ViolationSeverity.ERROR,
                        rel_str,
                        func_node.lineno,
                        f"'{name}': {control_flow_message}",
                    )
                )
                is_valid = False
            return is_valid
        except Exception:
            return False
        finally:
            pass
