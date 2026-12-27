"""The trait neurons in the normal trainings: who gets them and what their jobs count."""

import random
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
pytest.importorskip("torch")


class TestAnswerWiring:
    """The networks are random; nothing trains."""

    @staticmethod
    def c_Population(folder: Path) -> tuple[list[Any], Any]:
        """Return a fresh population of one output and neat's settings for its genomes."""
        try:
            from tools.vad_training.formant_genome import FormantGenome
            from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
            from tools.vad_training.guided_reproduction import GuidedReproduction

            random.seed(3)
            config = neat.Config(
                FormantGenome, GuidedReproduction, neat.DefaultSpeciesSet,
                neat.DefaultStagnation, str(Formant_Write_Settings(folder / "neat.cfg", 60)))
            population = neat.Population(config)
            return list(population.population.values()), config.genome_config
        except Exception:
            raise
        finally:
            pass

    def test_who_gets_them(self, tmp_path: Path) -> None:
        """A training that begins does, the noise sound with two; a running one and 0 % do
        not.
        """
        try:
            NetworkShape.s_Use(single=True)
            members, config = self.c_Population(tmp_path)
            settings = TrainingSettings("neat")
            folder = tmp_path / "round1" / "speech" / "stage1-1"
            noise = tmp_path / "round1" / "noise" / "stage1-1"
            assert AnswerWiring.s_Prepare(members, config, settings, folder, 7) == 0.0
            assert not any(getattr(one, "answers", ()) for one in members)
            assert AnswerWiring.s_Keys(noise) == AnswerNeurons.KEYS[:2]
            assert AnswerWiring.s_Prepare(members, config, settings, folder, 0) == 0.48
            assert all(one.answers == AnswerNeurons.KEYS for one in members)
            assert AnswerWiring.s_Prepare(members, config, settings, folder, 7) == 0.48
            for one in members:
                into = {source for source, target in one.connections if target == N.OPEN}
                assert into == set(AnswerNeurons.KEYS)
            settings.m_change({"trait_jobs": 0})
            assert AnswerWiring.s_Prepare(members, config, settings, folder, 8) == 0.0
            assert not any(one.answers for one in members)
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_jobs_count_in_breeding(self, tmp_path: Path) -> None:
        """Only when asked; the jobs are told about, drawn and never deleted."""
        try:
            NetworkShape.s_Use(single=True)
            members, config = self.c_Population(tmp_path)
            settings = TrainingSettings("neat")
            assert AnswerWiring.s_Prepare(members, config, settings, tmp_path, 0) > 0.0
            noise = np.random.default_rng(5)
            sound = noise.normal(0.0, 1.0, (6, 120, 16)).astype(np.float32)
            labels = noise.choice([0, 1, -1, -2], (6, 120)).astype(np.int8)
            bands = np.full((6, 10), np.nan)
            goals = StepGoals(m_right=75.0, m_own=80.0, m_noise=70.0)
            rule = SpecialistRule.s_Make(TrainingRating(), goals=goals)
            rule.m_extras = goals.m_extras(
                StageRule.s_Price(tmp_path),
                StudioSettings(tmp_path).m_scheme(StudioSettings.WHOLE))
            assert rule.m_has_goals()
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu", rule)
            assert judge.m_compile(members[:16])
            plain = judge.m_evaluate(sound, labels, bands)
            judge.m_jobs = 0.48
            assert not np.allclose(judge.m_evaluate(sound, labels, bands), plain)
            told = judge.m_job_facts(sound, labels)
            assert set(told) == {"job_own", "job_others", "job_noise"}
            assert all(0.0 <= value <= 1.0 for value in told.values())
            assert StepGoals.s_Values(told)["job_own"] == round(100.0 * told["job_own"], 2)
            names = {node["name"] for node in Network_From_Genome(members[0])["nodes"]}
            assert set(AnswerNeurons.TITLES.values()) <= names
            genome = members[0]
            config.node_delete_prob = 1.0
            for _ in range(100):
                genome.mutate_delete_node(config)
            assert set(AnswerNeurons.KEYS) <= set(genome.nodes)
            assert Population_Size(genome)["neurons"] == len(genome.nodes) - N.OUTPUT_COUNT - 3
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
