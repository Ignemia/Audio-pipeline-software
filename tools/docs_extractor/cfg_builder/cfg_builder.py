"""Converts Python function AST bodies into structured control-flow graphs."""

import ast
from collections.abc import Callable
from typing import TypeAlias

from tools.docs_extractor.cfg_graph import CfgGraph
from tools.docs_extractor.cfg_scope import CfgJumpKind, CfgScope, CfgScopeKind
from tools.docs_extractor.enums import CfgNodeKind

FunctionNode: TypeAlias = ast.FunctionDef | ast.AsyncFunctionDef
# The places where the flow stands: a box and the label of the arrow that will leave it
OpenEnds: TypeAlias = list[tuple[int, str]]

# Handlers for these names let no error through
_CATCH_ALL_NAMES: frozenset[str] = frozenset({"Exception", "BaseException"})


class CfgBuilder:
    """Builds the node/edge control-flow graph of a function and of the functions inside it."""

    def __init__(self) -> None:
        """Bind the method that draws each kind of statement."""
        try:
            self.__m_graph: CfgGraph = CfgGraph()
            # The loops and try statements around the current statement, innermost last
            self.__m_scopes: list[CfgScope] = []
            # The jumps that leave the function
            self.__m_leaving: list[tuple[CfgJumpKind, OpenEnds]] = []
            self.__m_nested: list[tuple[str, FunctionNode]] = []
            self.__m_steps: dict[type[ast.stmt], Callable[..., OpenEnds]] = {
                ast.If: self.__m_step_if,
                ast.For: self.__m_step_loop,
                ast.AsyncFor: self.__m_step_loop,
                ast.While: self.__m_step_loop,
                ast.Try: self.__m_step_try,
                ast.TryStar: self.__m_step_try,
                ast.With: self.__m_step_with,
                ast.AsyncWith: self.__m_step_with,
                ast.Match: self.__m_step_match,
                ast.Return: self.__m_step_jump,
                ast.Raise: self.__m_step_jump,
                ast.Break: self.__m_step_jump,
                ast.Continue: self.__m_step_jump,
                ast.FunctionDef: self.__m_step_definition,
                ast.AsyncFunctionDef: self.__m_step_definition,
                ast.ClassDef: self.__m_step_definition,
            }
        except Exception:
            raise
        finally:
            pass

    def m_build_all(
        self, function_node: FunctionNode, name: str = ""
    ) -> list[tuple[str, FunctionNode, dict[str, object]]]:
        """Return name, source and graph of a function and of each one inside: outer.inner."""
        full_name = name or function_node.name
        try:
            built = [(full_name, function_node, self.m_build_cfg(function_node, full_name))]
            for inner_name, inner_node in list(self.__m_nested):
                built.extend(self.m_build_all(inner_node, f"{full_name}.{inner_name}"))
            return built
        except Exception:
            raise
        finally:
            pass

    def m_build_cfg(self, function_node: FunctionNode, name: str = "") -> dict[str, object]:
        """Build CFG dict with nodes [id, kind, label] and edges [src, dst, label]."""
        full_name = name or function_node.name
        try:
            self.__m_graph = CfgGraph()
            self.__m_scopes = []
            self.__m_leaving = []
            self.__m_nested = []
            entry = self.__m_graph.m_add_node(CfgNodeKind.ENTRY, f"enter {full_name}()")
            exits = self.__m_walk_block(function_node.body, [(entry, CfgGraph.NEXT)])
            end_node = self.__m_graph.m_add_node(CfgNodeKind.EXIT, "end")
            self.__m_graph.m_connect(exits, end_node, "then")
            for kind, ends in self.__m_leaving:
                is_error = kind == CfgJumpKind.RAISE
                self.__m_graph.m_connect(ends, end_node, "error goes on" if is_error else "then")
            return self.__m_graph.m_to_dict(full_name)
        except Exception as exc:
            raise RuntimeError(f"CFG extraction failed for {full_name}: {exc}") from exc
        finally:
            pass

    def __m_walk_block(self, stmts: list[ast.stmt], preds: OpenEnds) -> OpenEnds:
        """Walk a statement block and return its open ends."""
        try:
            active = list(preds)
            for stmt in stmts:
                if not active:
                    break
                is_text = isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
                if is_text or isinstance(stmt, ast.Pass):
                    continue
                active = self.__m_steps.get(type(stmt), self.__m_step_plain)(stmt, active)
            return active
        except Exception:
            raise
        finally:
            pass

    def __m_add_step(self, kind: CfgNodeKind, label: str, active: OpenEnds) -> int:
        """Add a box that follows the open ends and return its number."""
        try:
            node = self.__m_graph.m_add_node(kind, label)
            self.__m_graph.m_connect(active, node, CfgGraph.NEXT)
            return node
        except Exception:
            raise
        finally:
            pass

    def __m_step_plain(self, stmt: ast.stmt, active: OpenEnds) -> OpenEnds:
        """Draw a statement that only leads to the next one."""
        try:
            node = self.__m_add_step(CfgNodeKind.STMT, ast.unparse(stmt), active)
            return [(node, CfgGraph.NEXT)]
        except Exception:
            raise
        finally:
            pass

    def __m_step_if(self, stmt: ast.If, active: OpenEnds) -> OpenEnds:
        """Draw a check with its 'yes' and its 'no' way."""
        try:
            check = self.__m_add_step(CfgNodeKind.BRANCH, f"if {ast.unparse(stmt.test)}", active)
            then_ends = self.__m_walk_block(stmt.body, [(check, "yes")])
            return then_ends + self.__m_walk_block(stmt.orelse, [(check, "no")])
        except Exception:
            raise
        finally:
            pass

    def __m_step_loop(
        self, stmt: ast.For | ast.AsyncFor | ast.While, active: OpenEnds
    ) -> OpenEnds:
        """Draw a loop; behind it go on its 'done' way through 'else' and each 'break'."""
        try:
            is_endless = False
            if isinstance(stmt, ast.While):
                header = f"while {ast.unparse(stmt.test)}"
                is_endless = isinstance(stmt.test, ast.Constant) and bool(stmt.test.value)
            else:
                header = f"for {ast.unparse(stmt.target)} in {ast.unparse(stmt.iter)}"
            loop_node = self.__m_add_step(CfgNodeKind.LOOP, header, active)
            scope = CfgScope(CfgScopeKind.LOOP, m_loop_node=loop_node)
            self.__m_scopes.append(scope)
            body_ends = self.__m_walk_block(stmt.body, [(loop_node, "repeat")])
            self.__m_scopes.pop()
            self.__m_graph.m_connect(body_ends, loop_node, "back")
            ends = [] if is_endless else self.__m_walk_block(stmt.orelse, [(loop_node, "done")])
            for _kind, break_ends in scope.m_waiting:
                ends.extend(break_ends)
            return ends
        except Exception:
            raise
        finally:
            pass

    def __m_step_with(self, stmt: ast.With | ast.AsyncWith, active: OpenEnds) -> OpenEnds:
        """Draw what is opened, then the statements that run while it is open."""
        try:
            word = "async with" if isinstance(stmt, ast.AsyncWith) else "with"
            opened = ", ".join(ast.unparse(item) for item in stmt.items)
            node = self.__m_add_step(CfgNodeKind.STMT, f"{word} {opened}", active)
            return self.__m_walk_block(stmt.body, [(node, CfgGraph.NEXT)])
        except Exception:
            raise
        finally:
            pass

    def __m_step_match(self, stmt: ast.Match, active: OpenEnds) -> OpenEnds:
        """Draw a match with one way per case, and one past them if no case takes everything."""
        try:
            subject = ast.unparse(stmt.subject)
            node = self.__m_add_step(CfgNodeKind.BRANCH, f"match {subject}", active)
            ends: OpenEnds = []
            takes_all = False
            for case in stmt.cases:
                guard = f" if {ast.unparse(case.guard)}" if case.guard is not None else ""
                label = f"case {ast.unparse(case.pattern)}{guard}"
                ends.extend(self.__m_walk_block(case.body, [(node, label)]))
                is_open = isinstance(case.pattern, ast.MatchAs) and case.pattern.pattern is None
                takes_all = takes_all or (is_open and not guard)
            return ends if takes_all else [*ends, (node, "no case fits")]
        except Exception:
            raise
        finally:
            pass

    def __m_step_definition(
        self, stmt: FunctionNode | ast.ClassDef, active: OpenEnds
    ) -> OpenEnds:
        """Draw only the heading of an inner function or class; its functions get own graphs."""
        try:
            if isinstance(stmt, ast.ClassDef):
                heading = f"class {stmt.name}"
                self.__m_nested.extend(
                    (f"{stmt.name}.{item.name}", item)
                    for item in stmt.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                )
            else:
                heading = f"def {stmt.name}({ast.unparse(stmt.args)})"
                self.__m_nested.append((stmt.name, stmt))
            node = self.__m_add_step(CfgNodeKind.STMT, heading, active)
            return [(node, CfgGraph.NEXT)]
        except Exception:
            raise
        finally:
            pass

    def __m_step_jump(
        self, stmt: ast.Return | ast.Raise | ast.Break | ast.Continue, active: OpenEnds
    ) -> OpenEnds:
        """Draw a statement that leaves its place and lead it to where it goes."""
        try:
            if isinstance(stmt, ast.Return):
                value = ast.unparse(stmt.value) if stmt.value is not None else "None"
                jump, kind, label = CfgJumpKind.RETURN, CfgNodeKind.RETURN, f"return {value}"
            elif isinstance(stmt, ast.Raise):
                error = ast.unparse(stmt.exc) if stmt.exc is not None else "re-raise"
                jump, kind, label = CfgJumpKind.RAISE, CfgNodeKind.RAISE, f"raise {error}"
            else:
                is_break = isinstance(stmt, ast.Break)
                jump = CfgJumpKind.BREAK if is_break else CfgJumpKind.CONTINUE
                kind, label = CfgNodeKind.STMT, jump.value
            node = self.__m_add_step(kind, label, active)
            self.__m_lead_out(jump, [(node, CfgGraph.NEXT)])
            return []
        except Exception:
            raise
        finally:
            pass

    def __m_lead_out(self, jump: CfgJumpKind, ends: OpenEnds) -> bool:
        """Lead a jump outwards to the first loop, handler or finally part that takes it."""
        try:
            for scope in reversed(self.__m_scopes):
                if scope.m_kind == CfgScopeKind.FINALLY:
                    scope.m_waiting.append((jump, ends))
                    return True
                if scope.m_kind == CfgScopeKind.LOOP and jump == CfgJumpKind.CONTINUE:
                    return self.__m_graph.m_connect(ends, scope.m_loop_node, "next round")
                if scope.m_kind == CfgScopeKind.LOOP and jump == CfgJumpKind.BREAK:
                    scope.m_waiting.append((jump, ends))
                    return True
                if scope.m_kind == CfgScopeKind.HANDLERS and jump == CfgJumpKind.RAISE:
                    scope.m_waiting.append((jump, ends))
                    if scope.m_catches_all:
                        return True
                    ends = [(node, "if not caught") for node, _label in ends]
            self.__m_leaving.append((jump, ends))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_step_try(self, stmt: ast.Try | ast.TryStar, active: OpenEnds) -> OpenEnds:
        """Draw a try body, the handlers that catch its raises, and then its finally part."""
        try:
            try_node = self.__m_add_step(CfgNodeKind.TRY, "try", active)
            has_cleanup = any(not isinstance(step, ast.Pass) for step in stmt.finalbody)
            cleanup = CfgScope(CfgScopeKind.FINALLY)
            if has_cleanup:
                self.__m_scopes.append(cleanup)
            ends = self.__m_walk_handled(stmt, try_node)
            if not has_cleanup:
                return ends
            self.__m_scopes.pop()
            return self.__m_walk_cleanup(stmt.finalbody, cleanup, ends, try_node)
        except Exception:
            raise
        finally:
            pass

    def __m_walk_handled(self, stmt: ast.Try | ast.TryStar, try_node: int) -> OpenEnds:
        """Walk the body, the else part and the handlers of a try; return their open ends."""
        try:
            catching = CfgScope(
                CfgScopeKind.HANDLERS,
                m_catches_all=any(self.__m_catches_all(handler) for handler in stmt.handlers),
            )
            if stmt.handlers:
                self.__m_scopes.append(catching)
            ends = self.__m_walk_block(stmt.body, [(try_node, "try")])
            if stmt.handlers:
                self.__m_scopes.pop()
            ends = self.__m_walk_block(stmt.orelse, ends)
            for handler in stmt.handlers:
                caught = ast.unparse(handler.type) if handler.type is not None else "Exception"
                exc_node = self.__m_add_step(
                    CfgNodeKind.EXCEPT, f"except {caught}", [(try_node, "if an error occurs")]
                )
                for _kind, raised in catching.m_waiting:
                    self.__m_graph.m_connect(raised, exc_node, "if caught here")
                ends = ends + self.__m_walk_block(handler.body, [(exc_node, "then")])
            return ends
        except Exception:
            raise
        finally:
            pass

    def __m_catches_all(self, handler: ast.ExceptHandler) -> bool:
        """True for a handler that lets no error through."""
        try:
            if handler.type is None:
                return True
            names = {node.id for node in ast.walk(handler.type) if isinstance(node, ast.Name)}
            return bool(names & _CATCH_ALL_NAMES)
        except Exception:
            raise
        finally:
            pass

    def __m_walk_cleanup(
        self, stmts: list[ast.stmt], cleanup: CfgScope, ends: OpenEnds, try_node: int
    ) -> OpenEnds:
        """Draw a finally part; the jumps that waited for it go on behind it."""
        try:
            waiting = cleanup.m_waiting
            if not ends and not waiting:
                waiting = [(CfgJumpKind.RAISE, [(try_node, "if an error occurs")])]
            fin_node = self.__m_graph.m_add_node(CfgNodeKind.FINALLY, "finally")
            for incoming in (ends, *(jump_ends for _jump, jump_ends in waiting)):
                self.__m_graph.m_connect(incoming, fin_node, "always at the end")
            behind = self.__m_walk_block(stmts, [(fin_node, CfgGraph.NEXT)])
            for jump in dict.fromkeys(jump for jump, _jump_ends in waiting):
                after = f"after {jump}"
                self.__m_lead_out(
                    jump,
                    [
                        (node, after if label == CfgGraph.NEXT else f"{label}, {after}")
                        for node, label in behind
                    ],
                )
            return behind if ends else []
        except Exception:
            raise
        finally:
            pass
