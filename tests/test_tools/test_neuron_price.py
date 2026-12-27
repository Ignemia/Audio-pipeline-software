"""What every neuron costs, by its connections and by how far it looks back."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.example_networks import ExampleNetworks
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating import TrainingRating


class TestNeuronPrice:
    """The numbers are easy to calculate by hand."""

    PRICE: NeuronPrice = NeuronPrice(
        2.0, 10.0, 20.0, 1.0, 4.0, 8.0, 0.0, 1.0, 1.0, m_exist=0.1, m_missing=5.0, m_more=2.0,
        m_growth=10.0, m_self_step=0.5, m_self_growth=20.0, m_runner=5.0, m_total=20.0)
    FACTS: dict[str, Any] = {"open_speech": 0.9, "open_others": 0.3, "open_noise": 0.2,
                             "opening_error": 0.2}

    @pytest.mark.parametrize(("inputs", "neurons", "outputs", "back", "cost"), [
        (10, 4, 1, 0, 0.1),  # all in the goldilocks zone
        (2, 1, 0, 0, 0.1),
        (0, 1, 0, 0, 10.1),  # two missing
        (15, 4, 1, 0, 1.1),  # half way through the zone above
        (20, 4, 1, 0, 2.1),
        (21, 4, 1, 0, 0.1 + 2.0 * 1.1),  # beyond it never less than its end
        (30, 4, 1, 0, 0.1 + 2.0 * 1.1**10),
        (10, 4, 2, 0, 0.1 + 2.0 * 1.1),  # an area without width
        (10, 4, 1, 5, 0.6), (10, 4, 1, 20, 2.1),
        (10, 4, 1, 30, 0.1 + 3.0 * 1.2**2),  # above 20 ms it grows
    ])
    def test_one_neuron(
        self, inputs: int, neurons: int, outputs: int, back: int, cost: float
    ) -> None:
        """Every area has its own price."""
        try:
            wiring = [inputs, neurons, outputs, back]
            assert self.PRICE.m_price(wiring) == pytest.approx(cost, abs=1e-3)
            assert self.PRICE.m_price(wiring * 3) == pytest.approx(3.0 * cost, abs=2e-3)
        except Exception:
            raise
        finally:
            pass

    def test_limits(self) -> None:
        """There is always a number, and what makes no sense is refused."""
        try:
            assert self.PRICE.m_price(None) is None and self.PRICE.m_price([]) == 0.0
            assert self.PRICE.m_price([1000, 1000, 1000, 60_000]) == NeuronPrice.MOST_PRICE
            assert self.PRICE.m_cut(1e12) == NeuronPrice.MOST_CUT and not self.PRICE.m_cut(None)
            with pytest.raises(ValueError, match="after the one before"):
                NeuronPrice(m_inputs_free=40.0)
            with pytest.raises(ValueError, match="from 0 to 100"):
                NeuronPrice(m_growth=-1.0)
            assert NeuronPrice.s_FromDict(self.PRICE.m_to_dict()) == self.PRICE
            for damaged in (None, {}, {"growth": "x"}, {"translation": "odd"}):
                assert NeuronPrice.s_FromDict(damaged) == NeuronPrice()
        except Exception:
            raise
        finally:
            pass

    def test_translations(self) -> None:
        """They agree at a price of 10; below and above it they do not."""
        try:
            price = self.PRICE
            for name in NeuronPrice.POWERS:
                assert price.m_cut(10.0, False, name) == pytest.approx(0.05)
                assert price.m_cut(10.0, True, name) == pytest.approx(0.20)
            small = [price.m_cut(2.5, False, name) for name in ("gentle", "even", "harsh")]
            huge = [price.m_cut(40.0, False, name) for name in ("gentle", "even", "harsh")]
            assert small == sorted(small) and huge == sorted(huge, reverse=True)
        except Exception:
            raise
        finally:
            pass

    def test_counts_the_wiring(self) -> None:
        """Both ends of a link between neurons count; the examples lie where they should."""
        try:
            genome = ExampleNetworks.s_Wired(4, 3, 2, 40.0)
            wiring = Population_Size(genome)["wiring"]
            assert wiring == [3, 2, 0, 40] * 2 + [3, 2, 1, 40] * 2
            first = max(genome.nodes)
            genome.connections[first, first] = next(iter(genome.connections.values()))
            assert Population_Size(genome)["wiring"][-4:] == [3, 2, 1, 60], "one step more"
            price = NeuronPrice()
            costs = [price.m_price(Population_Size(one)["wiring"]) or 0.0
                     for one in ExampleNetworks.s_All(price).values()]
            assert costs[1] == pytest.approx(12 * (0.1 + 4 * 0.02)), "nothing but existing"
            assert costs[0] < 5.0 and costs[2] > 100.0
        except Exception:
            raise
        finally:
            pass

    def test_same_in_training_and_window(self) -> None:
        """The stage pays the one share, the whole network the other; GRUs pay nothing."""
        try:
            before = (ShownSchemes.c_Stage, ShownSchemes.c_Whole, ShownSchemes.c_Size,
                      ShownSchemes.c_Price)
            goals = StepGoals(m_own=80.0, m_others=50.0, m_noise=60.0)
            facts = {**self.FACTS, "neurons": 4, "links": 60, "wiring": [15, 4, 1, 0] * 4}
            try:
                ShownSchemes.s_Use(before[0], before[1])
                free = goals.m_points(StepGoals.s_Values(facts))
                whole = StepGoals.s_Whole(StepGoals.s_Values(facts))
                ShownSchemes.s_Use(before[0], before[1], None, self.PRICE)
                values = StepGoals.s_Values(facts)
                paid, less = goals.m_points(values), StepGoals.s_Whole(values)
                assert values["price"] == pytest.approx(4.4) and free and paid and whole and less
                assert paid[0] == pytest.approx(free[0] * (1.0 - 0.05 * 0.44))
                assert less == pytest.approx(whole * (1.0 - 0.2 * 0.44))
                assert StepGoals.s_Cost(values) == pytest.approx(2.2)
                gru = StepGoals.s_Values({**self.FACTS, "neurons": None, "links": None})
                assert gru["price"] is None and goals.m_points(gru) == free
                rule = SpecialistRule.s_Make(TrainingRating(), goals=goals)
                plain = rule.m_rate({**facts, "neurons": None, "links": None})
                rule.m_extras = goals.m_extras(self.PRICE, before[1])
                assert rule.m_rate({**facts, "neurons": None, "links": None}) == pytest.approx(
                    plain * (1.0 - 0.05 * 0.44))
                assert rule.m_quality(facts) == pytest.approx(plain)
                again = TrainingRating()
                again.m_from_dict(rule.m_to_dict())
                assert again.m_to_dict() == rule.m_to_dict()
            finally:
                ShownSchemes.s_Use(*before)
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Numbers are stored, and the three networks tell at once what they do."""
        try:
            runs = Studio.c_Runs(tmp_path)

            def Visit(app: Any, page: Any) -> None:
                """Open the price beside the size and type."""
                panel = page.m_rating
                assert panel.m_pick("Size") and not panel.m_price.m_frame.winfo_manager()
                assert panel.m_show_part(panel.PRICE) and not panel.m_size.m_frame.winfo_manager()
                price = panel.m_price
                head, _, words = price.m_cards[ExampleNetworks.HUGE]
                before = words.cget("text")
                assert "64 neurons" in head.cget("text") and "\u2713 In proportion" in before
                assert price.m_type("runner", "8 %") == "" == price.m_type("inputs_more", "40")
                assert price.m_type("translation", "Hard, then gentle") == ""
                assert words.cget("text") != before and "\u2713 Hard" in words.cget("text")
                stored = StudioSettings(runs / "specialists").m_get(StudioSettings.PRICE)
                assert (stored["runner"], stored["inputs_more"]) == (8.0, 40.0)
                assert ShownSchemes.c_Price == NeuronPrice.s_FromDict(stored)
                assert "after the one before" in price.m_type("neurons_free", "99")
                assert "not a number" in price.m_type("growth", "a lot")
                app.m_window.update()
                assert panel.m_pick("Whole network") and not panel.m_parts.winfo_manager()

            shown = (ShownSchemes.c_Stage, ShownSchemes.c_Whole, ShownSchemes.c_Size,
                     ShownSchemes.c_Price)
            try:
                assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            finally:
                ShownSchemes.s_Use(*shown)
        except Exception:
            raise
        finally:
            pass
