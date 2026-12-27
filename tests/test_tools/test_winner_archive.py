"""The best networks of all generations are kept, judged again, and start the next training."""

import json
import pickle
import random
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tests.test_tools.test_round_start import TestRoundStart as Starts
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.models_page.utils import Models_Card, Models_Work
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_founders import RoundFounders
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.winner_archive import WinnerArchive
from tools.vad_training.winner_archive.utils import Archive_Shift

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestWinnerArchive:
    """Two programs of one sound with six winners, one of them saved twice."""

    INPUTS: int = 16

    @staticmethod
    def c_World(folder: Path) -> tuple[Path, list[Any]]:
        """Return the specialists' folder and the networks in it."""
        try:
            root, networks = folder / "specialists", Starts.c_Networks(folder, 7)
            for place, genome in enumerate([*networks[:6], networks[0]]):
                run = root / f"round{1 + place // 4}/speech/stage1-1"
                assert EvolutionRunFolder(run).m_save_winner(place, genome)
            other = EvolutionRunFolder(root / "round1/noise/stage1-1")
            assert other.m_save_winner(0, networks[6])
            return root, networks
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Judge() -> tuple[Any, ...]:
        """Return an evaluator with its rule, eight scenes and no average voice."""
        try:
            dice, inputs = np.random.default_rng(3), TestWinnerArchive.INPUTS
            goals = StepGoals(m_own=80.0, m_others=60.0, m_noise=50.0)
            rule = SpecialistRule.s_Make(TrainingRating(), goals=goals)
            evaluator = PopulationEvaluator(np.zeros(inputs), np.ones(inputs), "cpu", rule)
            scenes = (
                dice.normal(size=(8, 200, inputs)).astype(np.float32),
                np.tile(np.array([0, 1, -2, -3], dtype=np.int8).repeat(50), (8, 1)),
                dice.uniform(-0.9, 0.9, size=(8, 10)).astype(np.float32),
            )
            return evaluator, rule, scenes, {}
        except Exception:
            raise
        finally:
            pass

    def test_collected_and_ranked(self, tmp_path: Path) -> None:
        """Each network of the sound once, best first; a second time only new ones are read."""
        try:
            root, networks = self.c_World(tmp_path)
            archive = WinnerArchive(root, "speech")
            assert archive.m_collect() == 6, "one was saved twice, one is another sound's"
            best = archive.m_rank(self.c_Judge())
            ratings = [rating for rating, _, _ in archive.m_networks]
            assert ratings == sorted(ratings, reverse=True) and len(set(ratings)) > 1
            assert best is archive.m_networks[0][1]
            table = json.loads((root / "archive/speech.json").read_text(encoding="utf-8"))
            assert [row["rating"] for row in table] == [round(rating, 4) for rating in ratings]
            assert {row["from"] for row in table} <= {
                "round1/speech/stage1-1", "round2/speech/stage1-1"}
            again = WinnerArchive(root, "speech")
            assert again.m_collect() == 6
            run = EvolutionRunFolder(root / "round3/speech/stage1-1")
            assert run.m_save_winner(0, networks[6])
            assert WinnerArchive(root, "speech").m_collect() == 7
            assert WinnerArchive(root, "whisper").m_collect() == 0
        except Exception:
            raise
        finally:
            pass

    def test_answer_is_adjusted(self, tmp_path: Path) -> None:
        """One that tells sounds apart but always says yes gets another bias, and reaches all."""
        try:
            _, rule, (_, labels, _), _ = self.c_Judge()
            answers = np.zeros((*labels.shape, 14), dtype=np.float32)
            answers[..., 0] = np.tanh(np.where(labels == 1, 1.2, 0.4))
            shift = Archive_Shift(answers, labels, rule)
            assert -1.2 < shift <= -0.4, "between the two"
            answers[..., 0] = np.tanh(np.where(labels == 1, 0.5, -0.5))
            assert Archive_Shift(answers, labels, rule) == 0.0, "nothing to gain"
            assert Archive_Shift(answers, labels, TrainingRating()) == 0.0, "without goals"
            root, _ = self.c_World(tmp_path)
            plain, judge = WinnerArchive(root, "speech"), self.c_Judge()
            assert plain.m_collect() == 6
            before = {id(genome) for _, genome, _ in plain.m_networks}
            plain.m_rank(judge)
            assert any(id(genome) not in before for _, genome, _ in plain.m_networks)
            assert len(plain.m_networks) == 6, "in the place of the first one"
        except Exception:
            raise
        finally:
            pass

    def test_noise_gets_layers(self, tmp_path: Path) -> None:
        """The best networks of normal rounds are cut for Noise, once; specialists are not."""
        try:
            root, networks = self.c_World(tmp_path)
            for place, name in enumerate(("round7/neat_seed0", "round7/neat_seed1")):
                folder = tmp_path / name
                folder.mkdir(parents=True)
                (folder / EvolutionRunFolder.FRONT_RUNNER).write_bytes(
                    pickle.dumps((0.1, networks[place])))
            (root / "round1/noise" / EvolutionRunFolder.FRONT_RUNNER).write_bytes(
                pickle.dumps((0.1, networks[5])))
            archive = WinnerArchive(root, "noise")
            assert archive.m_collect() == 2
            assert archive.m_cut(tmp_path) == 2 and archive.m_cut(tmp_path) == 0
            assert [origin for _, _, origin in archive.m_networks][2:] == [
                "normal round7/neat_seed0", "normal round7/neat_seed1"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("share", [0.0, 50.0, 95.0])
    def test_share_stays_random(self, share: float, tmp_path: Path) -> None:
        """Kept networks first, then children of the better ones; the rest is left free."""
        try:
            root, _ = self.c_World(tmp_path)
            assert StudioSettings(root).m_set(StudioSettings.RANDOM, share)
            archive = WinnerArchive(root, "speech")
            assert archive.m_collect() == 6
            parents = RoundParents()
            parents.m_archive = archive
            made = RoundFounders(
                lambda first, second: ("cross", first, second), lambda one: ("changed", one),
                lambda one: one, random.Random(0),
            ).m_build(parents, 1000)
            assert len(made) == round(1000 * (1.0 - share / 100.0))
            kept = [genome for _, genome, _ in archive.m_networks]
            assert [genome for genome, _ in made[:6]] == kept
            assert all(origin is None for _, origin in made[6:])
            assert all(isinstance(genome, tuple) for genome, _ in made[6:]), "changed or crossed"
        except Exception:
            raise
        finally:
            pass

    def test_favoured_come_first(self, tmp_path: Path) -> None:
        """Networks of a favoured training stand first, are protected, and are most parents."""
        try:
            root, _ = self.c_World(tmp_path)
            assert StudioSettings(root).m_set(StudioSettings.FAVOURED, ["round2/*/stage1-1"])
            archive = WinnerArchive(root, "speech")
            assert archive.m_collect() == 6 and archive.m_rank(self.c_Judge()) is not None
            origins = [origin for _, _, origin in archive.m_networks]
            assert archive.m_first() == 2 and set(origins[:2]) == {"round2/speech/stage1-1"}
            assert not any(origin.startswith("round2") for origin in origins[2:])
            parents = RoundParents()
            parents.m_archive = archive
            made = RoundFounders(
                lambda first, second: (first, second), lambda one: (one, one), lambda one: one,
                random.Random(0),
            ).m_build(parents, 2000)
            first = {id(genome) for _, genome, _ in archive.m_networks[:2]}
            assert [genome for genome, _ in made[:2]] == [
                genome for _, genome, _ in archive.m_networks[:2]]

            def Leaves(made: Any) -> list[int]:
                """Return the networks that a child was made of."""
                return ([leaf for part in made for leaf in Leaves(part)]
                        if isinstance(made, tuple) else [id(made)])

            used = [leaf for child, _ in made[6:] for leaf in Leaves(child)]
            assert sum(leaf in first for leaf in used) > 0.75 * len(used)
        except Exception:
            raise
        finally:
            pass

    def test_top_of_last_generations(self, tmp_path: Path) -> None:
        """Of a favoured training the five best networks of each late generation come too."""
        try:
            root, _ = self.c_World(tmp_path)
            run, made = root / "round2/speech/stage1-1", Starts.c_Networks(tmp_path, 70)[10:]
            (run / EvolutionRunFolder.FRONT_RUNNER).write_bytes(pickle.dumps((0.1, made[0])))
            for generation in range(7):
                members = made[generation * 8 : generation * 8 + 8]
                for key, genome in enumerate(members):
                    genome.key, genome.fitness = key, -0.1 * key
                assert PopulationLog(run).m_write(generation, members, {"parents": {}})
            assert WinnerArchive(root, "speech").m_collect() == 7, "nobody is favoured"
            assert StudioSettings(root).m_set(StudioSettings.FAVOURED, ["round2/*/stage1-1*"])
            archive = WinnerArchive(root, "speech")
            assert archive.m_collect() == 7 + 5 * 8
            assert archive.m_rank(self.c_Judge()) is not None
            late = [origin for _, _, origin in archive.m_networks if archive.GENERATION in origin]
            assert Counter(late) == {
                f"round2/speech/stage1-1{archive.GENERATION}{number}": 5 for number in range(2, 7)}
            assert archive.m_first() == len(late) + 3
            again = WinnerArchive(root, "speech")
            assert again.m_collect() == len(archive.m_networks), "each generation once"
        except Exception:
            raise
        finally:
            pass

    def test_first_generation(self, tmp_path: Path) -> None:
        """Half of a real population comes from the archive and can be trained; half is new."""
        try:
            from tools.vad_training.formant_neat_trainer.utils import Formant_Found

            root, _ = self.c_World(tmp_path)
            run = tmp_path / "run"
            run.mkdir()
            plan, parents = TrainingSettings("neat"), RoundParents()
            plan.m_save(run)
            parents.m_archive = WinnerArchive(root, "speech")
            assert parents.m_archive.m_collect() == 6 and parents.m_save(run)
            population = Breeding.c_Population(tmp_path)
            size = len(population.population)
            before = {key: LikedNetwork.s_Mark(genome)
                      for key, genome in population.population.items()}
            assert Formant_Found(population, run, plan, self.c_Judge()) == size // 2
            fresh = [key for key, genome in population.population.items()
                     if LikedNetwork.s_Mark(genome) == before[key]]
            assert len(population.population) == size and len(fresh) == size - size // 2
            assert (root / "archive/speech.pkl").is_file()
            population.run(Breeding.c_Score, 2)
            assert len(population.population) == size
        except Exception:
            raise
        finally:
            pass

    def test_card_stays_in_its_stage(self) -> None:
        """Done with stage 1 means its goals, until some network begins stage 2."""
        try:
            values = {"right": 76.0, "own": 83.0, "others": 61.0, "noise": None}
            easy, hard = StepGoals(m_own=80.0, m_others=50.0), StepGoals(m_own=90.0, m_others=75.0)

            def Row(goals: StepGoals, homes: int, over: str) -> dict[str, Any]:
                """Return a network's row in a stage."""
                return {"step": ProgramStep(m_goals=goals), "homes": [None] * homes, "over": over,
                        "round": homes, "right": 0.76, "values": values,
                        "state": "finished" if over else "waiting"}

            first = {"speech": Row(easy, 1, "met"), "noise": Row(easy, 1, "met")}
            rows = [first, {"speech": Row(hard, 0, ""), "noise": Row(hard, 0, "")}]
            made = [{"values": values}]
            whole, value, (words, _), _ = Models_Card("speech", rows, made)
            assert value.startswith("in its stage 4,2") and value.endswith("/ 5,000"), value
            assert words == "Stage 1 \u00b7 reached in round 1"
            rows[1]["noise"] = Row(hard, 1, "")
            same, value, (words, _), _ = Models_Card("speech", rows, made)
            assert same == whole and whole.endswith("/ 5,000"), "the same in every stage"
            assert value.startswith("in its stage 3,") and words.startswith("Stage 2"), value
            rows[1]["speech"] = {**Row(hard, 2, ""), "state": "running", "rest": 1440.0}
            words, _ = Models_Card("speech", rows, made)[2]
            assert words == "Stage 2 \u00b7 round 2 \u00b7 24 min left"
            rows[1]["speech"]["rest"] = None
            assert Models_Card("speech", rows, made)[2][0].endswith("training"), "without a limit"
        except Exception:
            raise
        finally:
            pass

    def test_tested_networks_are_counted(self) -> None:
        """From the count itself, before it existed from the parts, and never for a GRU."""
        try:
            def Rows(state: str, **status: Any) -> list[dict[str, dict[str, Any]]]:
                """Return one stage with one step."""
                return [{"speech": {"state": state, "status": status}}]

            assert Models_Work("speech", Rows("running", candidates=[1365, 4096]), "") == (
                False, (1365, 4096))
            old = Rows("running", tested=3, batches=12, population=4096)
            assert Models_Work("speech", old, "speech") == (True, (1024, 4096))
            assert Models_Work("speech", Rows("running"), "") == (False, None)
            done = Rows("finished", candidates=[4096, 4096])
            assert Models_Work("speech", done, "") == (None, None)
        except Exception:
            raise
        finally:
            pass
