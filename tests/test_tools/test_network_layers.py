"""Neurons that read a neuron of their own layer stand a step to its right."""

from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools import test_design_board as board_tests
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import (
    HIDDEN_ID,
    SPAN_SHARE,
    Network_Curve,
    Network_From_Model,
    Network_Label,
    Network_Label_Places,
    Network_Levels,
    Network_Places,
    Network_Trim,
    Network_Within,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class TestNetworkLayers:
    """Small networks of one hidden layer, built by hand."""

    @staticmethod
    def c_View(count: int, inside: list[tuple[int, int]]) -> dict[str, Any]:
        """One layer of hidden neurons that all feed speech; inside holds (source, target)."""
        try:
            keys = [N.OUTPUT_COUNT + number for number in range(count)]
            nodes = [{"id": -1, "layer": -1, "memory": None, "gated": False}]
            nodes += [{"id": key, "layer": 0, "memory": None, "gated": False} for key in keys]
            nodes.append({"id": 0, "layer": 1, "memory": None, "gated": False})
            pairs = [(-1, key) for key in keys] + [(key, 0) for key in keys]
            pairs += [(keys[source], keys[target]) for source, target in inside]
            links = [{"source": source, "target": target, "weight": 1.0,
                      "back": source in keys and target in keys} for source, target in pairs]
            return {"nodes": nodes, "links": links}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Steps(view: dict[str, Any]) -> list[int]:
        """Return the steps of the hidden neurons in their order."""
        try:
            levels = Network_Levels(view)
            return [levels.get(node["id"], 0) for node in view["nodes"]
                    if node["id"] >= N.OUTPUT_COUNT]
        except Exception:
            raise
        finally:
            pass

    def test_chain_steps_right_in_any_order(self) -> None:
        """A feeds B feeds C, also when the reader is numbered before its source."""
        try:
            assert self.c_Steps(self.c_View(4, [(0, 1), (1, 2)])) == [0, 1, 2, 0]
            assert self.c_Steps(self.c_View(3, [(2, 1), (1, 0)])) == [2, 1, 0]
            view = self.c_View(3, [(0, 1), (1, 2)])
            places = Network_Places(view, 900.0, 600.0)
            across = [places[N.OUTPUT_COUNT + number][0] for number in range(3)]
            assert across[0] < across[1] < across[2]
            assert across[1] - across[0] == pytest.approx(across[2] - across[1])
            assert Network_Within(view, Network_Levels(view)) == {
                (N.OUTPUT_COUNT, N.OUTPUT_COUNT + 1),
                (N.OUTPUT_COUNT + 1, N.OUTPUT_COUNT + 2),
            }
        except Exception:
            raise
        finally:
            pass

    def test_loops_and_self_links_end(self) -> None:
        """A mutual pair stands one step apart, a self link moves nothing, a ring is cut once."""
        try:
            assert self.c_Steps(self.c_View(3, [(0, 1), (1, 0), (2, 2)])) == [0, 1, 0]
            assert self.c_Steps(self.c_View(3, [(0, 1), (1, 2), (2, 0)])) == [0, 1, 2]
            long = [(number, number + 1) for number in range(1999)] + [(1999, 0)]
            assert self.c_Steps(self.c_View(2000, long))[-1] == 1999
        except Exception:
            raise
        finally:
            pass

    def test_offsets_stay_in_the_gap_and_columns_stay(self) -> None:
        """The deepest neuron uses less than half the gap; inputs and outputs do not move."""
        try:
            view = self.c_View(40, [(number, number + 1) for number in range(39)])
            straight = Network_Places(view, 900.0, 600.0, {})
            stepped = Network_Places(view, 900.0, 600.0)
            gap = straight[0][0] - straight[N.OUTPUT_COUNT][0]
            for key, (x, y) in stepped.items():
                assert y == straight[key][1]
                if key < N.OUTPUT_COUNT:
                    assert x == straight[key][0]
                else:
                    assert 0.0 <= x - straight[key][0] <= SPAN_SHARE * gap + 1e-6
            assert stepped[N.OUTPUT_COUNT + 39][0] > straight[N.OUTPUT_COUNT + 39][0]
        except Exception:
            raise
        finally:
            pass

    def test_gru_and_dense_layers_stay_straight(self) -> None:
        """Units that all read each other get no steps, in a GRU also with only some links."""
        try:
            every = [(a, b) for a in range(5) for b in range(5) if a != b]
            assert self.c_Steps(self.c_View(5, every)) == [0] * 5
            model = {
                "inputs": 1, "outputs": 1, "layers": [0, 0, 1], "kind": "gru",
                "links": [[0, 0, 1.0], [1, 1, 1.0], [2, 1, 1.0], [2, 2, 1.0]],
            }
            view = Network_Trim(Network_From_Model(model))
            assert view["kind"] == "gru" and Network_Levels(view) == {}
            places = Network_Places(view, 900.0, 600.0)
            assert places[HIDDEN_ID][0] == places[HIDDEN_ID + 1][0]
            assert Network_Levels({**view, "kind": "neat"})[HIDDEN_ID + 1] == 1
        except Exception:
            raise
        finally:
            pass

    def test_slanted_links_of_a_pair_stay_apart(self) -> None:
        """Both directions bow to different sides; straight above each other they bow as before."""
        try:
            low, high = (100.0, 300.0), (130.0, 100.0)
            there = Network_Curve(low, high, True, True)
            back = Network_Curve(high, low, True, True)
            assert abs(there[12][0] - back[12][0]) > 5.0
            above = (100.0, 100.0)
            assert Network_Curve(low, above, True, True) == Network_Curve(low, above, True)
        except Exception:
            raise
        finally:
            pass

    def test_hand_placed_neurons_stay(self) -> None:
        """A neuron put somewhere stays there; only the others are stepped."""
        window: Any = board_tests.TestDesignBoard.c_Window()
        try:
            canvas = NetworkCanvas(window)
            first, second, third = (N.OUTPUT_COUNT + number for number in range(3))
            canvas.m_set_places({second: (0.25, 0.75)})
            assert canvas.m_show(self.c_View(3, [(0, 1), (1, 2)]))
            hidden = "_NetworkCanvas__m_"
            assert getattr(canvas, hidden + "arrange")(900.0, 600.0)
            places = getattr(canvas, hidden + "places")
            assert places[second] == (225.0, 450.0)
            assert places[third][0] > places[first][0]
        except Exception:
            raise
        finally:
            window.destroy()

    def test_click_shows_weights_and_delays(self) -> None:
        """A clicked neuron tells about each of its links; a delay only where there is one."""
        window: Any = board_tests.TestDesignBoard.c_Window()
        try:
            canvas, host = NetworkCanvas(window), TorchModuleHost()
            view = self.c_View(3, [(0, 1), (1, 2), (1, 1)])
            first, second = N.OUTPUT_COUNT, N.OUTPUT_COUNT + 1
            for link, weight, back in zip(
                [one for one in view["links"] if one["source"] >= N.OUTPUT_COUNT
                 and one["target"] >= N.OUTPUT_COUNT], (0.5, -1.25, 2.0), (False, True, True),
                strict=True,
            ):
                link.update(weight=weight, back=back)
            assert canvas.m_show(view)
            hidden = "_NetworkCanvas__m_"
            assert getattr(canvas, hidden + "arrange")(900.0, 600.0)
            picture = host.m_require("PIL.Image").new("RGB", (1800, 1200))
            brush = host.m_require("PIL.ImageDraw").Draw(picture, "RGBA")
            written: list[str] = []
            real = brush.text
            brush.text = lambda place, text, *more: (written.append(text), real(place, text, *more))
            paint = getattr(canvas, hidden + "paint_labels")
            assert not paint(brush) and not written, "nothing was clicked"
            assert canvas.m_select((second,)) and paint(brush)
            assert {"+0.50", "-1.25 \u00b7 20 ms late", "+2.00 \u00b7 20 ms late"} <= set(written)
            written.clear()
            assert canvas.m_select((first, second)) and paint(brush) and written == ["+0.50"]
            gate = {"weight": 0.0, "gates": (-1.1, 0.0), "back": False}
            assert Network_Label(gate) == "hold -1.10", "it reaches only a gate"
            assert Network_Label({**gate, "weight": 0.004, "gates": (0.0, 2.0)}) == (
                "+0.004 \u00b7 reset +2.00")
            assert Network_Label({"weight": 0.0, "back": False}) == "only a gate"
            model = {"inputs": 16, "outputs": N.OUTPUT_COUNT, "layers": [0, *[1] * N.OUTPUT_COUNT],
                     "links": [[0, 2, 0.5]], "gates": [[[0, 2, 1.5]], [[0, 3, -2.0]]]}
            told = [Network_Label(link) for link in Network_From_Model(model)["links"]]
            assert told == ["+0.50 \u00b7 hold +1.50", "reset -2.00"], "from a file as well"
        except Exception:
            raise
        finally:
            window.destroy()

    def test_labels_stay_apart(self) -> None:
        """Many links to one neuron: no two labels cover each other."""
        try:
            count = 30
            links = [{"source": -place - 1, "target": 5, "weight": 1.0, "back": False}
                     for place in range(count)]
            lines = [Network_Curve((100.0, 20.0 * place), (800.0, 300.0), False)
                     for place in range(count)]
            spots = Network_Label_Places(links, lines, 5, [(40.0, 15.0)] * count)
            assert all(abs(a - c) >= 40.0 or abs(b - d) >= 15.0
                       for place, (a, b) in enumerate(spots) for c, d in spots[:place])
        except Exception:
            raise
        finally:
            pass
