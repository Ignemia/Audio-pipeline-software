"""How strongly the children of a network are changed: the worse it did, the more."""

import math
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.chance_breeder import ChanceBreeder


class MutationDrive:
    """Error decides about the structure, the final score about the weights.

    A network with a good score but a bad error has useful values in the wrong shape: its children
    get other neurons and links. One with a good error but a bad score has the shape: its children
    get other weights. Bad in both means both. Each factor runs from 1 (the best parent of the
    generation) to the strongest one (the worst parent), evenly on a logarithmic scale.
    """

    STORED: str = "drive"  # on a network, until its children were made
    PLAIN: tuple[float, float] = (1.0, 1.0)
    STRUCTURE: tuple[str, ...] = (
        "conn_add_prob", "node_add_prob", "conn_delete_prob", "node_delete_prob",
        "gate_add_prob",
    )
    # a weight factor of 4 changes twice as many values twice as far
    CHANCES: tuple[str, ...] = (
        "weight_mutate_rate", "bias_mutate_rate", "time_constant_mutate_rate",
    )
    SIZES: tuple[str, ...] = (
        "weight_mutate_power", "bias_mutate_power", "time_constant_mutate_power",
    )

    def __init__(self, strongest: float) -> None:
        """Bind the factor for the worst parent; 1 treats all alike."""
        try:
            self.__m_strongest: float = max(1.0, float(strongest))
        except Exception as exc:
            raise RuntimeError("Failed to initialize MutationDrive") from exc
        finally:
            pass

    def m_rank(self, parents: list[Any], scores: list[float]) -> bool:
        """Give every parent its two factors; needs their fitness (minus the error) and scores."""
        try:
            errors = np.array([-float(getattr(parent, ChanceBreeder.WORTH, parent.fitness))
                               for parent in parents])
            marks = -np.array(scores, dtype=np.float64)
            for parent, structure, weights in zip(
                parents, self.__m_factors(errors), self.__m_factors(marks), strict=True
            ):
                setattr(parent, self.STORED, (structure, weights))
            return True
        except Exception as exc:
            raise ValueError(f"parents cannot be ranked: {exc}") from exc
        finally:
            pass

    def __m_factors(self, badness: np.ndarray) -> list[float]:
        """Return a factor for each value, by its place; equal values share one."""
        try:
            places = np.searchsorted(np.sort(badness), badness, side="left")
            share = places / max(1, badness.shape[0] - 1)
            return [float(value) for value in self.__m_strongest**share]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Of(genome: Any) -> tuple[float, float]:
        """Return a network's factors for structure and weights."""
        try:
            structure, weights = getattr(genome, MutationDrive.STORED, None) or MutationDrive.PLAIN
            return float(structure), float(weights)
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, MutationDrive.PLAIN)
        finally:
            pass

    @staticmethod
    def s_Mix(child: Any, first: Any, second: Any) -> bool:
        """Give a child the middle of its parents' factors."""
        try:
            pairs = zip(MutationDrive.s_Of(first), MutationDrive.s_Of(second), strict=True)
            setattr(child, MutationDrive.STORED, tuple(math.sqrt(a * b) for a, b in pairs))
            return True
        except Exception as exc:
            raise ValueError(f"factors cannot be mixed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Forget(genome: Any) -> bool:
        """Remove the factors: they belonged to the parents."""
        try:
            return genome.__dict__.pop(MutationDrive.STORED, None) is not None
        except AttributeError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Strengthen(settings: Any, drive: tuple[float, float]) -> dict[str, float]:
        """Raise neat's chances and sizes; returns the usual ones, to be set again after."""
        try:
            structure, weights = drive
            usual: dict[str, float] = {}
            if (structure, weights) == MutationDrive.PLAIN:
                return usual
            root = math.sqrt(weights)
            for names, factor, most in (
                (MutationDrive.STRUCTURE, structure, 1.0), (MutationDrive.CHANCES, root, 1.0),
                (MutationDrive.SIZES, root, math.inf),
            ):
                for name in [name for name in names if hasattr(settings, name)]:
                    usual[name] = getattr(settings, name)
                    setattr(settings, name, max(usual[name], min(most, usual[name] * factor)))
            return usual
        except Exception as exc:
            raise ValueError(f"mutation cannot be strengthened: {exc}") from exc
        finally:
            pass
