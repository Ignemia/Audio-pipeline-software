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
    """Finds wrong attribute and field names, short names, `fn` names and foreign `c_` calls."""

    __RE_ATTRIBUTE: re.Pattern[str] = re.compile(r"^(?:__)?m_[a-z0-9][a-z0-9_]*$")
    __RE_FN_NAME: re.Pattern[str] = re.compile(r"^_*(?:m_)?(?:fn|fn_.*|.*_fn)$")
    __RE_INTERNAL_HELPER: re.Pattern[str] = re.compile(r"^c_[A-Z]")
    __RE_CLASS_NAME: re.Pattern[str] = re.compile(r"^_*[A-Z][A-Za-z0-9]*[a-z]")
    # Tests call the internal helpers they check, and name their values for one short case:
    # these two rules hold for the code itself.
    __CODE_ROOTS: tuple[str, ...] = ("src/", "tools/", "installer/", "main.py")

    def m_scan(self, rel_path: str, tree: ast.Module) -> list[StandardsViolation]:
        """Return every naming violation of one parsed file."""
        found: list[StandardsViolation] = []
        try:
            named: list[tuple[ast.AST, str]] = list(self.__m_check_short_locals(rel_path, tree))
            for node, owner in self.__m_walk(tree, None):
                message = (
                    self.__m_check_attribute(node, owner)
                    or self.__m_check_import(node)
                    or self.__m_check_callable_name(node)
                    or self.__m_check_foreign_helper(rel_path, node, owner)
                    or self.__m_check_class_alias(node)
                    or self.__m_check_dataclass_fields(node)
                )
                if message:
                    named.append((node, message))
            found.extend(
                StandardsViolation(
                    StandardsRuleId.NAMING_CONVENTION,
                    ViolationSeverity.ERROR,
                    rel_path,
                    getattr(node, "lineno", 1),
                    message,
                )
                for node, message in named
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
                not rel_path.startswith(self.__CODE_ROOTS)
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

    def __m_check_short_locals(
        self, rel_path: str, tree: ast.Module
    ) -> Iterator[tuple[ast.AST, str]]:
        """Yield each place in a function that binds an opaque one- or two-letter name."""
        try:
            if not rel_path.startswith(self.__CODE_ROOTS) or rel_path.startswith(
                StandardsConfig.MATH_SYMBOL_ROOT
            ):
                return
            seen: set[ast.AST] = set()  # a nested function is walked with its outer one too
            for function in ast.walk(tree):
                if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for node in ast.walk(function):
                    name: str | None = None
                    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                        name = node.id
                    elif isinstance(node, ast.ExceptHandler):
                        name = node.name
                    if (
                        not name
                        or len(name) > StandardsConfig.SHORT_NAME_LENGTH
                        or name in StandardsConfig.SHORT_NAMES_ALLOWED
                        or node in seen
                    ):
                        continue
                    seen.add(node)
                    yield node, f"Local name '{name}' must be a readable name"
        except Exception:
            raise
        finally:
            pass

    def __m_check_class_alias(self, node: ast.AST) -> str:
        """A class never gets a one- or two-letter second name."""
        try:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                return ""
            value = node.value
            if isinstance(value, ast.Name):
                source = value.id
            elif isinstance(value, ast.Attribute):
                source = value.attr
            else:
                return ""
            if not self.__RE_CLASS_NAME.match(source):
                return ""
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if (
                    isinstance(target, ast.Name)
                    and len(target.id) <= StandardsConfig.SHORT_NAME_LENGTH
                ):
                    return f"Class alias '{target.id}' must be a readable name"
            return ""
        except Exception:
            raise
        finally:
            pass

    def __m_check_dataclass_fields(self, node: ast.AST) -> str:
        """A field of a dataclass is a public attribute and so is m_ or __m_."""
        try:
            if not isinstance(node, ast.ClassDef) or not any(
                "dataclass" in ast.unparse(decorator) for decorator in node.decorator_list
            ):
                return ""
            wrong = [
                item.target.id
                for item in node.body
                if isinstance(item, ast.AnnAssign)
                and isinstance(item.target, ast.Name)
                and "ClassVar" not in ast.unparse(item.annotation)
                and not self.__RE_ATTRIBUTE.match(item.target.id)
            ]
            if wrong:
                return f"Dataclass fields {', '.join(wrong)} must use m_snake_case"
            return ""
        except Exception:
            raise
        finally:
            pass

