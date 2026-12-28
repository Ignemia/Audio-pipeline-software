"""The best network of all runs is in every NEAT generation, once unchanged and once changed."""

import copy
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tests.test_tools.test_unattended_training import FACTS
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.formant_neat_trainer.utils import Formant_Deal, Formant_Errors
from tools.vad_training.leader_watch import LeaderWatch
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestLeaderBreeding:
    """Who leads, how the copies are bred, and that the trainer deals them out."""

    @staticmethod
    def c_Leader(folder: Path) -> Any:
        """Return a trained-looking network with hidden neurons from another population."""
        try:
            folder.mkdir(parents=True, exist_ok=True)
            return pickle.loads(Path(Problem.c_Genome(folder)).read_bytes())[1]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Publish(folder: Path, error: float, genome: Any) -> bool:
        """Write what a run tells about its best network."""
        try:
            folder.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder(folder).m_write_status(
                state="running", facts={**FACTS, "opening_error": error}
            )
            (folder / EvolutionRunFolder.FRONT_RUNNER).write_bytes(pickle.dumps((1.0, genome)))
            return True
        except Exception:
            raise
        finally:
            pass

    def test_in_every_generation(self, tmp_path: Path) -> None:
        """One exact and one changed copy; the size stays; a better one takes over."""
        try:
            population = Breeding.c_Population(tmp_path)
            breeding, exact = population.reproduction, 1
            first = self.c_Leader(tmp_path / "one")
            second = copy.deepcopy(first)
            for link in second.connections.values():
                link.weight += 0.5
            for leader, name in ((first, "a"), (second, "b")):
                assert breeding.m_leaders.m_follow(name, leader)
                assert not breeding.m_leaders.m_follow(name, leader), "nothing new"
                for _ in range(3):
                    for genome in population.population.values():
                        genome.fitness = None
                    population.run(Breeding.c_Score, 1)
                    placed = breeding.m_leaders.m_get_placed()
                    assert len(set(placed)) == 2
                    assert len(population.population) == 60
                    weights = sorted(link.weight for link in leader.connections.values())
                    marks = []
                    for key in placed:
                        genome = population.population[key]
                        assert genome.key == key
                        marks.append(LikedNetwork.s_Mark(genome))
                        same = sorted(link.weight for link in genome.connections.values())
                        if len(marks) <= exact:
                            assert same == weights and len(genome.nodes) == len(leader.nodes)
                    assert marks[0] != marks[1], "the changed copy"
            assert not breeding.m_leaders.m_follow("c", None), "no network, no change"
        except Exception:
            raise
        finally:
            pass

    def test_own_best_of_a_program_training(self, tmp_path: Path) -> None:
        """A training of a program has no runs beside it: its own best network leads, so one
        that reached the goals is in the next generation.
        """
        try:
            home, rating = tmp_path / "speech" / "stage1-1", TrainingRating()
            watch = LeaderWatch(home, rating)
            assert watch.m_find() == ("", None), "nothing yet"
            assert self.c_Publish(home, 0.1, self.c_Leader(tmp_path / "made"))
            mark, genome = watch.m_find()
            assert mark.startswith("stage1-1|") and genome is not None
            assert watch.m_find()[0] == mark, "the same file is not read again"
        except Exception:
            raise
        finally:
            pass

    def test_dealing_is_only_chance(self) -> None:
        """Everybody is dealt once, and every network lands in every batch equally often."""
        try:
            dice, members, count, times = np.random.default_rng(0), 21, 3, 3000
            seen = np.zeros((members, count))
            together = 0
            for _ in range(times):
                groups = Formant_Deal(dice, members, count)
                assert sorted(np.concatenate(groups)) == list(range(members))
                assert [len(group) for group in groups] == [7, 7, 7]
                for place, group in enumerate(groups):
                    seen[group, place] += 1
                    together += {0, 1} <= set(group.tolist())
            spread = np.sqrt(times * (1 / count) * (1 - 1 / count))
            assert np.abs(seen - times / count).max() < 5.0 * spread, "no place of its own"
            assert together / times == pytest.approx(6 / 20, abs=0.05), "neighbours neither"
            assert sorted(len(group) for group in Formant_Deal(dice, 10, 4)) == [2, 2, 3, 3]
            assert sorted(Formant_Deal(dice, 5, 1)[0]) == list(range(5))
            with pytest.raises(ValueError, match="cannot be dealt"):
                Formant_Deal(dice, 2, 3)
        except Exception:
            raise
        finally:
            pass

    def test_who_leads(self, tmp_path: Path) -> None:
        """The best rating of all runs and the last round; a tie changes nothing."""
        try:
            genome = self.c_Leader(tmp_path / "one")
            watch = LeaderWatch(tmp_path / "runs/neat_seed0", TrainingRating())
            assert watch.m_find() == ("", None)
            before = copy.deepcopy(genome)
            parents = RoundParents()
            parents.m_best = before
            assert watch.m_begin(parents, lambda _: {**FACTS, "opening_error": 0.3})
            assert watch.m_find()[1] is before
            self.c_Publish(tmp_path / "runs/neat_seed0", 0.35, genome)
            assert watch.m_find()[1] is before
            self.c_Publish(tmp_path / "runs/hybrid_seed2", 0.2, genome)
            mark, leader = watch.m_find()
            assert mark.startswith("hybrid_seed2|") and leader.key == genome.key
            self.c_Publish(tmp_path / "runs/neat_seed4", 0.2, genome)
            self.c_Publish(tmp_path / "runs/gru_seed1", 0.01, genome)
            assert watch.m_find()[0] == mark, "a copy does not lead, and a GRU never does"
            self.c_Publish(tmp_path / "runs/neat_seed4", 0.1, genome)
            assert watch.m_find()[0].startswith("neat_seed4|")
        except Exception:
            raise
        finally:
            pass

    def test_trainer_deals_a_complete_generation(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """From the first generation on, also in a run that goes on from a checkpoint."""
        try:
            seen: list[tuple[int, int]] = []
            tested: list[int] = []
            leader = self.c_Leader(tmp_path / "one")
            monkeypatch.setattr(LeaderWatch, "m_find", lambda _: ("hybrid_seed9|1", leader))
            shape = (len(leader.nodes), sorted(x.weight for x in leader.connections.values()))

            def Deal(dice: Any, members: int, count: int) -> Any:
                """Look at how many are dealt."""
                seen.append((members, count))
                return Formant_Deal(dice, members, count)

            def Errors(evaluator: Any, members: list[Any], *more: Any) -> Any:
                """Look for the leading network before the batches are tested."""
                tested.append(sum(
                    len(one.nodes) == shape[0] and shape[1] == sorted(
                        link.weight for link in one.connections.values()) for one in members))
                return Formant_Errors(evaluator, members, *more)

            place = "tools.vad_training.formant_neat_trainer.formant_neat_trainer"
            monkeypatch.setattr(f"{place}.Formant_Deal", Deal)
            monkeypatch.setattr(
                "tools.vad_training.generation_errors.generation_errors.Formant_Errors", Errors)
            store, run = Problem.c_Cache(tmp_path), tmp_path / "runs/neat_seed0"
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 4, "minutes": 0, "population": 90, "batches": 3,
                               "scenes": 8})
            settings.m_save(run)
            assert FormantNeatTrainer(store, run).m_evolve(0).m_is_ok()
            assert seen == [(90, 3)] * 4, "the whole population, only its size is known"
            link = EvolutionRunFolder(run)
            link.m_send_command(link.SETTINGS, {"generations": 6})
            again = FormantNeatTrainer(store, run, checkpoint=link.m_find_checkpoint())
            assert again.m_evolve(0).m_is_ok()
            assert len(seen) == len(tested) >= 6 and min(tested) >= 1
        except Exception:
            raise
        finally:
            pass
