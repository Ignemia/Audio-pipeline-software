"""AST rules for what the top level of a file does not show: nested classes and functions."""

import ast
from collections.abc import Iterator
from pathlib import PurePosixPath

from tests.architecture.standards_validator.standards_config import (
    StandardsRuleId,
    ViolationSeverity,
)
from tests.architecture.standards_validator.standards_violation import StandardsViolation


class PythonStructureScanner:
    """Finds classes in the wrong place, untyped nested functions and missing docstrings."""

    ENUM_FILE: str = "enums.py"
    ENUM_BASES: frozenset[str] = frozenset(
        {"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "TextEnum"}
    )

    def m_scan(self, rel_path: str, tree: ast.Module) -> list[StandardsViolation]:
        """Return every structure violation of one parsed file."""
        found: list[StandardsViolation] = []
        try:
            if ast.get_docstring(tree) is None:
                found.append(self.__m_violation(rel_path, 1, "Module must begin with a docstring"))
            for node, owner in self.__m_walk(tree, None):
                if isinstance(node, ast.ClassDef):
                    rule, messages = StandardsRuleId.ONE_CLASS_PER_FILE, self.__m_check_class(
                        rel_path, node, owner
                    )
                elif isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    rule, messages = StandardsRuleId.RETURN_TYPE, self.__m_check_nested(node)
                else:
                    continue
                found.extend(
                    self.__m_violation(rel_path, node.lineno, message, rule)
                    for message in messages
                )
            return found
        except Exception as exc:
            raise RuntimeError(f"Structure scan of {rel_path} failed: {exc}") from exc
        finally:
            pass

    def __m_walk(
        self, node: ast.AST, owner: ast.AST | None
    ) -> Iterator[tuple[ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef, ast.AST | None]]:
        """Yield every class and function with the innermost class or function around it."""
        try:
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield child, owner
                    yield from self.__m_walk(child, child)
                else:
                    yield from self.__m_walk(child, owner)
        except Exception:
            raise
        finally:
            pass

    def __m_check_class(
        self, rel_path: str, node: ast.ClassDef, owner: ast.AST | None
    ) -> list[str]:
        """A class stands alone at the top of its file; an enum lives in enums.py."""
        messages: list[str] = []
        try:
            bases = {ast.unparse(base).rsplit(".", 1)[-1] for base in node.bases}
            if bases & self.ENUM_BASES and PurePosixPath(rel_path).name != self.ENUM_FILE:
                messages.append(f"Enum '{node.name}' must live in {self.ENUM_FILE}")
            if owner is not None:
                messages.append(f"Class '{node.name}' must not stand inside a class or function")
            if ast.get_docstring(node) is None:
                messages.append(f"Class '{node.name}' must begin with a docstring")
            return messages
        except Exception:
            raise
        finally:
            pass

    def __m_check_nested(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
        """A function inside a function has a docstring and a return type too."""
        messages: list[str] = []
        try:
            if ast.get_docstring(node) is None:
                messages.append(f"Nested '{node.name}' must begin with a docstring")
            if self.s_IsNoneReturn(node):
                messages.append(
                    f"Nested '{node.name}' must declare an explicit non-None return annotation"
                )
            return messages
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsNoneReturn(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """Return True without a return type, and for None with or without quotes."""
        try:
            return node.returns is None or (
                isinstance(node.returns, ast.Constant)
                and node.returns.value in (None, str(None))
            )
        except Exception:
            raise
        finally:
            pass

    def __m_violation(
        self,
        rel_path: str,
        line: int,
        message: str,
        rule: StandardsRuleId = StandardsRuleId.CONTROL_FLOW,
    ) -> StandardsViolation:
        """Return one error of this file."""
        try:
            return StandardsViolation(rule, ViolationSeverity.ERROR, rel_path, line, message)
        except Exception:
            raise
        finally:
            pass
