"""Which function calls which, read from the source without running it."""

import ast
from collections import defaultdict
from pathlib import Path

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
# Owner and name of a function, and the class of the object it runs on ("" for a module function).
Reach = tuple[str, str, str]


class PythonCallIndex:
    """Finds the functions a call can reach: own, inherited, imported, static and by type.

    A function is known by (owner, name): the owner is its class, or its file for a module
    function. Class names are unique in this repository, so a class is known by its name alone.
    The type of a value comes from an annotation or from the class that is called to make it. A
    call also carries the class of the object it runs on, so that a base class method calls the
    overrides of that object and not the ones of every other subclass. A function that is handed
    over as an argument counts as called where it is handed over, and so does reading a property.
    """

    CONSTRUCTOR: str = "__init__"

    def __init__(self, root: Path) -> None:
        """Read every Python file under root."""
        try:
            self.m_functions: dict[tuple[str, str], FunctionNode] = {}
            self.m_files: dict[tuple[str, str], str] = {}
            self.__m_bases: dict[str, list[str]] = {}
            self.__m_derived: dict[str, set[str]] = defaultdict(set)
            self.__m_attributes: dict[str, dict[str, set[str]]] = defaultdict(dict)
            self.__m_by_name: dict[str, set[tuple[str, str]]] = defaultdict(set)
            trees = {
                path.relative_to(root).as_posix(): ast.parse(path.read_text(encoding="utf-8"))
                for path in sorted(root.rglob("*.py"))
            }
            if not trees:
                raise FileNotFoundError(f"{root} has no Python file to read")
            for file, tree in trees.items():
                self.__m_read_definitions(file, tree)
            for tree in trees.values():
                for node in tree.body:
                    if isinstance(node, ast.ClassDef):
                        self.__m_read_attributes(node)
        except Exception as exc:
            raise RuntimeError(f"Call index of {root} failed: {exc}") from exc
        finally:
            pass

    def __m_read_definitions(self, file: str, tree: ast.Module) -> bool:
        """Remember the functions of a file, its classes and what they derive from."""
        try:
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.m_functions[file, node.name] = node
                    self.m_files[file, node.name] = file
                    self.__m_by_name[node.name].add((file, node.name))
                elif isinstance(node, ast.ClassDef):
                    self.__m_bases[node.name] = [
                        name for base in node.bases for name in sorted(self.s_TypeNames([base]))
                    ]
                    for base in self.__m_bases[node.name]:
                        self.__m_derived[base].add(node.name)
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            self.m_functions[node.name, item.name] = item
                            self.m_files[node.name, item.name] = file
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_read_attributes(self, owner: ast.ClassDef) -> bool:
        """Remember the types of the fields of a class and of what its methods set."""
        try:
            attributes = self.__m_attributes[owner.name]
            for field in owner.body:
                target, types = self.__m_read_assignment(field, {}, owner.name)
                if isinstance(target, ast.Name) and types:
                    attributes[target.id] = attributes.get(target.id, set()) | types
            for method in owner.body:
                if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                known = self.__m_parameter_types(method)
                for node in ast.walk(method):
                    target, types = self.__m_read_assignment(node, known, owner.name)
                    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                        attributes[target.attr] = attributes.get(target.attr, set()) | types
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_TypeNames(nodes: list[ast.expr]) -> set[str]:
        """Return every class name in these annotations or bases, also inside quotes."""
        names: set[str] = set()
        try:
            for node in nodes:
                for part in ast.walk(node):
                    if isinstance(part, ast.Name):
                        names.add(part.id)
                    elif isinstance(part, ast.Attribute):
                        names.add(part.attr)
                    elif isinstance(part, ast.Constant) and isinstance(part.value, str):
                        names |= {word for word in part.value.split() if word.isidentifier()}
            return names
        except Exception:
            raise
        finally:
            pass

    def __m_parameter_types(self, function: FunctionNode) -> dict[str, set[str]]:
        """Return the types of the annotated parameters."""
        try:
            arguments = [*function.args.args, *function.args.kwonlyargs]
            return {
                one.arg: self.s_TypeNames([one.annotation]) for one in arguments if one.annotation
            }
        except Exception:
            raise
        finally:
            pass

    def __m_read_assignment(
        self, node: ast.AST, known: dict[str, set[str]], owner: str
    ) -> tuple[ast.expr | None, set[str]]:
        """Return the target of an assignment or loop and the types it can have."""
        try:
            if isinstance(node, ast.AnnAssign):
                return node.target, self.s_TypeNames([node.annotation])
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                return node.targets[0], self.__m_value_types(node.value, known, owner)
            if isinstance(node, (ast.For, ast.comprehension)):
                return node.target, self.__m_value_types(node.iter, known, owner)
            return None, set()
        except Exception:
            raise
        finally:
            pass

    def __m_value_types(
        self, value: ast.expr, known: dict[str, set[str]], owner: str
    ) -> set[str]:
        """Return the types a value can have; empty when the source does not tell."""
        try:
            if isinstance(value, ast.Name):
                return known.get(value.id, {value.id} if value.id in self.__m_bases else set())
            if isinstance(value, ast.Attribute):
                is_own = isinstance(value.value, ast.Name) and value.value.id == "self"
                holders = {owner} if is_own else self.__m_value_types(value.value, known, owner)
                tables = [
                    self.__m_attributes[parent]
                    for holder in holders
                    for parent in self.__m_line_of(holder)
                ]
                read = self.__m_find_targets(value, known, owner, owner)
                returned = [
                    self.m_functions[one[:2]].returns for one in read if self.__m_is_property(one)
                ]
                types = self.s_TypeNames([one for one in returned if one is not None])
                return types.union(*(table.get(value.attr, set()) for table in tables))
            if isinstance(value, ast.Call):
                targets = self.__m_find_targets(value.func, known, owner, owner)
                if isinstance(value.func, ast.Name) and value.func.id in self.__m_bases:
                    return {value.func.id}
                returns = [self.m_functions[target[:2]].returns for target in targets]
                return self.s_TypeNames([one for one in returns if one is not None])
            parts: list[ast.expr] = []
            if isinstance(value, ast.BoolOp):
                parts = value.values
            elif isinstance(value, ast.IfExp):
                parts = [value.body, value.orelse]
            elif isinstance(value, ast.Subscript):
                parts = [value.value]
            return set().union(*(self.__m_value_types(part, known, owner) for part in parts))
        except Exception:
            raise
        finally:
            pass

    def __m_line_of(self, name: str) -> list[str]:
        """Return a class and everything it derives from, the nearest first."""
        line: list[str] = []
        try:
            pending = [name]
            while pending:
                one = pending.pop(0)
                if one in self.__m_bases and one not in line:
                    line.append(one)
                    pending.extend(self.__m_bases[one])
            return line
        except Exception:
            raise
        finally:
            pass

    def __m_and_derived(self, name: str) -> set[str]:
        """Return a class and every class derived from it."""
        found: set[str] = set()
        try:
            pending = [name] if name in self.__m_bases else []
            while pending:
                one = pending.pop()
                found.add(one)
                pending.extend(self.__m_derived.get(one, set()) - found)
            return found
        except Exception:
            raise
        finally:
            pass

    def m_find_method(self, kind: str, name: str) -> set[Reach]:
        """Return the method that an object of the class `kind` runs under this name."""
        try:
            for parent in self.__m_line_of(kind):
                if (parent, name) in self.m_functions:
                    return {(parent, name, kind)}
            return set()
        except Exception:
            raise
        finally:
            pass

    def __m_is_property(self, reach: Reach) -> bool:
        """Return True when reading the name already runs the function."""
        try:
            marks = self.m_functions[reach[:2]].decorator_list
            return bool({"property", "cached_property"} & self.s_TypeNames(marks))
        except Exception:
            raise
        finally:
            pass

    def __m_find_targets(
        self, called: ast.expr, known: dict[str, set[str]], owner: str, kind: str
    ) -> set[Reach]:
        """Return the functions that this name can stand for, each with the class of its object."""
        try:
            if isinstance(called, ast.Name):
                if called.id in self.__m_bases:
                    return self.m_find_method(called.id, self.CONSTRUCTOR)
                return {(*key, "") for key in self.__m_by_name.get(called.id, set())}
            if not isinstance(called, ast.Attribute):
                return set()
            name, value = called.attr, called.value
            if isinstance(value, ast.Name) and value.id in ("self", "cls"):
                # A private name belongs to the class that is read, whatever the object is.
                is_private = name.startswith("__") and not name.endswith("__")
                if is_private:
                    return {(owner, name, kind)} if (owner, name) in self.m_functions else set()
                return self.m_find_method(kind, name)
            if isinstance(value, ast.Call) and ast.unparse(value.func) == "super":
                parents = [self.m_find_method(base, name) for base in self.__m_bases[owner]]
                return {(one[0], one[1], kind) for found in parents for one in found}
            if isinstance(value, ast.Name) and value.id in self.__m_bases:
                return self.m_find_method(value.id, name)
            kinds = {
                one
                for base in self.__m_value_types(value, known, owner)
                for one in self.__m_and_derived(base)
            }
            return set().union(*(self.m_find_method(one, name) for one in kinds))
        except Exception:
            raise
        finally:
            pass

    def m_find_callees(self, reach: Reach) -> set[Reach]:
        """Return the functions that this function can call when it runs on this object."""
        callees: set[Reach] = set()
        try:
            owner, name, kind = reach
            function = self.m_functions[owner, name]
            known = self.__m_parameter_types(function)
            for node in ast.walk(function):
                target, types = self.__m_read_assignment(node, known, owner)
                if isinstance(target, ast.Name) and types:
                    known[target.id] = known.get(target.id, set()) | types
            for node in ast.walk(function):
                if isinstance(node, ast.Call):
                    callees |= self.__m_find_targets(node.func, known, owner, kind)
                    for handed in (*node.args, *(one.value for one in node.keywords)):
                        # A class is handed over to be compared, as in isinstance.
                        if not (isinstance(handed, ast.Name) and handed.id in self.__m_bases):
                            callees |= self.__m_find_targets(handed, known, owner, kind)
                elif isinstance(node, ast.Attribute):
                    read = self.__m_find_targets(node, known, owner, kind)
                    callees |= {one for one in read if self.__m_is_property(one)}
            return callees
        except Exception:
            raise
        finally:
            pass

    def m_find_reachable(
        self, root_names: frozenset[str], stop_at: frozenset[str]
    ) -> dict[Reach, Reach | None]:
        """Return every function that the methods of these names reach, with its caller.

        stop_at holds classes and `Class.method` names that are not followed.
        """
        reached: dict[Reach, Reach | None] = {}
        try:
            kinds = sorted(self.__m_bases)
            roots = {one for kind in kinds for name in root_names
                     for one in self.m_find_method(kind, name)}
            reached.update(dict.fromkeys(sorted(roots)))
            pending = list(reached)
            while pending:
                reach = pending.pop()
                for callee in sorted(self.m_find_callees(reach) - reached.keys()):
                    if not {callee[0], f"{callee[0]}.{callee[1]}"} & stop_at:
                        reached[callee] = reach
                        pending.append(callee)
            return reached
        except Exception:
            raise
        finally:
            pass
