"""What every neuron of a network costs, by how it is connected."""

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog


@dataclass(frozen=True)
class NeuronPrice:
    """Connections to inputs, to other neurons and to outputs are counted apart, each in areas:

    below the least number every missing one costs a lot; up to the second number they are free
    and a neuron costs next to nothing; from there the price rises evenly to one amount at the
    third number; beyond that it is never less than this amount and grows by a share with every
    connection. How far a neuron looks back to itself costs by the time.

    The price of a network is that of all its neurons. It becomes a share of the points by one of
    three translations, which agree at a price of PER.
    """

    m_inputs_least: float = 2.0
    m_inputs_free: float = 16.0
    m_inputs_more: float = 32.0
    m_neurons_least: float = 1.0
    m_neurons_free: float = 6.0
    m_neurons_more: float = 12.0
    m_outputs_least: float = 0.0
    m_outputs_free: float = 1.0
    m_outputs_more: float = 3.0
    m_exist: float = 0.1  # price of a neuron with nothing wrong
    m_missing: float = 5.0  # of every connection below the least number
    m_more: float = 1.0  # at the end of the third area
    m_growth: float = 10.0  # percent, for every connection beyond it
    m_self_step: float = 0.02  # for every 5 ms that a neuron looks back to itself
    m_self_growth: float = 5.0  # percent, for every 5 ms above 20 ms
    m_runner: float = 5.0  # percent of the points in the stage that a price of PER costs
    m_total: float = 5.0  # the same for the points of the whole network
    m_translation: str = "even"

    KINDS = ("inputs", "neurons", "outputs")
    EDGES = ("least", "free", "more")
    PER = 10.0
    HOP_MS = 20.0
    STEP_MS = 5.0
    FREE_MS = 20.0  # up to here the price of looking back grows evenly
    # translations: which power of price / PER is lost
    POWERS = {"even": 1.0, "gentle": 2.0, "harsh": 0.5}
    MOST_PRICE = 1e6  # of a neuron; growth would soon have no number any more
    MOST_CUT = 1e3
    MOST_LINKS = 1000.0
    LIMITS = {
        "exist": (0.0, 100.0), "missing": (0.0, 1000.0), "more": (0.0, 1000.0),
        "growth": (0.0, 100.0), "self_step": (0.0, 100.0), "self_growth": (0.0, 100.0),
        "runner": (0.0, 100.0), "total": (0.0, 100.0),
    }

    def __post_init__(self) -> bool:
        """Refuse numbers that make no sense."""
        try:
            for name, value in self.m_to_dict().items():
                if name == "translation":
                    if value not in self.POWERS:
                        raise ValueError(f"There is no translation '{value}'.")
                    continue
                low, high = self.LIMITS.get(name, (0.0, self.MOST_LINKS))
                if not low <= value <= high:
                    raise ValueError(f"It must be from {low:g} to {high:g}.")
            for kind in self.KINDS:
                least, free, more = self.m_edges(kind)
                if not least <= free <= more:
                    raise ValueError("Every area must end after the one before it.")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_edges(self, kind: str) -> tuple[float, float, float]:
        """Return the least number, the last free one, and the end of the area above."""
        try:
            least, free, more = (float(getattr(self, f"m_{kind}_{edge}")) for edge in self.EDGES)
            return least, free, more
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Wiring(genome: Any) -> list[int]:
        """Return four numbers for every neuron, one after another: connections to inputs, to
        other neurons and to outputs, and the milliseconds that it looks back to itself.

        A neuron that forgets everything at once looks back 0 ms; the drawing shows it as 20 ms,
        the length of one step. A connection to itself adds a step.
        """
        try:
            free = set(getattr(genome, "answers", ()))  # answer neurons cost nothing
            counts = {key: [0, 0, 0] for key in genome.nodes
                      if key >= N.OUTPUT_COUNT and key not in free}
            itself = set()
            for (source, target), link in genome.connections.items():
                if not link.enabled or source in free or target in free:
                    continue
                if source == target:
                    itself.add(source)
                    continue
                for one, other in ((source, target), (target, source)):
                    if one in counts:
                        place = 0 if other < 0 else 1 if other in counts else 2
                        counts[one][place] += 1
            wiring: list[int] = []
            for key, count in counts.items():
                memory = getattr(genome.nodes[key], "time_constant", 1.0)
                steps = max(1.0, memory) - 1.0 + (key in itself)
                wiring += [*count, round(NeuronPrice.HOP_MS * steps)]
            return wiring
        except Exception as exc:
            raise ValueError(f"the connections cannot be counted: {exc}") from exc
        finally:
            pass

    def m_each(self, wiring: list[int]) -> np.ndarray:
        """Return the price of every neuron."""
        try:
            table = np.asarray(wiring, dtype=np.float64).reshape(-1, len(self.KINDS) + 1)
            prices = np.full(len(table), self.m_exist)
            for place, kind in enumerate(self.KINDS):
                least, free, more = self.m_edges(kind)
                count, width = table[:, place], more - free
                inside = np.clip(count - free, 0.0, width) / (width or 1.0)
                beyond = np.maximum(0.0, count - more)
                prices += self.m_missing * np.maximum(0.0, least - count)
                prices += np.where(beyond > 0.0, self.__m_grown(self.m_growth, beyond),
                                   inside) * self.m_more
            back = table[:, -1]
            late = np.maximum(0.0, back - self.FREE_MS) / self.STEP_MS
            prices += self.m_self_step * back / self.STEP_MS * self.__m_grown(
                self.m_self_growth, late)
            return np.minimum(self.MOST_PRICE, prices)
        except Exception as exc:
            raise ValueError(f"the neurons have no price: {exc}") from exc
        finally:
            pass

    def __m_grown(self, percent: float, steps: np.ndarray) -> np.ndarray:
        """Return by what a price is multiplied after so many steps of growth."""
        try:
            return np.exp(np.minimum(np.log(self.MOST_PRICE), np.log1p(percent / 100.0) * steps))
        except Exception:
            raise
        finally:
            pass

    def m_price(self, wiring: list[int] | None) -> float | None:
        """Return the price of a network; None when its connections were not counted."""
        try:
            return None if wiring is None else round(float(self.m_each(wiring).sum()), 3)
        except ValueError:
            raise
        finally:
            pass

    def m_cut(self, price: float | None, whole: bool = False, translation: str = "") -> float:
        """Return the share of the points that a price costs; it may be more than all of them.

        whole: of the points of the whole network instead of those in the stage.
        """
        try:
            if price is None:
                return 0.0
            power = self.POWERS[translation or self.m_translation]
            harsh = (self.m_total if whole else self.m_runner) / 100.0
            return min(self.MOST_CUT, harsh * (max(0.0, price) / self.PER) ** power)
        except Exception as exc:
            raise ValueError(f"the price cannot be translated: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the numbers by name."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any) -> "NeuronPrice":
        """Return stored numbers; the standard ones when they are missing or damaged."""
        try:
            standard = NeuronPrice().m_to_dict()
            known = {name: raw[name] for name in standard if name in raw}
            values: dict[str, Any] = {
                f"m_{name}": str(value) if name == "translation" else float(value)
                for name, value in {**standard, **known}.items()}
            return NeuronPrice(**values)
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, NeuronPrice())
        finally:
            pass
