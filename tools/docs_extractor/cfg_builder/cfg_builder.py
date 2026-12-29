"""Converts Python function AST bodies into structured control-flow graphs."""

import ast

from tools.docs_extractor.enums import CfgNodeKind
from tools.docs_extractor.extractor_constants import ExtractorConstants

# The label of an open end that has nothing to say; the edge that closes it names itself
_NEXT: str = "next"


class CfgBuilder:
    """Builds node/edge control-flow graphs from ast.FunctionDef / AsyncFunctionDef."""

    def __init__(self) -> None:
        """Initialize internal sequence counter."""
        try:
            self.__m_next_id: int = 0
            self.__m_nodes: list[list[object]] = []
            self.__m_edges: list[list[object]] = []
            # The raise boxes inside each try body that is being walked, innermost last
            self.__m_raised: list[list[int]] = []
        except Exception:
            raise
        finally:
            pass

    def m_build_cfg(
        self, function_node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> dict[str, object]:
        """Build CFG dict with nodes [id, kind, label] and edges [src, dst, label]."""
        try:
            self.__m_next_id = 0
            self.__m_nodes = []
            self.__m_edges = []
            self.__m_raised = []
            entry = self.__m_add_node(CfgNodeKind.ENTRY, f"enter {function_node.name}()")
            exits = self.__m_walk_block(function_node.body, [(entry, _NEXT)])
            end_node = self.__m_add_node(CfgNodeKind.EXIT, "end")
            self.__m_connect_all(exits, end_node, "then")
            return {
                "fn": function_node.name,
                "nodes": self.__m_nodes,
                "edges": self.__m_edges,
            }
        except Exception as exc:
            raise RuntimeError(f"CFG extraction failed for {function_node.name}: {exc}") from exc
        finally:
            pass

    def __m_add_node(self, kind: CfgNodeKind, label: str) -> int:
        """Append a CFG node tuple and return its integer node ID."""
        try:
            node_id = self.__m_next_id
            self.__m_next_id += 1
            clean = label.replace("\n", " ").strip()[: ExtractorConstants.MAX_LABEL_CHARS]
            self.__m_nodes.append([node_id, kind, clean])
            return node_id
        except Exception:
            raise
        finally:
            pass

    def __m_add_edge(self, src: int, dst: int, label: str) -> bool:
        """Append a directed CFG edge tuple."""
        try:
            self.__m_edges.append([src, dst, label])
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_connect_all(self, ends: list[tuple[int, str]], dst: int, plain_label: str) -> bool:
        """Connect each open end to dst with its own label, or plain_label if it has none."""
        try:
            for src, label in ends:
                self.__m_add_edge(src, dst, plain_label if label == _NEXT else label)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_walk_block(
        self,
        stmts: list[ast.stmt],
        preds: list[tuple[int, str]],
    ) -> list[tuple[int, str]]:
        """Walk a statement block and return its open ends as (node ID, edge label)."""
        active = list(preds)
        try:
            for stmt in stmts:
                if not active:
                    break
                if (
                    isinstance(stmt, ast.Expr)
                    and isinstance(stmt.value, ast.Constant)
                    and isinstance(stmt.value.value, str)
                ):
                    continue
                active = self.__m_step_stmt(stmt, active)
            return active
        except Exception:
            raise
        finally:
            pass

    def __m_step_stmt(
        self,
        stmt: ast.stmt,
        active: list[tuple[int, str]],
    ) -> list[tuple[int, str]]:
        """Process one AST statement and return the open ends behind it."""
        try:
            if isinstance(stmt, ast.If):
                cond_node = self.__m_add_node(CfgNodeKind.BRANCH, f"if {ast.unparse(stmt.test)}")
                self.__m_connect_all(active, cond_node, _NEXT)
                then_exits = self.__m_walk_block(stmt.body, [(cond_node, "yes")])
                else_exits = self.__m_walk_block(stmt.orelse, [(cond_node, "no")])
                return then_exits + else_exits

            if isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
                header = (
                    f"while {ast.unparse(stmt.test)}"
                    if isinstance(stmt, ast.While)
                    else f"for {ast.unparse(stmt.target)} in {ast.unparse(stmt.iter)}"
                )
                loop_node = self.__m_add_node(CfgNodeKind.LOOP, header)
                self.__m_connect_all(active, loop_node, _NEXT)
                body_exits = self.__m_walk_block(stmt.body, [(loop_node, "repeat")])
                self.__m_connect_all(body_exits, loop_node, "back")
                return [(loop_node, "done")]

            if isinstance(stmt, ast.Try):
                return self.__m_step_try(stmt, active)

            if isinstance(stmt, ast.Return):
                ret_txt = ast.unparse(stmt.value) if stmt.value is not None else "None"
                ret_node = self.__m_add_node(CfgNodeKind.RETURN, f"return {ret_txt}")
                self.__m_connect_all(active, ret_node, _NEXT)
                return []

            if isinstance(stmt, ast.Raise):
                exc_txt = ast.unparse(stmt.exc) if stmt.exc is not None else "re-raise"
                raise_node = self.__m_add_node(CfgNodeKind.RAISE, f"raise {exc_txt}")
                self.__m_connect_all(active, raise_node, _NEXT)
                if self.__m_raised:
                    self.__m_raised[-1].append(raise_node)
                return []

            if isinstance(stmt, ast.Pass):
                return active

            op_node = self.__m_add_node(CfgNodeKind.STMT, ast.unparse(stmt))
            self.__m_connect_all(active, op_node, _NEXT)
            return [(op_node, _NEXT)]
        except Exception:
            raise
        finally:
            pass

    def __m_step_try(
        self,
        stmt: ast.Try,
        active: list[tuple[int, str]],
    ) -> list[tuple[int, str]]:
        """Process a try statement: body, handlers that catch its raises, then finally."""
        try:
            try_node = self.__m_add_node(CfgNodeKind.TRY, "try")
            self.__m_connect_all(active, try_node, _NEXT)
            if stmt.handlers:
                self.__m_raised.append([])
            try_exits = self.__m_walk_block(stmt.body, [(try_node, "try")])
            raised = self.__m_raised.pop() if stmt.handlers else []
            handler_exits: list[tuple[int, str]] = []
            for handler in stmt.handlers:
                exc_type = (
                    ast.unparse(handler.type) if handler.type is not None else "Exception"
                )
                exc_node = self.__m_add_node(CfgNodeKind.EXCEPT, f"except {exc_type}")
                self.__m_add_edge(try_node, exc_node, "if an error occurs")
                for raise_node in raised:
                    self.__m_add_edge(raise_node, exc_node, "if caught here")
                handler_exits.extend(self.__m_walk_block(handler.body, [(exc_node, "then")]))
            merged = try_exits + handler_exits
            if not stmt.finalbody:
                return merged
            fin_node = self.__m_add_node(CfgNodeKind.FINALLY, "finally")
            self.__m_connect_all(merged or [(try_node, _NEXT)], fin_node, "always at the end")
            return self.__m_walk_block(stmt.finalbody, [(fin_node, _NEXT)])
        except Exception:
            raise
        finally:
            pass
