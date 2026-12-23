"""The best network of all runs is in every NEAT batch, once unchanged and once changed."""

import copy
import pickle
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tests.test_tools.test_unattended_training import FACTS
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.formant_neat_trainer.utils import Formant_Deal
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

    def test_every_batch_of_every_generation(self, tmp_path: Path) -> None:
        """One exact and one changed copy per batch; the size stays; a better one takes over."""
        try:
            population = Breeding.c_Population(tmp_path)
            breeding, batches = population.reproduction, 3
            first = self.c_Leader(tmp_path / "one")
            second = copy.deepcopy(first)
            for link in second.connections.values():
                link.weight += 0.5
            for leader, name in ((first, "a"), (second, "b")):
                assert breeding.m_leaders.m_follow(name, leader, batches)
                assert not breeding.m_leaders.m_follow(name, leader, batches), "nothing new"
                for _ in range(3):
                    for genome in population.population.values():
                        genome.fitness = None
                    population.run(Breeding.c_Score, 1)
                    placed = breeding.m_leaders.m_get_placed()
                    assert len(set(placed)) == 2 * batches
                    assert len(population.population) == 60
                    weights = sorted(link.weight for link in leader.connections.values())
                    marks = []
                    for key in placed:
                        genome = population.population[key]
                        assert genome.key == key
                        marks.append(LikedNetwork.s_Mark(genome))
                        same = sorted(link.weight for link in genome.connections.values())
                        if len(marks) <= batches:
                            assert same == weights and len(genome.nodes) == len(leader.nodes)
                    assert len(set(marks[:batches])) == 1, "exact copies"
                    assert marks[0] not in marks[batches:], "changed copies"
            assert not breeding.m_leaders.m_follow("c", None, batches), "no network, no change"
        except Exception:
            raise
        finally:
            pass

    def test_dealing(self) -> None:
        """The first ones named are dealt one per batch; everybody is dealt exactly once."""
        try:
            members = [SimpleNamespace(key=key) for key in range(100, 121)]
            first = [119, 103, 111, 104, 105, 106, 119, 999]
            groups = Formant_Deal(np.random.default_rng(0), members, first, 3)
            keys = [[members[place].key for place in group] for group in groups]
            assert [group[0] for group in keys] == [119, 103, 111]
            assert [group[1] for group in keys] == [104, 105, 106]
            assert sorted(sum(keys, [])) == list(range(100, 121))
            assert [len(group) for group in keys] == [7, 7, 7]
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

    def test_trainer_puts_it_into_each_batch(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """From the first generation on, also in a run that goes on from a checkpoint."""
        try:
            seen: list[tuple[int, int, int]] = []
            leader = self.c_Leader(tmp_path / "one")
            monkeypatch.setattr(LeaderWatch, "m_find", lambda _: ("hybrid_seed9|1", leader))
            shape = (len(leader.nodes), sorted(x.weight for x in leader.connections.values()))

            def Deal(dice: Any, members: list[Any], first: list[int], count: int) -> Any:
                """Look at the batches before they are scored."""
                groups = Formant_Deal(dice, members, first, count)
                for group in groups:
                    chosen = [members[place] for place in group]
                    same = [len(one.nodes) == shape[0] and shape[1] == sorted(
                        link.weight for link in one.connections.values()) for one in chosen]
                    seen.append((len(members), sum(same), len(groups)))
                return groups

            place = "tools.vad_training.formant_neat_trainer.formant_neat_trainer.Formant_Deal"
            monkeypatch.setattr(place, Deal)
            store, run = Problem.c_Cache(tmp_path), tmp_path / "runs/neat_seed0"
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 4, "minutes": 0, "population": 90, "batches": 3,
                               "scenes": 8})
            settings.m_save(run)
            assert FormantNeatTrainer(store, run).m_evolve(0).m_is_ok()
            assert len(seen) == 4 * 3
            link = EvolutionRunFolder(run)
            link.m_send_command(link.SETTINGS, {"generations": 6})
            again = FormantNeatTrainer(store, run, checkpoint=link.m_find_checkpoint())
            assert again.m_evolve(0).m_is_ok()
            assert len(seen) >= 6 * 3
            assert all(same >= 1 and count == 3 for _, same, count in seen)
        except Exception:
            raise
        finally:
            pass
