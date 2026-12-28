"""The weights of a link to the two gates of its neuron, and what the gates of a network are."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog


class GeneGates:
    """A link has three strengths: to the value, to the hold gate and to the reset gate.

    0 means that the link does not reach that gate; a neuron without such links has no gate.
    Networks from before the gates have none of these values, which reads as 0.
    """

    HOLD: str = "hold_weight"
    RESET: str = "reset_weight"
    RESET_BIAS: str = "reset_bias"
    KINDS: tuple[str, str] = (HOLD, RESET)
    VALUE: str = "weight"
    OPEN: float = 3.0  # a new reset gate lets 95 % of the past through

    @staticmethod
    def s_Of(link: Any) -> tuple[float, float]:
        """Return a link's hold and reset weights."""
        try:
            return getattr(link, GeneGates.HOLD, 0.0), getattr(link, GeneGates.RESET, 0.0)
        except Exception as exc:
            return AppLog.s_Handled(exc, (0.0, 0.0))
        finally:
            pass

    @staticmethod
    def s_Set(link: Any, hold: float, reset: float) -> bool:
        """Store both weights; a link that never had any stays as small as it was."""
        try:
            for name, value in zip(GeneGates.KINDS, (hold, reset), strict=True):
                if value or getattr(link, name, 0.0):
                    setattr(link, name, float(value))
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Bias(node: Any) -> float:
        """Return how far a neuron's reset gate is open by itself."""
        try:
            return float(getattr(node, GeneGates.RESET_BIAS, GeneGates.OPEN))
        except Exception as exc:
            return AppLog.s_Handled(exc, GeneGates.OPEN)
        finally:
            pass

    @staticmethod
    def s_Count(link: Any) -> int:
        """Return as how many connections a link counts: one per strength, at least one."""
        try:
            hold, reset = GeneGates.s_Of(link)
            if not hold and not reset:
                return 1
            return (link.weight != 0.0) + (hold != 0.0) + (reset != 0.0)
        except Exception as exc:
            return AppLog.s_Handled(exc, 1)
        finally:
            pass

    @staticmethod
    def s_Neurons(genome: Any) -> tuple[set[int], set[int]]:
        """Return the neurons with a hold gate and those with a reset gate."""
        try:
            hold, reset = set(), set()
            for (_, target), link in genome.connections.items():
                strengths = GeneGates.s_Of(link)
                if link.enabled and strengths[0]:
                    hold.add(target)
                if link.enabled and strengths[1]:
                    reset.add(target)
            return hold, reset
        except Exception as exc:
            raise ValueError(f"gates cannot be read: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Change(link: Any, change: Callable[[float], float]) -> bool:
        """Change every gate weight the link has; False when it has none."""
        try:
            strengths = GeneGates.s_Of(link)
            GeneGates.s_Set(link, *(change(value) if value else 0.0 for value in strengths))
            return any(strengths)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Take(link: Any, other: Any) -> bool:
        """Give a link the gate weights of another one."""
        try:
            return GeneGates.s_Set(link, *GeneGates.s_Of(other))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_TakeBias(node: Any, other: Any) -> bool:
        """Give a neuron the reset bias of another one."""
        try:
            wanted = GeneGates.s_Bias(other)
            if wanted != GeneGates.s_Bias(node):
                setattr(node, GeneGates.RESET_BIAS, wanted)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Plain(gene: Any) -> Any:
        """Take everything about gates off a copied link or neuron; returns it."""
        try:
            for name in (*GeneGates.KINDS, GeneGates.RESET_BIAS):
                gene.__dict__.pop(name, None)
            return gene
        except Exception:
            raise
        finally:
            pass
