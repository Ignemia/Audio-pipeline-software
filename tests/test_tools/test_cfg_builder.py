"""CfgBuilder: where the arrows of a flowchart lead and what they say."""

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
            left = [arrow for arrow in arrows if arrow[0] == "raise re-raise"]
            assert left == [("raise re-raise", "end", "error goes on")]
        except Exception:
            raise
        finally:
            pass

    def test_a_raise_that_may_pass_the_handler_also_leaves(self) -> None:
        """'except ValueError' may let the error through; 'except Exception' does not."""
        try:
            source = "def f(x):\n    try:\n        raise x\n    except {}:\n        x = 1\n"
            assert ("raise x", "end", "if not caught") in self.c_Arrows(source.format("KeyError"))
            sure = self.c_Arrows(source.format("Exception"))
            assert [arrow[1] for arrow in sure if arrow[0] == "raise x"] == ["except Exception"]
        except Exception:
            raise
        finally:
            pass

    def test_every_way_out_of_a_try_passes_its_finally(self) -> None:
        """A return and a break run the finally part and then go on to where they lead."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n"
                "    for i in x:\n"
                "        try:\n"
                "            if i:\n"
                "                return i\n"
                "            break\n"
                "        finally:\n"
                "            x.close()\n"
                "    x.done()\n"
            )
            assert ("return i", "finally", "always at the end") in arrows
            assert ("break", "finally", "always at the end") in arrows
            behind = {arrow[1:] for arrow in arrows if arrow[0] == "x.close()"}
            assert behind == {("end", "after return"), ("x.done()", "after break")}
        except Exception:
            raise
        finally:
            pass

    def test_a_finally_with_only_pass_is_not_drawn(self) -> None:
        """The standard shell of this project adds no box; a return leads to the end."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n"
                "    try:\n"
                "        return x\n"
                "    except Exception:\n"
                "        return 0\n"
                "    finally:\n"
                "        pass\n"
            )
            assert ("return x", "end", "then") in arrows
            assert not [arrow for arrow in arrows if "finally" in arrow]
        except Exception:
            raise
        finally:
            pass

    def test_break_continue_and_else_of_a_loop(self) -> None:
        """'continue' goes to the loop, 'break' behind it and past its else part."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n"
                "    for i in x:\n"
                "        if i:\n"
                "            continue\n"
                "        break\n"
                "    else:\n"
                "        x.empty()\n"
                "    x.done()\n"
            )
            assert ("continue", "for i in x", "next round") in arrows
            assert ("for i in x", "x.empty()", "done") in arrows
            into_done = {arrow[0] for arrow in arrows if arrow[1] == "x.done()"}
            assert into_done == {"break", "x.empty()"}
        except Exception:
            raise
        finally:
            pass

    def test_an_endless_loop_has_no_done_way(self) -> None:
        """'while True' is only left by its break."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n    while True:\n        if x.pop():\n            break\n"
            )
            assert {arrow[0] for arrow in arrows if arrow[1] == "end"} == {"break"}
        except Exception:
            raise
        finally:
            pass

    def test_with_and_match_are_walked_like_blocks(self) -> None:
        """A return inside 'with' and each case of a match keep their own way."""
        try:
            arrows = self.c_Arrows(
                "def f(x):\n"
                "    with x.lock as held:\n"
                "        match held:\n"
                "            case 1:\n"
                "                return 1\n"
                "            case [a] if a:\n"
                "                a.run()\n"
            )
            assert ("with x.lock as held", "match held", "next") in arrows
            assert ("match held", "return 1", "case 1") in arrows
            assert ("match held", "a.run()", "case [a] if a") in arrows
            assert ("match held", "end", "no case fits") in arrows
        except Exception:
            raise
        finally:
            pass

    def test_a_long_step_keeps_its_whole_text(self) -> None:
        """A change at the end of a long statement changes the flowchart."""
        try:
            call = f"x.run({', '.join(['value'] * 40)}, last=1)"
            arrows = self.c_Arrows(f"def f(x):\n    {call}\n")
            assert (call, "end", "then") in arrows
        except Exception:
            raise
        finally:
            pass

    def test_an_inner_function_gets_its_own_flowchart(self) -> None:
        """The outer chart names the inner function; its steps stand in outer.inner."""
        try:
            source = "def f(x):\n    def g(y):\n        return y\n    return g(x)\n"
            function = ast.parse(source).body[0]
            assert isinstance(function, ast.FunctionDef)
            built = {name: graph for name, _node, graph in CfgBuilder().m_build_all(function)}
            assert list(built) == ["f", "f.g"]
            outer, inner = built["f"]["nodes"], built["f.g"]["nodes"]
            assert isinstance(outer, list) and isinstance(inner, list)
            assert [node[2] for node in outer] == ["enter f()", "def g(y)", "return g(x)", "end"]
            assert [node[2] for node in inner] == ["enter f.g()", "return y", "end"]
        except Exception:
            raise
        finally:
            pass
