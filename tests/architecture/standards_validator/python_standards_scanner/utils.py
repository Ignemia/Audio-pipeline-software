"""AST helper utilities scoped to PythonStandardsScanner."""

import ast
import re

from tests.architecture.standards_validator.python_structure_scanner import (
    PythonStructureScanner,
)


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


def Ast_Check_Try_Except_Finally(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[bool, str]:
    """Verify function wraps logic in try...except...finally with no return in finally."""
    status: tuple[bool, str] = (False, "Missing try...except...finally block")
    try:
        if Ast_Has_Decorator(func_node, "abstractmethod") or Ast_Has_Decorator(
            func_node, "overload"
        ):
            status = (True, "")
            return status
        try_stmt: ast.Try | None = None
        for stmt in func_node.body[1:]:
            if isinstance(stmt, ast.Try):
                try_stmt = stmt
                break
        if try_stmt is None:
            return status
        if not try_stmt.handlers:
            return (False, "try block missing except handler")
        if not try_stmt.finalbody:
            return (False, "try block missing finally clause")
        for fin_stmt in try_stmt.finalbody:
            for inner in ast.walk(fin_stmt):
                if isinstance(inner, ast.Return):
                    return (False, "return statement forbidden inside finally clause")
        status = (True, "")
        return status
    except Exception as exc:
        return (False, f"AST inspection error: {exc}")
    finally:
        pass
