"""The trait search among networks of which some are hopeless."""

import random
from types import SimpleNamespace

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_traits import TestTraits as Traits
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait_finder import TraitFinder
from tools.vad_training.trait_pool import TraitPool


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
