"""Networks are drawn whole; clicks find their neurons and connections."""

import random
import sys
from collections.abc import Iterator
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.support.desktop_script import DesktopScript
from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.network_drawing import NetworkDrawing
from tools.desktop_ui.network_drawing.utils import (
    Drawing_Curves,
    Drawing_Prepare,
    Drawing_Spread,
)
from tools.vad_training.network_canvas.utils import Network_Levels, Network_Places
from tools.vad_training.torch_module_host import TorchModuleHost


class TestNetworkDrawing:
    """Random networks."""

    @staticmethod
    def c_View(hidden: int, count: int) -> dict[str, Any]:
        """Return a network with some hidden neurons in three layers and many connections."""
        try:
            dice = random.Random(hidden)
            nodes = [{"id": -place - 1, "layer": -1} for place in range(N.INPUT_COUNT)]
            nodes += [{"id": place, "layer": 3} for place in range(N.OUTPUT_COUNT)]
            nodes += [{"id": 1000 + place, "layer": place % 3} for place in range(hidden)]
            nodes = [{"memory": 20.0, "bias": 0.0, "gated": False, **node} for node in nodes]
            layers = {node["id"]: node["layer"] for node in nodes}
            pairs: set[tuple[int, int]] = {(1000 + place, 0) for place in range(hidden)}
            while len(pairs) < count:
                pairs.add((dice.choice(nodes)["id"], dice.choice(nodes[N.INPUT_COUNT:])["id"]))
            return {"nodes": nodes, "links": [
                {"source": source, "target": target, "weight": dice.uniform(-2.0, 2.0),
                 "gates": (), "back": source >= 0 and layers[source] >= layers[target]}
                for source, target in sorted(pairs)]}
        except Exception:
            raise
        finally:
            pass

    def test_the_same_layout(self) -> None:
        """Spreading a finished layout gives what a layout for that size would give."""
        try:
            view = Drawing_Prepare(self.c_View(20, 300))
            assert Drawing_Prepare(view) is view, "it is worked out once"
            wanted = Network_Places(view, 1300.0, 700.0, Network_Levels(view))
            places = Drawing_Spread(view["places"], (1300, 700), 1.0)
            assert places.keys() == wanted.keys()
            for key, place in places.items():
                assert place == pytest.approx(wanted[key], abs=1e-6)
            curves = Drawing_Curves(view, places)
            for link, curve in zip(view["links"], curves, strict=True):
                assert curve[0] == pytest.approx(places[link["source"]])
                assert curve[-1] == pytest.approx(places[link["target"]])
            wide = Drawing_Spread(view["places"], (1300, 700), 1.0, names=200.0)
            assert min(x for x, _ in wide.values()) == pytest.approx(200.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
    def test_finds(self) -> None:
        """Also when it is zoomed; the largest network is drawn whole."""
        try:
            pytest.importorskip("dearpygui")
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            loop, made, problems = DesktopLoop(), list[NetworkDrawing](), list[str]()

            def Build() -> bool:
                """The drawing alone in the window."""
                with ui.window() as window, ui.child_window(width=-1, height=-1) as place:
                    pass
                made.append(NetworkDrawing(place, loop.m_theme))
                ui.set_primary_window(window, True)
                return True

            def Steps(script: DesktopScript) -> Iterator[Any]:
                """Click, zoom with the wheel, click again, move, and show everything."""
                net = made[0]
                yield
                yield
                assert not net.m_show(None, "nothing yet")
                assert net.m_fit()
                net.m_show(self.c_View(6, 60))
                yield
                view = Drawing_Prepare(self.c_View(6, 60))
                canvas = script.m_ui.get_item_rect_min(net.m_canvas)

                def Look(item: tuple[int, ...]) -> tuple[int, int]:
                    """Return where a neuron, or the middle of a connection, is on the screen."""
                    held = vars(net)
                    ends = [(link["source"], link["target"]) for link in view["links"]]
                    x, y = held["_NetworkDrawing__m_places"][item[0]] if len(item) == 1 else (
                        held["_NetworkDrawing__m_curves"][ends.index((item[0], item[1]))][12])
                    return (round(canvas[0] + net.m_offset[0] + net.m_zoom * x),
                            round(canvas[1] + net.m_offset[1] + net.m_zoom * y))

                neuron = Look((1002,))
                yield from script.m_mouse(neuron)
                assert net.m_picked == (1002,)
                yield from script.m_mouse((round(canvas[0]) + 3, round(canvas[1]) + 3))
                assert net.m_picked is None, "a click beside everything removes the weights"
                yield from script.m_mouse(neuron)
                script.m_wheel(3)
                for _ in range(4):
                    yield
                assert net.m_zoom == pytest.approx(NetworkDrawing.WHEEL**3)
                assert net.m_find(neuron[0] - canvas[0], neuron[1] - canvas[1]) == (1002,)
                pairs = [(link["source"], link["target"]) for link in view["links"]
                         if link["source"] != link["target"]]
                found = [net.m_find(*(spot - edge for spot, edge in zip(
                    Look(pair), canvas, strict=True))) == pair for pair in pairs]
                assert sum(found) > 0.8 * len(pairs), "connections, unless something is above"
                before = net.m_offset
                yield from script.m_mouse(neuron, (neuron[0] - 60, neuron[1] - 30))
                assert net.m_offset[0] < before[0] and net.m_picked == (1002,), "a drag moves only"
                net.m_zoom_at(-99.0, 0.0, 0.0)
                assert net.m_zoom == 1.0 and net.m_offset == (0.0, 0.0)
                large = self.c_View(150, 4000)
                net.m_show(large)
                assert net.m_picked == (1002,), "what is picked stays when it is still there"
                yield
                lines = script.m_ui.get_item_children(
                    script.m_ui.get_item_children(net.m_canvas, 2)[0], 2)
                assert len(lines) >= len(Drawing_Prepare(large)["links"])
                yield

            loop = DesktopLoop(problem=problems.append)
            script = DesktopScript(loop, Steps)
            assert loop.m_run("network", (900, 600), Build) == 0 and script.m_check()
            assert problems == []
        except Exception:
            raise
        finally:
            pass
