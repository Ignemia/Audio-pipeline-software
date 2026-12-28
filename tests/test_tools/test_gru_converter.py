"""GRUs become gated neurons and evolved networks become GRUs, both without learning anew."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.gene_gates import GeneGates

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestGruConverter:
    """Checked with the GRU of PyTorch and the network HYBRID trains."""

    @staticmethod
    def c_Gru(units: int, seed: int = 0) -> dict[str, Any]:
        """Return a GRU of two layers with random values, as the trainer stores it."""
        try:
            torch.manual_seed(seed)
            gru = torch.nn.GRU(16, units, 2, batch_first=True)
            head = torch.nn.Linear(units, N.OUTPUT_COUNT)
            with torch.no_grad():
                head.weight.mul_(4.0)
            return {"gru": gru.state_dict(), "head": head.state_dict()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Ask(genome: Any, sound: Any) -> Any:
        """Return the answers of an evolved network, (scenes, hops, outputs)."""
        try:
            from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork

            with torch.no_grad():
                return EvolvedTorchNetwork(torch, [genome], 16, "cpu").m_forward(sound)[0]
        except Exception:
            raise
        finally:
            pass

    def test_gru_to_neurons(self, tmp_path: Path) -> None:
        """The copy answers like the GRU; fewer units are chosen by their influence."""
        try:
            from tools.vad_training.gru_converter import GruConverter
            from tools.vad_training.gru_player import GruPlayer

            stored = self.c_Gru(9)
            pattern = Networks.c_Genomes(tmp_path, 1)[0]
            sound = torch.randn(6, 80, 16)
            wanted = GruPlayer(torch, stored, "cpu").m_answers(sound)
            whole = GruConverter.s_ToEvolved(stored, pattern, sound.numpy())
            assert sorted(whole.layer_plan.values()) == 9 * [0] + 9 * [1]
            assert len(whole.nodes) == 18 + N.OUTPUT_COUNT and all(GeneGates.s_Neurons(whole))
            away = float((self.c_Ask(whole, sound) - wanted)[:, 10:].abs().mean())
            spread = float(wanted.std())
            assert away < 0.05 * spread, "the same but for the bias inside the reset gate"
            small = GruConverter.s_ToEvolved(stored, pattern, sound.numpy(), (4, 3))
            assert sorted(small.layer_plan.values()) == 4 * [0] + 3 * [1]
        except Exception:
            raise
        finally:
            pass

    def test_trait_units_become_goal_neurons(self, tmp_path: Path) -> None:
        """What a trait unit learned goes into its goal neuron, and the gate decides alike."""
        try:
            from tools.vad_training.answer_neurons import AnswerNeurons
            from tools.vad_training.answer_wiring import AnswerWiring
            from tools.vad_training.gru_converter import GruConverter
            from tools.vad_training.gru_player import GruPlayer
            from tools.vad_training.specialist_founder import SpecialistFounder

            stored: dict[str, Any] = {**self.c_Gru(9), "traits": 3}
            sound = torch.randn(6, 80, 16)
            wanted = GruPlayer(torch, stored, "cpu").m_answers(sound)[:, 10:]
            genome = GruConverter.s_ToEvolved(
                stored, Networks.c_Genomes(tmp_path, 1)[0], sound.numpy())
            assert genome.answers == AnswerNeurons.KEYS
            assert [genome.layer_plan[key] for key in genome.answers] == [2, 2, 2]
            assert {source for source, target in genome.connections if target == N.OPEN} == set(
                genome.answers)
            learned = stored["head"]["weight"][1:4]
            for place, key in enumerate(genome.answers):
                found = [link.weight for (_, target), link in genome.connections.items()
                         if target == key]
                assert sorted(found) == pytest.approx(sorted(learned[place].tolist()), abs=1e-5)
            gate = self.c_Ask(genome, sound)[:, 10:, N.OPEN]
            sure = wanted[..., N.OPEN].abs() > 0.5
            assert float(((gate > 0) == (wanted[..., N.OPEN] > 0))[sure].float().mean()) > 0.9
            SpecialistFounder.s_Single(genome)
            AnswerWiring.s_Order(genome, None, genome.answers)
            again = self.c_Ask(genome, sound)[:, 10:, N.OPEN]
            assert float((again - gate).abs().max()) < 0.1, "only links of hardly any weight grow"
        except Exception:
            raise
        finally:
            pass

    def test_neurons_to_gru(self, tmp_path: Path) -> None:
        """Hidden layers, recurrent links and gates survive; several GRUs work side by side."""
        try:
            from tools.vad_training.champion_seeder.utils import Champion_Grow_Gru
            from tools.vad_training.gru_converter import GruConverter
            from tools.vad_training.gru_player import GruPlayer

            torch.manual_seed(0)
            sound, alike = torch.randn(4, 10, 16).repeat_interleave(12, dim=1), []
            for genome in Networks.c_Genomes(tmp_path, 14, 0.5)[6:]:
                wanted = torch.tanh(GruConverter.LEVEL * self.c_Ask(genome, sound)[:, 10:])
                values = GruConverter.s_FromEvolved(torch, genome)
                found = GruPlayer(torch, values, "cpu").m_answers(sound)[:, 10:]
                for output in range(N.OUTPUT_COUNT):
                    one, two = wanted[..., output].flatten(), found[..., output].flatten()
                    if float(one.std()) > 0.05:
                        alike.append(float(torch.corrcoef(torch.stack([one, two]))[0, 1]))
                    assert float((one - two).abs().mean()) < 0.2
            assert len(alike) > 40 and np.mean(alike) > 0.98 and min(alike) > 0.8
            one, two = self.c_Gru(9), self.c_Gru(5, 1)
            shares = np.full((2, N.OUTPUT_COUNT), 0.5)
            joined = GruConverter.s_Beside(torch, [one, two], shares)
            whole = Champion_Grow_Gru(torch, joined, 20, 2) or {}
            heads = [GruPlayer(torch, part, "cpu").m_answers(sound) for part in (one, two, whole)]
            mean = 0.5 * (torch.atanh(heads[0]) + torch.atanh(heads[1]))
            np.testing.assert_allclose(heads[2].numpy(), torch.tanh(mean).numpy(), atol=0.05)
        except Exception:
            raise
        finally:
            pass

    def test_founder_keeps_the_best_and_the_limit(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A network joins only when it beats the GRU, loses little and is not too large."""
        try:
            from tools.vad_training.formant_tensor_data import FormantTensorData
            from tools.vad_training.gru_founder import GruFounder
            from tools.vad_training.teacher_judge import TeacherJudge
            from tools.vad_training.teacher_rating import TeacherRating

            data = FormantTensorData(Problem.c_Cache(tmp_path), torch)
            judge = TeacherJudge(torch, data, TeacherRating())
            founder, stored = GruFounder(torch, judge), self.c_Gru(8)
            rate, known = TeacherJudge.m_rate_gru, {"gru": 0.0}

            def Rate(asked: TeacherJudge, values: dict[str, Any]) -> float:
                """The stored GRU scores what the test says, every converted network its own."""
                return known["gru"] if values is stored else rate(asked, values)

            monkeypatch.setattr(TeacherJudge, "m_rate_gru", Rate)
            assert founder.m_build(stored, tmp_path, 192) is None, "no networks were given"
            genomes = Networks.c_Genomes(tmp_path, 6, 0.3)
            place = tmp_path / founder.FILE
            place.write_bytes(pickle.dumps({"neat": genomes[2:4], "hybrid": genomes[:3:-1]}))
            monkeypatch.setattr(GruFounder, "WORST", 1.0)
            whole = founder.m_build(stored, tmp_path, 192)
            assert whole is not None and whole["head"]["weight"].shape == (N.OUTPUT_COUNT, 192)
            assert capsys.readouterr().out.count("units: rating") == 2, "the first one is taken"
            np.testing.assert_array_equal(
                whole["gru"]["weight_ih_l0"][:8].numpy(), stored["gru"]["weight_ih_l0"][:8].numpy()
            )
            assert founder.m_build(stored, tmp_path, 12) is None, "no room"
            known["gru"] = 1.0
            assert founder.m_build(stored, tmp_path, 192) is None, "none beats this GRU"
            known["gru"] = 0.0
            monkeypatch.setattr(GruFounder, "WORST", -1e9)
            assert founder.m_build(stored, tmp_path, 192) is None
            assert "not used" in capsys.readouterr().out
            assert founder.m_build(self.c_Single(), tmp_path, 192) is None, "one layer only"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Single() -> dict[str, Any]:
        """Return a GRU with one layer."""
        try:
            gru = torch.nn.GRU(16, 4, 1, batch_first=True)
            head = torch.nn.Linear(4, N.OUTPUT_COUNT)
            return {"gru": gru.state_dict(), "head": head.state_dict()}
        except Exception:
            raise
        finally:
            pass
