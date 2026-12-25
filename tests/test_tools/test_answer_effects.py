"""What leaves a network is what its answers miss least."""

import copy
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_specialist_slimmer import TestSpecialistSlimmer as Slim
from tools.vad_training.answer_effects import AnswerEffects
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates

pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestAnswerEffects:
    """On the processor with made-up sound."""

    @staticmethod
    def c_Answers(genome: Any, sound: Any) -> Any:
        """Return the opening and the kinds after the first hops."""
        try:
            network = EvolvedTorchNetwork(torch, [genome], K.BAND_COUNT, "cpu")
            with torch.no_grad():
                return network.m_forward(sound)[0, :, 10:, : N.BAND_FIRST]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", [GeneGates.VALUE, *GeneGates.KINDS])
    def test_a_constant_neuron_goes_unnoticed(self, tmp_path: Path, name: str) -> None:
        """The loudest neuron says nothing when it never changes: its average stays behind."""
        try:
            torch.manual_seed(3)
            whole = Slim.c_Whole(tmp_path)
            listener = next(key for key in whole.nodes if key >= N.OUTPUT_COUNT)
            steady = max(whole.nodes) + 1
            whole.nodes[steady] = copy.deepcopy(whole.nodes[listener])
            whole.nodes[steady].key, whole.nodes[steady].bias = steady, 1.0
            whole.nodes[steady].time_constant = 1.0
            whole.layer_plan[steady] = 0
            link = GeneGates.s_Plain(copy.deepcopy(next(iter(whole.connections.values()))))
            link.key, link.enabled, link.weight = (steady, listener), True, 0.0
            setattr(link, name, 1.5)
            if name != GeneGates.VALUE:  # another link keeps the gate alive
                other = next(ends for ends in whole.connections if ends[1] == listener)
                setattr(whole.connections[other], name, 0.4)
            whole.connections[link.key] = link
            sound = torch.randn(4, 80, K.BAND_COUNT)
            fixed = {key for key in whole.nodes if key != steady}
            effects = AnswerEffects(torch, whole, sound, "cpu")
            child = effects.m_smaller(1.0, 0.0, fixed, set())
            assert steady not in child.nodes and steady in whole.nodes
            before, after = self.c_Answers(whole, sound), self.c_Answers(child, sound)
            settled = 20  # hops: the steady neuron is still silent at the very first one
            assert float((before - after)[:, settled:].abs().max()) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_effects_foretell_the_change(self, tmp_path: Path) -> None:
        """A weak link moves the answers by as much as its effect says."""
        try:
            torch.manual_seed(4)
            whole, sound = Slim.c_Whole(tmp_path), torch.randn(4, 40, K.BAND_COUNT)
            ends = next(ends for ends in whole.connections
                        if ends[0] < 0 and ends[1] >= N.OUTPUT_COUNT)
            whole.connections[ends].weight = 0.01
            network = EvolvedTorchNetwork(torch, [whole] * 256, K.BAND_COUNT, "cpu")
            average, links, _ = network.m_effects(sound, N.BAND_FIRST, 10)
            child = copy.deepcopy(whole)
            child.nodes[ends[1]].bias += 0.01 * average[ends[0]]
            del child.connections[ends]
            moved = self.c_Answers(whole, sound) - self.c_Answers(child, sound)
            assert links[ends, GeneGates.VALUE] == pytest.approx(
                float(moved.square().sum()), rel=0.4
            )
        except Exception:
            raise
        finally:
            pass
