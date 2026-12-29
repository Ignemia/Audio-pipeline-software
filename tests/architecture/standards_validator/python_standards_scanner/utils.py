"""AST helper utilities scoped to PythonStandardsScanner."""

import ast
import re

from tests.architecture.standards_validator.python_structure_scanner import (
    PythonStructureScanner,
)

# Values and helpers of the function; everything that can fail belongs into the try block.
_BEFORE_TRY: tuple[type[ast.stmt], ...] = (
    ast.Assign,
    ast.AnnAssign,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Global,
    ast.Nonlocal,
)
# Start values that only make an empty container; ctypes makes the ones Windows writes into.
_EMPTY_CONTAINERS: tuple[str, ...] = ("list", "dict", "set", "tuple", "bytearray", "deque")
_CTYPES_PREFIX: str = "ctypes.c_"


def Naming_To_Snake_Case(name: str) -> str:
    """Convert UpperCamelCase identifier into snake_case."""
    output: str = ""
    try:
        if not name:
            return ""
        step1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        output = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", step1).lower()
        return output
    except re.error:
        return name.lower()
    finally:
        pass


def Ast_Is_Enum_Class(class_node: ast.ClassDef) -> bool:
    """Return True when class_node directly inherits from a Python Enum type."""
    is_enum: bool = False
    try:
        for base in class_node.bases:
            if isinstance(base, ast.Name) and base.id in PythonStructureScanner.ENUM_BASES:
                is_enum = True
                return is_enum
            if isinstance(base, ast.Attribute) and base.attr in PythonStructureScanner.ENUM_BASES:
                is_enum = True
                return is_enum
        return False
    except Exception:
        return False
    finally:
        pass


def Ast_Has_Decorator(func_node: ast.FunctionDef | ast.AsyncFunctionDef, name: str) -> bool:
    """Return True if function has decorator matching name."""
    found: bool = False
    try:
        for dec in func_node.decorator_list:
            if isinstance(dec, ast.Name) and dec.id == name:
                found = True
                return found
            if isinstance(dec, ast.Attribute) and dec.attr == name:
                found = True
                return found
        return False
    except Exception:
        return False
    finally:
        pass


def Ast_Has_Docstring(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return True if the first body statement is a string literal docstring."""
    has_doc: bool = False
    try:
        if not func_node.body:
            return False
        first = func_node.body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            has_doc = bool(first.value.value.strip())
        return has_doc
    except Exception:
        return False
    finally:
        pass


def Ast_Is_Start_Value(value: ast.expr | None) -> bool:
    """Return True when the value calls nothing, except for making an empty container."""
    try:
        if value is None or isinstance(value, ast.Lambda):
            return True
        for node in ast.walk(value):
            if not isinstance(node, ast.Call):
                continue
            made = ast.unparse(node.func).split("[")[0]
            is_container = made in _EMPTY_CONTAINERS or made.startswith(_CTYPES_PREFIX)
            if not is_container or node.args or node.keywords:
                return False
        return True
    except Exception:
        raise
    finally:
        pass


def Ast_Check_Around_Try(body: list[ast.stmt], try_index: int, allows_calls: bool) -> str:
    """Return what is wrong with the statements around the try block and inside it; else ''.

    allows_calls: the values before the try block may come from calls (tests build their rig there).
    """
    try:
        before = body[:try_index]
        if any(not isinstance(stmt, _BEFORE_TRY) for stmt in before):
            return "only assignments and definitions may stand before the try block"
        if not allows_calls and not all(
            Ast_Is_Start_Value(stmt.value)
            for stmt in before
            if isinstance(stmt, (ast.Assign, ast.AnnAssign))
        ):
            return "a value from a call must be assigned inside the try block"
        if len(body) > try_index + 1:
            return "nothing may stand after the try block"
        try_stmt = body[try_index]
        if isinstance(try_stmt, ast.Try):
            blocks = [try_stmt.body, *(handler.body for handler in try_stmt.handlers)]
            if any(all(isinstance(stmt, ast.Pass) for stmt in block) for block in blocks):
                return "try and except must do something, not only pass"
        return ""
    except Exception:
        raise
    finally:
        pass


def Ast_Check_Try_Except_Finally(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef, allows_calls: bool
) -> tuple[bool, str]:
    """Verify function wraps logic in try...except...finally with no return in finally.

    allows_calls: see Ast_Check_Around_Try.
    """
    status: tuple[bool, str] = (False, "Missing try...except...finally block")
    try:
        if Ast_Has_Decorator(func_node, "abstractmethod") or Ast_Has_Decorator(
            func_node, "overload"
        ):
            status = (True, "")
            return status
        body = func_node.body[1:] if Ast_Has_Docstring(func_node) else func_node.body
        tries = [stmt for stmt in body if isinstance(stmt, ast.Try)]
        if not tries:
            return status
        try_stmt = tries[0]
        if not try_stmt.handlers:
            return (False, "try block missing except handler")
        if not try_stmt.finalbody:
            return (False, "try block missing finally clause")
        for fin_stmt in try_stmt.finalbody:
            for inner in ast.walk(fin_stmt):
                if isinstance(inner, ast.Return):
                    return (False, "return statement forbidden inside finally clause")
        around = Ast_Check_Around_Try(body, body.index(try_stmt), allows_calls)
        return (not around, around)
    except Exception as exc:
        return (False, f"AST inspection error: {exc}")
    finally:
        pass


def Ast_Module_Level(body: list[ast.stmt]) -> list[ast.stmt]:
    """Return the statements of a module, with what its if, try and loop blocks hold."""
    try:
        found: list[ast.stmt] = []
        for stmt in body:
            found.append(stmt)
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for child in ast.iter_child_nodes(stmt):
                if isinstance(child, ast.stmt):
                    found.extend(Ast_Module_Level([child]))
                elif isinstance(child, (ast.ExceptHandler, ast.match_case)):
                    found.extend(Ast_Module_Level(child.body))
        return found
    except Exception:
        raise
    finally:
        pass


def Ast_Nested_Functions(tree: ast.Module) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Return every function that stands inside another function, each once."""
    try:
        found: dict[ast.FunctionDef | ast.AsyncFunctionDef, None] = {}
        for outer in ast.walk(tree):
            if not isinstance(outer, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for inner in ast.walk(outer):
                if inner is not outer and isinstance(
                    inner, (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    found[inner] = None
        return list(found)
    except Exception:
        raise
    finally:
        pass

