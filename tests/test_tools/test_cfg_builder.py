"""CfgBuilder: what the arrows of a flowchart say."""

import ast

from tools.docs_extractor import CfgBuilder


class TestCfgBuilder:
    """A guard's way past is labelled, and a raise leads to the handler that may catch it."""

    @staticmethod
    def c_Arrows(source: str) -> set[tuple[str, str, str]]:
        """Return the arrows of the first function of the source as (from, to, label)."""
        try:
            function = ast.parse(source).body[0]
            assert isinstance(function, ast.FunctionDef)
            graph = CfgBuilder().m_build_cfg(function)
            nodes, edges = graph["nodes"], graph["edges"]
            assert isinstance(nodes, list) and isinstance(edges, list)
            names = {node[0]: str(node[2]) for node in nodes}
            return {(names[src], names[dst], str(label)) for src, dst, label in edges}
        except Exception:
            raise
        finally:
            pass

    def test_a_guard_without_else_says_no_on_the_way_past(self) -> None:
        """The path around the body is the 'no' path, also into the end box and a loop."""
        try:
            arrows = self.c_Arrows("def f(x):\n    if x:\n        return 1\n    x = 2\n")
            assert ("if x", "x = 2", "no") in arrows
            last = self.c_Arrows("def f(x):\n    if x:\n        return 1\n")
            assert ("if x", "end", "no") in last
            looped = self.c_Arrows(
                "def f(x):\n    for i in x:\n        if i:\n            x.pop()\n"
            )
            assert ("if i", "for i in x", "no") in looped
            assert ("x.pop()", "for i in x", "back") in looped
        except Exception:
            raise
        finally:
            pass

    def test_a_raise_inside_try_leads_to_the_handler_below(self) -> None:
        """A raise in the body has an arrow to the handler; a raise in a handler does not."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n"
                "    try:\n"
                "        raise ValueError(x)\n"
                "    except ValueError:\n"
                "        raise\n"
            )
            assert ("raise ValueError(x)", "except ValueError", "if caught here") in arrows
            assert not [arrow for arrow in arrows if arrow[0] == "raise re-raise"]
        except Exception:
            raise
        finally:
            pass
