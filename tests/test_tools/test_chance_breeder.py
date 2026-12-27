"""Every network may breed; how much more often the better ones do follows from the scores."""

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from tools.vad_training.chance_breeder import ChanceBreeder as Chance
from tools.vad_training.chip_estimate import ChipEstimate
from tools.vad_training.example_networks import ExampleNetworks
from tools.vad_training.population_evaluator.utils import Population_Size


class TestChanceBreeder:
    """The examples are those of the user, in points."""

    @staticmethod
    def c_Points(mean: float, spread: float, *more: float) -> np.ndarray:
        """Return 2000 scores with exactly this mean and spread, and some more."""
        try:
            plain = np.random.default_rng(0).uniform(-1.0, 1.0, 2000)
            plain = (plain - plain.mean()) / plain.std()
            return np.concatenate([np.clip(mean + spread * plain, 1.0, None), more])
        except Exception:
            raise
        finally:
            pass

    def test_wide_and_narrow(self) -> None:
        """1500 +- 1250: twice the points, about five times the chance. 2500 +- 500: far more."""
        try:
            wide, narrow = self.c_Points(1500.0, 750.0, 500.0, 1000.0), self.c_Points(
                2500.0, 500.0, 2000.0, 3000.0)
            assert Chance.s_Power(np.array([250.0, 2750.0]), 4.0) == pytest.approx(2.29, abs=0.01)
            power = Chance.s_Power(np.array([250.0, 2750.0]), 4.0)
            assert 2.0**power == pytest.approx(4.9, abs=0.1)
            chances = Chance.s_Chances(wide, 4.0)
            assert 5.0 < chances[-1] / chances[-2] < 13.0 and chances.min() > 0.0
            assert chances.sum() == pytest.approx(1.0)
            assert Chance.s_Power(narrow, 4.0) > 2.0 * Chance.s_Power(wide, 4.0)
            close = Chance.s_Chances(narrow, 4.0)
            assert close[-1] / close[-2] > 15.0, "one and a half times the points"
            assert np.allclose(Chance.s_Chances(narrow, 1.0), 1.0 / len(narrow)), "all alike"
            assert np.allclose(Chance.s_Chances(np.full(5, 0.3), 4.0), 0.2)
        except Exception:
            raise
        finally:
            pass

    def test_scale_does_not_matter(self) -> None:
        """The same scores in points or as shares give the same chances."""
        try:
            points = self.c_Points(2500.0, 500.0)
            assert np.allclose(Chance.s_Chances(points, 4.0), Chance.s_Chances(points / 5e3, 4.0))
            errors = np.array([0.2, 0.7, 40.0])
            scores = Chance.s_Scores(-errors, True)
            assert scores.tolist() == pytest.approx([0.8, 0.3, 0.008]), "never nothing"
            assert Chance.s_Scores(-errors, False)[:2] == pytest.approx(np.exp(-errors[:2]))
        except Exception:
            raise
        finally:
            pass

    def test_pairs_follow_the_chances(self) -> None:
        """Parents come from everywhere; the drawn shares are those of the chances."""
        try:
            members: list[Any] = [SimpleNamespace(fitness=-error, key=place, connections={1: 1})
                                  for place, error in enumerate((0.4, 0.5, 0.6, 0.9))]
            pairs = Chance.s_Pairs(members, 20_000, 4.0, True)
            drawn = np.bincount([one.key for pair in pairs for one in pair], minlength=4) / 40_000
            wanted = Chance.s_Chances(np.array([0.6, 0.5, 0.4, 0.1]), 4.0)
            assert drawn == pytest.approx(wanted, abs=0.01) and drawn.min() > 0.0
            assert {(one.key, two.key) for one, two in pairs} >= {(0, 2), (2, 0), (1, 3)}
            members[0].connections = {}
            pairs = Chance.s_Pairs(members, 500, 4.0, True)
            assert members[0] not in [one for pair in pairs for one in pair], "it is empty"
        except Exception:
            raise
        finally:
            pass

    def test_time_on_the_chip(self) -> None:
        """More connections take longer; a GRU too large for its memory says so."""
        try:
            small, large = (Population_Size(ExampleNetworks.s_Wired(count, 16, 4, 20.0))
                            for count in (4, 60))
            times = [ChipEstimate.s_Milliseconds(size) for size in (small, large)]
            assert times[0] and times[1] and 0.0 < times[0] < times[1] < ChipEstimate.HOP_MS
            assert ChipEstimate.s_Words(small).endswith(" ms")
            assert ChipEstimate.s_Words({"neurons": 1024, "links": 9_000_000}) == "too large"
            assert ChipEstimate.s_Words(None) == "" == ChipEstimate.s_Words({"neurons": None})
        except Exception:
            raise
        finally:
            pass
