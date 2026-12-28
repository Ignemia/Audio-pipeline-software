"""The trait search among networks of which some are hopeless."""

import copy
import random
from itertools import count
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_traits import TestTraits as Traits
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_breeder import TraitBreeder
from tools.vad_training.trait_finder import TraitFinder
from tools.vad_training.trait_injector import TraitInjector
from tools.vad_training.trait_pool import TraitPool
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore
from tools.vad_training.trait_words import TraitWords


class TestTraitSearch:
    """Networks with 16 inputs, wired at random, one piece hidden in some."""

    def test_broken_networks_drown_nothing(self) -> None:
        """A few hopeless networks do not hide what the best ones have, and what only keeps
        networks from being hopeless is no good trait.
        """
        try:
            dice, noise = random.Random(1), np.random.default_rng(1)
            members = [Traits().m_random(dice, key) for key in range(1500)]
            for member in members[::12]:
                member.connections.update({(-one - 1, 20): SimpleNamespace(
                    key=(-one - 1, 20), weight=weight, enabled=True, innovation=1)
                    for one, weight in ((1, 1.5), (4, 1.5), (9, -1.5))})
                member.connections[20, N.OPEN].weight = 1.0
            quality = noise.normal(0.5, 0.05, len(members))
            quality += 0.08 * np.array([Traits().m_has(one, Traits.GOOD) for one in members])
            quality[5::37] = -300.0  # hopeless ones
            finder = TraitFinder(members, quality)
            found = finder.m_find(6, 3, 4.0, 0)
            good = [(one, places) for one, places in found if one.m_effect > 0.0]
            assert good and all(
                finder.m_lift(places) >= TraitFinder.LIFT for _, places in good)
            carriers = [place for place, one in enumerate(members)
                        if Traits().m_has(one, Traits.GOOD)]
            assert any(TraitFinder.s_IsAlike(dict.fromkeys(carriers), places)
                       for _, places in good), [one.m_key() for one, _ in found]
            ranks = TraitFinder.s_Ranks(np.array([1.0, -300.0, 1.0, 2.0]))
            assert ranks.tolist() == [0.5, 0.0, 0.5, 1.0]
            plan, pool = TrainingSettings("neat"), TraitPool()
            plan.m_change({"trait_most": 8})
            assert 0 < pool.m_look(members, quality, plan, 0) <= 8
            assert sum(one.m_effect <= 0.0 for one in pool.m_traits) <= 2
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Traced(key: int, **heard: dict[int, float]) -> Any:
        """Return a network with trait neurons; own, others and noise give what each hears."""
        try:
            made = Traits.c_Network(key, {0: 0.3})
            made.answers = AnswerNeurons.KEYS
            del made.connections[20, N.OPEN]
            links = {(20, made.answers[0]): 0.5}
            for job, place in zip(AnswerNeurons.ROLES, made.answers, strict=True):
                made.nodes[place] = SimpleNamespace(key=place, bias=0.0, time_constant=1.0)
                links[place, N.OPEN] = 1.0 if job == "own" else -1.0
                links.update({(-one - 1, place): weight
                              for one, weight in heard.get(job, {}).items()})
            made.connections.update({ends: SimpleNamespace(
                key=ends, weight=weight, enabled=True, innovation=1)
                for ends, weight in links.items()})
            return made
        except Exception:
            raise
        finally:
            pass

    def test_traits_of_the_trait_neurons(self, tmp_path: Path) -> None:
        """What leads into a trait neuron is found with its job, and built into others."""
        try:
            dice, noise = random.Random(7), np.random.default_rng(7)

            def Heard() -> dict[int, float]:
                """Return some random inputs; networks differ in size."""
                return {one: dice.gauss(0.0, 1.0)
                        for one in dice.sample(range(Traits.INPUTS), dice.randint(1, 8))}

            members = [self.c_Traced(key, own=Heard(), others=Heard(), noise=Heard())
                       for key in range(900)]
            hidden = Trait(((-7, 0, -1), (-4, 0, 1), (-2, 0, 1)), 0.1, 9.0, m_job="noise")
            for member in members[::9]:
                for source, weight in ((-2, 1.5), (-4, 1.5), (-7, -1.5)):
                    ends = (source, member.answers[2])
                    member.connections[ends] = SimpleNamespace(
                        key=ends, weight=weight, enabled=True, innovation=1)
            quality = noise.normal(0.5, 0.05, len(members))
            quality += 0.07 * np.array([Traits().m_has(one, hidden) for one in members])
            plan, pool = TrainingSettings("neat"), TraitPool()
            store = TraitStore(tmp_path, ())
            assert pool.m_look(members, quality, plan, 4, store) > 0
            best = max(pool.m_traits, key=lambda one: one.m_sure)
            assert best.m_job == "noise" and best.m_key().startswith("noise ")
            assert {source for source, _, _ in best.m_links} <= {-7, -4, -2}
            assert TraitWords.s_Job(best) == "Refuse noise" and best.m_weights
            assert "refuse noise" in TraitWords.s_Long(best, (), 1000.0).lower()
            carrier = next(one for one in members if Traits().m_has(one, best))
            assert TraitReader.s_Of(carrier, [best])[0][1][-1] == carrier.answers[2]
            assert Trait.s_FromDict(best.m_to_dict()) == best
            fresh = self.c_Traced(5000, own={0: 1.0})
            numbers = count(100)
            injector = TraitInjector(lambda _: next(numbers), lambda *_: next(numbers))
            assert not Traits().m_has(fresh, best) and injector.m_give(fresh, best)
            assert Traits().m_has(fresh, best) and not injector.m_give(fresh, best)
            chained = Trait(Trait.s_Sorted(((-9, 1, 1), (-11, 1, 1), (1, 0, 1)))[0], 0.1, 9.0,
                            m_job="own", m_weights=(1.0, 1.0, 1.0),
                            m_nodes=((0.1, 2.0, 1.0),))
            assert injector.m_give(fresh, chained) and Traits().m_has(fresh, chained)
            parent, child = copy.deepcopy(fresh), self.c_Traced(5001, own={0: 1.0})
            child.nodes.update({21: SimpleNamespace(key=21, bias=0.0, time_constant=1.0)})
            carriers = {one.m_key(): {parent.key: TraitReader.s_Match(TraitReader.s_Graph(
                parent, TraitReader.s_Goal(parent, one.m_job) or N.OPEN), one) or ()}
                for one in (best, chained)}
            breeder = TraitBreeder([best, chained], carriers, 1.0,
                                   lambda _: next(numbers), lambda *_: next(numbers))
            assert breeder.m_pass(child, parent, child)
            assert Traits().m_has(child, best) and Traits().m_has(child, chained)
        except Exception:
            raise
        finally:
            pass
