"""Weighs what a network can do against its price, for breeding in the first generations."""

from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class QualityAtCost:
    """QaC = quality ^ a / price ^ b. Quality are the points without any cost for the size.

    5000 points at a price of 250 make 20, 2500 points at 50 make 50. Both powers move evenly from
    their values in the first generation of a round to those in the last one that uses this. At
    first quality counts more, so a good large network breeds too; by the end a small one wins
    that does nearly as well. After that the whole rule decides, with all costs and limits.

    Only breeding uses it. The front runner is always the best network by the whole rule.
    """

    LEAST: float = 1.0  # price; below it a network is not better for being even smaller
    NAMES: tuple[tuple[str, str], ...] = (
        ("qac_quality", "qac_quality_end"), ("qac_cost", "qac_cost_end"))

    @staticmethod
    def s_Powers(generation: int, settings: TrainingSettings) -> tuple[float, float] | None:
        """Return the powers of quality and price in a generation, from 0; None: not used."""
        try:
            last = int(settings.m_get("qac_last"))
            if generation >= last:
                return None
            way = generation / (last - 1) if last > 1 else 0.0
            quality, cost = (
                (1.0 - way) * settings.m_get(first) + way * settings.m_get(end)
                for first, end in QualityAtCost.NAMES)
            return quality, cost
        except Exception as exc:
            raise ValueError(f"no powers: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Value(quality: float | None, price: float | None) -> float | None:
        """Return quality by price with plain powers, as it is shown; None: not known."""
        try:
            if quality is None or price is None:
                return None
            return quality / max(QualityAtCost.LEAST, price)
        except TypeError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    @staticmethod
    def s_Mark(
        members: list[Any], errors: np.ndarray, rating: TrainingRating,
        powers: tuple[float, float] | None,
    ) -> bool:
        """Write down for every network what it breeds by; errors are without costs.

        Without powers nothing is written, and it breeds by its fitness.
        """
        try:
            for member in members:
                member.__dict__.pop(ChanceBreeder.WORTH, None)
            if powers is None:
                return False
            rule = rating.m_extras.m_price or NeuronPrice()
            prices = np.array([rule.m_price(rule.s_Wiring(member)) for member in members])
            quality = ChanceBreeder.s_Scores(-errors, rating.m_has_goals())
            worth = quality ** powers[0] / np.maximum(QualityAtCost.LEAST, prices) ** powers[1]
            for member, value in zip(members, worth / worth.max(), strict=True):
                setattr(member, ChanceBreeder.WORTH, float(value))
            return True
        except Exception as exc:
            raise ValueError(f"quality and cost cannot be weighed: {exc}") from exc
        finally:
            pass
