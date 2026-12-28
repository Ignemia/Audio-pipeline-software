"""A GRU with trait units is drawn as it decides: through them to "open", and nothing else."""

import pytest

from tools.vad_training.evolution_run_store.utils import Run_Network_Size
from tools.vad_training.formant_gradient_trainer.utils import Formant_Gru_View
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.network_canvas.utils import Network_From_Model

torch = pytest.importorskip("torch")


class TestGruView:
    """The drawing of a GRU."""

    def test_trait_units_stand_between_the_units_and_the_gate(self) -> None:
        """They are named, the gate is the only output and the refusing ones shut it."""
        try:
            torch.manual_seed(0)
            stack = GruStack(torch, (8, 6), 0.0, "cpu")
            plain = stack.m_values()
            stack.m_start_traits(3)
            values = stack.m_values()
            view = Formant_Gru_View(values["gru"], values["head"], {}, values["traits"])
            assert view["outputs"] == 1 and list(view["names"].values()) == [
                "own sound",
                "refuses voices",
                "refuses noise",
            ]
            drawn = Network_From_Model(view)
            named = {node["name"]: node["id"] for node in drawn["nodes"] if node["name"]}
            opened = {
                link["source"]: link["weight"] for link in drawn["links"] if link["target"] == 0
            }
            assert opened[named["own sound"]] > 0.0 > opened[named["refuses voices"]]
            assert set(opened) == {named[name] for name in named if name.startswith(("own", "ref"))}
            old = Formant_Gru_View(plain["gru"], plain["head"], {})
            assert old["outputs"] == plain["head"]["weight"].shape[0] and not old["names"]
            assert Run_Network_Size(view) == Run_Network_Size(old), "the same GRU"
        except Exception:
            raise
        finally:
            pass
