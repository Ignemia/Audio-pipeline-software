"""The joined network gets smaller, and a detected voice still overrides noise."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as App
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tools.vad_training.answer_effects import AnswerEffects
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_slimmer import SpecialistSlimmer
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestSpecialistSlimmer:
    """Everything on the processor with a few made-up scenes."""

    @staticmethod
    def c_Whole(folder: Path) -> Any:
        """A joined network."""
        try:
            return SpecialistJoiner.s_Join(
                Joined.c_Parts(folder), Joined.SETTING, np.linspace(-0.9, 0.9, 10)
            )
        except Exception:
            raise
        finally:
            pass


    @staticmethod
    def c_Frame(genome: Any, whole: Any) -> dict[Any, Any]:
        """Return every value that makes a voice override noise."""
        try:
            fixed, _ = SpecialistJoiner.s_Frame(whole)
            values: dict[Any, Any] = {ends: (link.weight, link.enabled)
                                      for ends, link in genome.connections.items()
                                      if ends[1] in fixed}
            values.update({key: (genome.nodes[key].bias, genome.nodes[key].time_constant)
                           for key in fixed})
            return values
        except Exception:
            raise
        finally:
            pass


    def test_small_versions_keep_the_gate_rule(self, tmp_path: Path) -> None:
        """Again and again smaller: the frame stays exactly, the app still runs the network."""
        try:
            whole = self.c_Whole(tmp_path)
            before, version = Population_Size(whole), whole
            scenes = torch.randn(4, 40, K.BAND_COUNT)
            for _ in range(5):
                effects = AnswerEffects(torch, version, scenes, "cpu")
                version = SpecialistSlimmer.s_Smaller(effects, whole, 0.3, 0.4)
                assert self.c_Frame(version, whole) == self.c_Frame(whole, whole)
                _, asked = SpecialistJoiner.s_Frame(whole)
                assert asked <= set(version.nodes) and len(asked) == len(VoiceKind)
            after = Population_Size(version)
            assert after["neurons"] < 0.6 * before["neurons"]
            assert after["links"] < 0.3 * before["links"]
            sound = np.random.default_rng(1).normal(0.0, 1.0, (30, K.BAND_COUNT))
            assert np.isfinite(App.c_App(version, sound)).all()
        except Exception:
            raise
        finally:
            pass


    def test_frozen_neurons_do_not_learn(self, tmp_path: Path) -> None:
        """Training moves the specialists' values and leaves the frame alone."""
        try:
            whole = self.c_Whole(tmp_path)
            fixed, _ = SpecialistJoiner.s_Frame(whole)
            network = EvolvedTorchNetwork(torch, [whole, whole], K.BAND_COUNT, "cpu")
            network.m_freeze(fixed)
            optimiser = torch.optim.AdamW(network.m_get_parameters(), lr=0.1)
            for _ in range(3):
                optimiser.zero_grad()
                network.m_forward(torch.randn(2, 20, K.BAND_COUNT)).sum().backward()
                optimiser.step()
                network.m_keep_limits()
            tuned = network.m_genome(1)
            frame, wanted = self.c_Frame(tuned, whole), self.c_Frame(whole, whole)
            for place, values in wanted.items():
                assert frame[place] == pytest.approx(values, abs=1e-6)
            assert any(abs(link.weight - whole.connections[ends].weight) > 0.01
                       for ends, link in tuned.connections.items() if ends[1] not in fixed)
        except Exception:
            raise
        finally:
            pass


    def test_choice_prefers_small_then_good(self, tmp_path: Path) -> None:
        """Too bad is out; the smaller one wins until the wanted size, then the better one."""
        try:
            data: Any = SimpleNamespace(m_device="cpu")
            slimmer: Any = SpecialistSlimmer(torch, data, TrainingRating(), tmp_path)
            named = {"facts": {"kinds": [0.7, 0.8, None], "opening_error": 0.1}}
            slimmer.m_set_floors({"quality": 0.9, **named})
            assert SpecialistSlimmer.s_Floor(0.9) == pytest.approx(0.86)
            assert SpecialistSlimmer.s_Floor(0.3) == 0.3, "the whole network is always good"
            entries = [{"share": share, "quality": quality, **named} for share, quality in
                       ((1.0, 0.9), (0.2, 0.85), (0.5, 0.87), (0.25, 0.87), (0.29, 0.88))]
            shares = [entry["share"] for entry in slimmer.m_choose(entries)]
            assert shares == [0.29, 0.25, 0.5, 1.0]
            twice = slimmer.m_choose([*entries, *entries])
            assert [entry["share"] for entry in twice] == shares, "the same one again is no parent"
            for kinds, wrong in (([0.7, 0.5, None], 0.1), ([0.7, 0.8, None], 0.2)):
                facts = {"kinds": kinds, "opening_error": wrong}
                lost = {"share": 0.1, "quality": 0.95, "facts": facts}
                assert lost not in slimmer.m_choose([*entries, lost]), "a task got lost"
        except Exception:
            raise
        finally:
            pass


    def test_slims_and_goes_on_after_a_stop(self, tmp_path: Path) -> None:
        """A short run writes what the window reads, stops on command and continues."""
        try:
            whole, folder = self.c_Whole(tmp_path), tmp_path / "small"
            dice = np.random.default_rng(2)
            labels = np.repeat(dice.integers(0, 4, (12, 4), dtype=np.int8), 25, axis=1)
            split = (
                torch.from_numpy(dice.normal(0.0, 1.0, (12, 100, K.BAND_COUNT)).astype(np.float32)),
                torch.from_numpy(labels), torch.full((12, 10), float("nan")),
            )
            data: Any = SimpleNamespace(m_device="cpu", m_get=lambda _: split,
                                   m_scale=(np.zeros(K.BAND_COUNT), np.ones(K.BAND_COUNT)))
            plan = TrainingSettings("hybrid")
            plan.m_change({"train_seconds": 0.3, "scenes": 8, "excerpt": 1})
            plan.m_save(folder)
            rule = TrainingRating()
            slimmer: Any = SpecialistSlimmer(torch, data, rule, folder)
            made = slimmer.m_slim(whole, 0.02)
            assert made is not None and self.c_Frame(made, whole) == self.c_Frame(whole, whole)
            status = EvolutionRunFolder(folder).m_read_status()
            assert status["state"] == "finished" and status["facts"]["links"] > 0
            assert (folder / "best_model.json").is_file() and (folder / "history.jsonl").is_file()
            again: Any = SpecialistSlimmer(torch, data, rule, folder)
            EvolutionRunFolder(folder).m_send_command(EvolutionRunFolder.STOP, "test")
            assert again.m_slim(whole, 1.0) is None
            assert EvolutionRunFolder(folder).m_read_status()["generation"] >= status["generation"]
            assert N.OPEN in made.nodes
        except Exception:
            raise
        finally:
            pass
