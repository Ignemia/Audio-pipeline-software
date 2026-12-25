"""Names and places in the drawings of the specialists' application."""

import pytest

from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.progress_chart import ProgressChart

pytest.importorskip("neat")


class TestProgressChart:
    """Only numbers; no window."""

    def test_lookback_inputs_have_names(self) -> None:
        """Only those in use are drawn, with band, meaning and time."""
        try:
            model = {"inputs": 48, "outputs": 1, "layers": [0], "leak": [1.0], "bias": [0.0],
                     "links": [[0, 2, 1.0], [0, 16, 1.0], [0, 33, 1.0]], "gates": [],
                     "lookback_ms": [400.0]}
            names = [node["name"] for node in Network_From_Model(model)["nodes"] if node["id"] < 0]
            assert len(names) == 18 and names[-2:] == [
                "100-200 Hz average 400 ms", "200-300 Hz movement 400 ms"]
        except Exception:
            raise
        finally:
            pass

    def test_curve_places(self) -> None:
        """A step is as wide as its minutes; one half done fills half of it."""
        try:
            steps = [{"minutes": 10.0, "used": 1.0, "values": [0.5, 1.0]},
                     {"minutes": 30.0, "used": 0.5, "values": [0.75]}]
            begins, spots, low = ProgressChart.s_Spots(steps, 0.0, 400.0, 0.0, 100.0)
            assert begins == [0.0, 100.0] and low == 0.5
            assert spots == [(50.0, 100.0), (100.0, 0.0), (250.0, 50.0)]
        except Exception:
            raise
        finally:
            pass
