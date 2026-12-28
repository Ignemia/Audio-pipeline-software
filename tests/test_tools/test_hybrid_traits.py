"""A runner's traits in HYBRID: built into the first networks, searched for and passed on."""

import random
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as Hybrid
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestHybridTraits:
    """The networks of HybridBreeder, with a trait that the runner knows."""

    @staticmethod
    def c_Has(genome: Any, trait: Trait) -> bool:
        """Return True when the network has the trait."""
        try:
            return bool(TraitReader.s_Of(genome, [trait]))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Sound(family: list[Any]) -> bool:
        """Return True when all neurons have a layer and the networks run."""
        try:
            from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork

            for genome in family:
                hidden = {key for key in genome.nodes if key >= N.OUTPUT_COUNT}
                assert hidden == set(genome.layer_plan)
                last = max(genome.layer_plan.values())
                assert all(genome.layer_plan[key] == last for key in genome.answers)
                assert all(link.innovation for link in genome.connections.values()), "numbered"
            with torch.no_grad():
                found = EvolvedTorchNetwork(torch, family, 16, "cpu").m_forward(
                    torch.randn(2, 20, 16)
                )
            return bool(torch.isfinite(found).all())
        except Exception:
            raise
        finally:
            pass

    def test_built_in_searched_for_and_passed_on(self, tmp_path: Path) -> None:
        """Half of the first networks get the trait, and every child of one of them."""
        try:
            from tools.vad_training.answer_wiring import AnswerWiring
            from tools.vad_training.hybrid_breeder import HybridBreeder
            from tools.vad_training.hybrid_traits import HybridTraits

            random.seed(3)
            NetworkShape.s_Use(single=True)  # as in the specialists' trainings
            folder = tmp_path / "train"
            folder.mkdir()
            plan = TrainingSettings("hybrid")
            plan.m_change({"population": 40, "elites": 3, "layers_max": 3})
            rules = TrainingSettings("neat")  # the numbers about traits are NEAT's
            rules.m_change({"trait_start": 50, "trait_chance": 100})
            assert rules.m_save(folder)
            links = Trait.s_Sorted(((-1, 1, 1), (-2, 1, 1), (1, 0, 1)))[0]
            trait = Trait(
                links, 0.1, 9.0, m_job="own", m_weights=(1.0, 1.0, 1.0), m_nodes=((0.0, 1.0, 1.0),)
            )
            assert TraitStore(folder, NetworkShape.s_Lookback()).m_save([trait])
            breeder = HybridBreeder(plan, 1, folder)
            start = RoundParents()
            (tmp_path / "start").mkdir()
            start.m_best = Hybrid.c_Genome(tmp_path / "start")
            family = AnswerWiring.s_Family(breeder.m_founders(start), plan, folder, True)
            traits = HybridTraits(plan, folder, breeder.m_new_key, breeder.m_adopt)
            before = sum(self.c_Has(one, trait) for one in family)
            traits.m_start(family)
            carriers = sum(self.c_Has(one, trait) for one in family)
            assert carriers >= max(before, 20) and self.c_Sound(family)
            for genome in family:
                genome.score, genome.fitness = random.random(), -random.random()
            assert traits.m_look(family, 0) >= 1
            assert trait.m_key() in {
                one.m_key() for one in TraitStore(folder, NetworkShape.s_Lookback()).m_load()
            }
            children = AnswerWiring.s_Family(breeder.m_next(family), plan, folder, True)
            known = {one.key: one for one in family}
            kept = {one.key: set(one.connections) for one in children if one.key in known}
            traits.m_pass(children, family, family[0])
            assert kept == {one.key: set(one.connections) for one in children if one.key in kept}
            heirs = [
                one
                for one in children
                if one.key not in known
                and any(key in known and self.c_Has(known[key], trait) for key in one.parents)
            ]
            assert heirs and all(self.c_Has(one, trait) for one in heirs)
            assert self.c_Sound(children)
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_chain_of_new_neurons(self, tmp_path: Path) -> None:
        """New neurons come behind what they hear, never behind the trait neurons."""
        try:
            from tools.vad_training.answer_wiring import AnswerWiring
            from tools.vad_training.hybrid_traits import HybridTraits

            genome = Hybrid.c_Genome(tmp_path)
            old = max(genome.nodes)
            genome.layer_plan = {key: 0 for key in genome.nodes if key >= N.OUTPUT_COUNT}
            AnswerWiring.s_Order(genome, None)
            first, second = old + 1000, old + 1
            for key in (first, second):
                genome.nodes[key] = AnswerWiring.s_Node(genome, key)
            AnswerWiring.s_Link(
                genome, None, (-1, first), 1.0, next(iter(genome.connections.values()))
            )
            AnswerWiring.s_Link(
                genome, None, (first, second), 1.0, next(iter(genome.connections.values()))
            )
            assert HybridTraits.s_Place(genome, 4)
            assert genome.layer_plan[first] == 0 and genome.layer_plan[second] == 1
            assert all(genome.layer_plan[key] == 2 for key in genome.answers)
        except Exception:
            raise
        finally:
            pass
