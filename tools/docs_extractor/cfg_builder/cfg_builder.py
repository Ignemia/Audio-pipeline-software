"""Converts Python function AST bodies into structured control-flow graphs."""

import ast

from tools.docs_extractor.enums import CfgNodeKind
from tools.docs_extractor.extractor_constants import ExtractorConstants


class CfgBuilder:
    """Builds node/edge control-flow graphs from ast.FunctionDef / AsyncFunctionDef."""

    def __init__(self) -> None:
        """Initialize internal sequence counter."""
        try:
            self.__m_next_id: int = 0
            self.__m_nodes: list[list[object]] = []
            self.__m_edges: list[list[object]] = []
        except Exception:
            raise
        finally:
            pass

    def m_build_cfg(self, fn_node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, object]:
        """Build CFG dict with nodes [id, kind, label] and edges [src, dst, label]."""
        try:
            self.__m_next_id = 0
            self.__m_nodes = []
            self.__m_edges = []
            entry = self.__m_add_node(CfgNodeKind.ENTRY, f"enter {fn_node.name}()")
            exits = self.__m_walk_block(fn_node.body, [entry], "next")
            end_node = self.__m_add_node(CfgNodeKind.EXIT, "end")
            for src in exits:
                self.__m_add_edge(src, end_node, "then")
            return {
                "fn": fn_node.name,
                "nodes": self.__m_nodes,
                "edges": self.__m_edges,
            }
        except Exception as exc:
            raise RuntimeError(f"CFG extraction failed for {fn_node.name}: {exc}") from exc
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

    def __m_connect_all(self, sources: list[int], dst: int, label: str) -> bool:
        """Connect every active predecessor node to dst with label."""
        try:
            for src in sources:
                self.__m_add_edge(src, dst, label)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_walk_block(
        self,
        stmts: list[ast.stmt],
        preds: list[int],
        first_edge: str,
    ) -> list[int]:
        """Walk a sequential AST statement block, returning dangling predecessor node IDs."""
        active = list(preds)
        edge_lbl = first_edge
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
                active, edge_lbl = self.__m_step_stmt(stmt, active, edge_lbl)
            return active
        except Exception:
            raise
        finally:
            pass

    def __m_step_stmt(
        self,
        stmt: ast.stmt,
        active: list[int],
        edge_lbl: str,
    ) -> tuple[list[int], str]:
        """Process one AST statement and return (next_active_preds, next_edge_label)."""
        try:
            if isinstance(stmt, ast.If):
                cond_node = self.__m_add_node(CfgNodeKind.BRANCH, f"if {ast.unparse(stmt.test)}")
                self.__m_connect_all(active, cond_node, edge_lbl)
                then_exits = self.__m_walk_block(stmt.body, [cond_node], "yes")
                if stmt.orelse:
                    else_exits = self.__m_walk_block(stmt.orelse, [cond_node], "no")
                    return then_exits + else_exits, "next"
                return then_exits + [cond_node], "next"

            if isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
                header = (
                    f"while {ast.unparse(stmt.test)}"
                    if isinstance(stmt, ast.While)
                    else f"for {ast.unparse(stmt.target)} in {ast.unparse(stmt.iter)}"
                )
                loop_node = self.__m_add_node(CfgNodeKind.LOOP, header)
                self.__m_connect_all(active, loop_node, edge_lbl)
                body_exits = self.__m_walk_block(stmt.body, [loop_node], "repeat")
                self.__m_connect_all(body_exits, loop_node, "back")
                return [loop_node], "done"

            if isinstance(stmt, ast.Try):
                try_node = self.__m_add_node(CfgNodeKind.TRY, "try")
                self.__m_connect_all(active, try_node, edge_lbl)
                try_exits = self.__m_walk_block(stmt.body, [try_node], "try")
                handler_exits: list[int] = []
                for handler in stmt.handlers:
                    exc_type = (
                        ast.unparse(handler.type) if handler.type is not None else "Exception"
                    )
                    exc_node = self.__m_add_node(CfgNodeKind.EXCEPT, f"except {exc_type}")
                    self.__m_add_edge(try_node, exc_node, "if an error occurs")
                    handler_exits.extend(self.__m_walk_block(handler.body, [exc_node], "then"))
                merged = try_exits + handler_exits
                if stmt.finalbody:
                    fin_node = self.__m_add_node(CfgNodeKind.FINALLY, "finally")
                    sources = merged if merged else [try_node]
                    self.__m_connect_all(sources, fin_node, "always at the end")
                    return self.__m_walk_block(stmt.finalbody, [fin_node], "next"), "next"
                return merged, "next"

            if isinstance(stmt, ast.Return):
                ret_txt = ast.unparse(stmt.value) if stmt.value is not None else "None"
                ret_node = self.__m_add_node(CfgNodeKind.RETURN, f"return {ret_txt}")
                self.__m_connect_all(active, ret_node, edge_lbl)
                return [], "next"

            if isinstance(stmt, ast.Raise):
                exc_txt = ast.unparse(stmt.exc) if stmt.exc is not None else "re-raise"
                raise_node = self.__m_add_node(CfgNodeKind.RAISE, f"raise {exc_txt}")
                self.__m_connect_all(active, raise_node, edge_lbl)
                return [], "next"

            if isinstance(stmt, ast.Pass):
                return active, edge_lbl

            op_node = self.__m_add_node(CfgNodeKind.STMT, ast.unparse(stmt))
            self.__m_connect_all(active, op_node, edge_lbl)
            return [op_node], "next"
        except Exception:
            raise
        finally:
            pass
