"""AST rules for the names that are not method names: attributes, aliases, callables, helpers."""

import ast
import re
from collections.abc import Iterator

from tests.architecture.standards_validator.standards_config import (
    StandardsConfig,
    StandardsRuleId,
    ViolationSeverity,
)
from tests.architecture.standards_validator.standards_violation import StandardsViolation


class PythonNamingScanner:
    """Finds wrong attribute names, one-letter imports, `fn` names and foreign `c_` calls."""

    __RE_ATTRIBUTE: re.Pattern[str] = re.compile(r"^(?:__)?m_[a-z0-9][a-z0-9_]*$")
    __RE_FN_NAME: re.Pattern[str] = re.compile(r"^_*(?:m_)?(?:fn|fn_.*|.*_fn)$")
    __RE_INTERNAL_HELPER: re.Pattern[str] = re.compile(r"^c_[A-Z]")
    # Tests call the internal helpers they check; the rule holds for the code itself.
    __HELPER_RULE_ROOTS: tuple[str, ...] = ("src/", "tools/", "installer/", "main.py")

    def m_scan(self, rel_path: str, tree: ast.Module) -> list[StandardsViolation]:
        """Return every naming violation of one parsed file."""
        found: list[StandardsViolation] = []
        try:
            for node, owner in self.__m_walk(tree, None):
                message = (
                    self.__m_check_attribute(node, owner)
                    or self.__m_check_import(node)
                    or self.__m_check_callable_name(node)
                    or self.__m_check_foreign_helper(rel_path, node, owner)
                )
                if message:
                    found.append(
                        StandardsViolation(
                            StandardsRuleId.NAMING_CONVENTION,
                            ViolationSeverity.ERROR,
                            rel_path,
                            getattr(node, "lineno", 1),
                            message,
                        )
                    )
            return found
        except Exception as exc:
            raise RuntimeError(f"Naming scan of {rel_path} failed: {exc}") from exc
        finally:
            pass

    def __m_walk(
        self, node: ast.AST, owner: ast.ClassDef | None
    ) -> Iterator[tuple[ast.AST, ast.ClassDef | None]]:
        """Yield every node with the innermost class around it."""
        try:
            for child in ast.iter_child_nodes(node):
                yield child, owner
                inner = child if isinstance(child, ast.ClassDef) else owner
                yield from self.__m_walk(child, inner)
        except Exception:
            raise
        finally:
            pass

    def __m_check_attribute(self, node: ast.AST, owner: ast.ClassDef | None) -> str:
        """An attribute a class gives itself is m_ or __m_, unless its library base owns it."""
        try:
            if (
                not isinstance(node, ast.Attribute)
                or not isinstance(node.ctx, ast.Store)
                or not isinstance(node.value, ast.Name)
                or node.value.id != "self"
                or self.__RE_ATTRIBUTE.match(node.attr)
                or (owner and node.attr in StandardsConfig.s_GetLibraryNames(owner))
            ):
                return ""
            return f"Attribute 'self.{node.attr}' must use m_snake_case or __m_snake_case"
        except Exception:
            raise
        finally:
            pass

    def __m_check_import(self, node: ast.AST) -> str:
        """An import never gets a one-letter name."""
        try:
            if isinstance(node, ast.alias) and node.asname and len(node.asname) == 1:
                return f"Import alias '{node.asname}' must be a readable name"
            return ""
        except Exception:
            raise
        finally:
            pass

    def __m_check_callable_name(self, node: ast.AST) -> str:
        """A callable is named by its action, never fn, fn_* or *_fn."""
        name: str = ""
        try:
            if isinstance(node, ast.arg):
                name = node.arg
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                name = node.id
            elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                name = node.attr
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
            if self.__RE_FN_NAME.match(name):
                return f"Name '{name}' must say what the callable does"
            return ""
        except Exception:
            raise
        finally:
            pass

    def __m_check_foreign_helper(
        self, rel_path: str, node: ast.AST, owner: ast.ClassDef | None
    ) -> str:
        """A c_ helper is internal: only its own class and the classes derived from it use it."""
        try:
            if (
                not rel_path.startswith(self.__HELPER_RULE_ROOTS)
                or not isinstance(node, ast.Attribute)
                or not self.__RE_INTERNAL_HELPER.match(node.attr)
                or not isinstance(node.value, ast.Name)
                or not node.value.id[0].isupper()
            ):
                return ""
            own_names = {"self", "cls"}
            if owner is not None:
                own_names |= {owner.name, *(ast.unparse(base) for base in owner.bases)}
            if node.value.id in own_names:
                return ""
            return f"Internal helper '{node.value.id}.{node.attr}' is used from another class"
        except Exception:
            raise
        finally:
            pass
