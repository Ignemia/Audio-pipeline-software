"""Pretraining: small changes to a design, a better network and the insertion of the best five."""

import copy
import random
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Tiny
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Problem
from tools.vad_training.child_mutation import ChildMutation
from tools.vad_training.design_pretrainer import DesignPretrainer
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer.utils import Formant_Activation_Auc
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator.utils import (
    Population_Speech_Found,
    Population_Whispers_Dropped,
)
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.pretrain_mutation import PretrainMutation
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Whispers_Dropped

pytest.importorskip("neat")
torch: Any = pytest.importorskip("torch")


class TestPretraining:
    """From one changed copy to a finished job."""

    def test_neurons_stay_close_and_links_change(self, tmp_path: Path) -> None:
        """Hundreds of changes in a row never leave the two neurons around the design."""
        try:
            population = Problem.c_Population(tmp_path)
            design: Any = population.population[1]
            random.seed(1)
            mutation = PretrainMutation(design, population.config.genome_config)
            mutation.NEURON_CHANCE = 0.3
            child, sizes, fewest = copy.deepcopy(design), set(), len(design.connections)
            for step in range(400):
                before = len(child.nodes)
                assert mutation.m_apply(child, step / 399) == (len(child.nodes) != before)
                sizes.add(len(child.nodes) - len(design.nodes))
                fewest = min(fewest, len(child.connections))
                assert PretrainMutation.s_Driven(child), "at least one output hears something"
            assert sizes <= {-2, -1, 0, 1, 2} and len(sizes) > 2
            fresh = [link for ends, link in child.connections.items()
                     if ends not in design.connections]
            assert fresh and all(link.innovation < 0 for link in fresh)
            numbers = [link.innovation for link in child.connections.values()]
            assert len(set(numbers)) == len(numbers)
            made = set(child.nodes) - set(design.nodes)
            assert all(key >= GenomeEditor.NEW_NODE_FIRST for key in made)
            assert all(ends[1] in child.nodes for ends in child.connections)
        except Exception:
            raise
        finally:
            pass

    def test_the_fast_score_counts_like_the_rating(self) -> None:
        """Speech and whispers of a whole group match the rating's own numbers, also with ties."""
        try:
            dice = np.random.default_rng(3)
            labels = np.zeros((12, 200), dtype=bool)
            labels[:8, 60:90], labels[:8, 120:160] = True, True
            bands = np.full((12, 10), np.nan)
            bands[:4] = 0.1
            scores = dice.normal(0.0, 1.0, (3, 12, 200)) + labels * np.array([0.5, 1.5, 3.0])[
                :, None, None
            ]
            scores[2] = np.clip(scores[2], -1.0, 1.0)  # a saturated output has many equal values
            hidden = torch.from_numpy(scores.astype(np.float32))[:, :, K.BURN_IN_HOPS :]
            found = Population_Speech_Found(torch, hidden, labels).numpy()
            missed = Population_Whispers_Dropped(torch, hidden, labels, bands).numpy()
            truth = labels[:, K.BURN_IN_HOPS :]
            for index in range(3):
                score = scores[index].astype(np.float32)
                wanted = Formant_Activation_Auc(score[:, :, None], labels)
                assert found[index] == pytest.approx(wanted, abs=2e-3)
                late = score[:, K.BURN_IN_HOPS :]
                heard = late > np.quantile(late[truth], 0.1)
                dropped = Rating_Whispers_Dropped(heard, truth, bands)
                assert missed[index] == pytest.approx(dropped, abs=0.13)  # one of eight
        except Exception:
            raise
        finally:
            pass

    def test_a_design_gets_better_and_five_are_returned(self, tmp_path: Path) -> None:
        """The search beats the design; False from the callback ends it with nothing."""
        try:
            design = Problem.c_Population(tmp_path).population[1]
            untouched = LikedNetwork.s_Mark(design)
            trainer = DesignPretrainer(Tiny.c_Cache(tmp_path), TrainingRating(), seed=2)
            seen: list[tuple[int, float, float]] = []

            def Note(generation: int, best: float, start: float) -> bool:
                """Remember every generation."""
                seen.append((generation, best, start))
                return True

            found = trainer.m_run(design, 12, tmp_path, Note)
            assert [step[0] for step in seen] == list(range(1, 13))
            assert seen[-1][1] < seen[-1][2] and len(found) == DesignPretrainer.KEPT
            assert len({LikedNetwork.s_Mark(one) for one in found}) == len(found)
            assert all(abs(len(one.nodes) - len(design.nodes)) <= 2 for one in found)
            assert LikedNetwork.s_Mark(design) == untouched
            start, best = trainer.m_get_errors()
            assert best < start, "also on scenes that were not used before"
            rule = DesignPretrainer.s_Simple(TrainingRating())
            assert rule.m_size_cut(500, 9000) == 0.0 < rule.m_whisper_cut(0.9)
            assert trainer.m_run(design, 12, tmp_path, lambda *_: False) == []
            assert DesignPretrainer.s_Difference(design, design) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_a_job_inserts_five_designs_everywhere(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every runner gets each of the five with the settings chosen for the design."""
        try:
            started: list[list[str]] = []

            def Spawn(_: Any, command: list[str], *__: Any) -> bool:
                """Remember the command instead of starting it."""
                started.append(command)
                return True

            monkeypatch.setattr(PretrainJob, "_PretrainJob__m_spawn", Spawn)
            (tmp_path / "features").mkdir()
            Tiny.c_Cache(tmp_path / "features")
            design, root = Problem.c_Population(tmp_path).population[1], tmp_path / "runs"
            request = ManualChildRequest(
                design, 1, copies=6, per_batch=True, mutation=ChildMutation(), keep_generations=4
            )
            draft = {"genome": design, "original": design, "origin": "NEAT 3", "folder": "x"}
            job = PretrainJob(root, tmp_path)
            assert job.m_read() == {} and not job.m_cancel()
            orders = [("NEAT 1", request), ("NEAT 3", request)]
            assert job.m_start(draft, orders, 3) and job.m_read()["state"] == "running"
            with pytest.raises(ValueError, match="Another design"):
                job.m_start(draft, orders, 3)
            command = started[0]
            folder = Path(command[command.index("--run") + 1])
            assert command[2] == "pretrain" and folder.parents[2] == root.resolve()
            assert job.m_work(folder) == 0
            status, store = job.m_read(), DesignStore(root)
            assert status["state"] == "finished" and "NEAT 1, NEAT 3" in status["text"]
            assert store.m_count_waiting() == {"NEAT 1": 5, "NEAT 3": 5}
            assert len(store.m_list()) == 5, "they are in Your designs, the job is not"
            found = job.m_results()
            errors = [-one.fitness for one in found["networks"]]
            assert len(errors) == 5 and errors == sorted(errors) and errors[0] <= found["start"]
            assert found["design"]["origin"] == "NEAT 3" and "6 copies" in found["sent"]
            target = tmp_path / "next"
            assert store.m_deliver("NEAT 3", target) == 5
            sent = [order for _, order in EvolutionRunFolder(target).m_take_commands()]
            assert len({LikedNetwork.s_Mark(order.m_genome) for order in sent}) == 5
            assert {(o.m_copies, o.m_per_batch, o.m_keep_generations) for o in sent} == {
                (6, True, 4)
            }

            assert job.m_start(draft, orders, 3) and job.m_cancel()
            assert job.m_work(Path(started[1][-1])) == 0 and job.m_read()["state"] == "stopped"
            assert job.m_results() == {}, "a cancelled job has nothing to show"
            assert store.m_count_waiting() == {"NEAT 1": 5}, "a cancelled job inserts nothing"
            assert job.m_start({**draft, "genome": None}, orders, 3)
            assert job.m_work(Path(started[2][-1])) == 1 and job.m_read()["state"] == "failed"
            job.m_start(draft, orders, 3)
            later = time.time() + 2.0 * PretrainJob.SILENT_SECONDS
            monkeypatch.setattr("tools.vad_training.pretrain_job.pretrain_job.time.time",
                                lambda: later)
            assert job.m_read()["state"] == "failed", "a silent process is not waited for"
        except Exception:
            raise
        finally:
            pass

    def test_outputs_keep_a_link(self, tmp_path: Path) -> None:
        """Removing links never silences the speech output."""
        try:
            population = Problem.c_Population(tmp_path)
            child = copy.deepcopy(population.population[2])
            driven = PretrainMutation.s_Driven(child)
            mutation = PretrainMutation(child, population.config.genome_config)
            for _ in range(300):
                mutation.m_apply(child, 1.0)
            assert driven <= PretrainMutation.s_Driven(child)
        except Exception:
            raise
        finally:
            pass
