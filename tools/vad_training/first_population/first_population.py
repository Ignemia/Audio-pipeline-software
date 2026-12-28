"""What the new random networks of the specialists' NEAT trainings look like."""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.population_design import PopulationDesign


@dataclass(frozen=True)
class FirstPopulation:
    """Any number of designs, each with its share. All other networks have a random size: a number
    of neurons and of links between two limits, in one to three layers.

    The neurons of all networks have the same numbers, so that they stay related. What is linked
    to what, and how strongly, is random; every neuron hears something and leads to the answer.
    """

    m_neurons_least: int = 5
    m_neurons_most: int = 12
    m_links_least: int = 64
    m_links_most: int = 128
    m_designs: tuple[PopulationDesign, ...] = ()

    SIZES = ("neurons_least", "neurons_most", "links_least", "links_most")
    MOST_LAYERS = 3  # of a network without a design
    FILE = "first.json"  # in the folder of a training
    PLACE = "first_population"  # on neat's settings, and there:
    MADE = "first_made"  # how many networks each design, and at last the rest, has already

    def __post_init__(self) -> bool:
        """Refuse what no population can have."""
        try:
            neurons, links = PopulationDesign.MOST_NEURONS, PopulationDesign.MOST_LINKS
            if not 1 <= self.m_neurons_least <= self.m_neurons_most <= neurons:
                raise ValueError(f"Neurons: from 1 to {neurons}, the least first.")
            if not self.m_links_least <= self.m_links_most <= links:
                raise ValueError(f"Connections: at most {links:,}, the least first.")
            least = PopulationDesign.s_Least((self.m_neurons_least,))
            if self.m_links_least < least:
                raise ValueError(f"These neurons need at least {least} connections.")
            if self.m_rest() < -1e-6:
                raise ValueError("The designs take more than the whole population.")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_rest(self) -> float:
        """Return the share of networks without a design, in percent."""
        try:
            return PopulationDesign.WHOLE - sum(design.m_share for design in self.m_designs)
        except Exception:
            raise
        finally:
            pass

    def m_most(self) -> int:
        """Return how many neurons a network has at most."""
        try:
            return max(self.m_neurons_most,
                       *(sum(design.m_layers) for design in self.m_designs), 0)
        except Exception:
            raise
        finally:
            pass

    def m_turn(self, made: list[int]) -> int:
        """Return which design the next network follows, the last number: none; it is counted.

        That is always the one that lacks most, so every share is right for any number of networks.
        """
        try:
            shares = [*(design.m_share for design in self.m_designs), max(0.0, self.m_rest())]
            if len(made) != len(shares):
                made[:] = [0] * len(shares)
            whole = (sum(made) + 1) / PopulationDesign.WHOLE
            place = max(range(len(shares)), key=lambda one: whole * shares[one] - made[one])
            made[place] += 1
            return place
        except Exception:
            raise
        finally:
            pass

    def __m_plan(self, place: int) -> tuple[tuple[int, ...], int]:
        """Return the layers and the number of links of a network."""
        try:
            if place < len(self.m_designs):
                return self.m_designs[place].m_layers, self.m_designs[place].m_links
            left = random.randint(self.m_neurons_least, self.m_neurons_most)
            cuts = sorted(random.sample(range(1, left), min(
                left - 1, random.randint(0, self.MOST_LAYERS - 1))))
            layers = tuple(end - start for start, end in zip(
                [0, *cuts], [*cuts, left], strict=True))
            links = random.randint(self.m_links_least, self.m_links_most)
            return layers, max(links, PopulationDesign.s_Least(layers))
        except Exception:
            raise
        finally:
            pass

    def m_wire(
        self, inputs: list[int], keys: list[int], made: list[int]
    ) -> tuple[list[int], list[tuple[int, int]]]:
        """Return the neurons of the next network, taken from keys, and its links.

        First every neuron gets a link on both sides, then links between neighbouring layers are
        added until there are enough. When all of these exist, links that skip layers follow. A
        network that has no place for more stays with fewer.
        """
        try:
            layers, wanted = self.__m_plan(self.m_turn(made))
            rows, start = [list(inputs)], 0
            for count in layers:
                rows.append(keys[start : start + count])
                start += count
            rows.append([N.OPEN])
            links: set[tuple[int, int]] = set()
            for place, (before, after) in enumerate(zip(rows, rows[1:], strict=False)):
                before, after = (random.sample(row, len(row)) for row in (before, after))
                count = max(len(after), len(before) if place else 0)  # inputs may stay unheard
                links |= {(before[step % len(before)], after[step % len(after)])
                          for step in range(count)}
            for near in (True, False):
                free = [(source, target) for first, row in enumerate(rows)
                        for second in range(first + 1, len(rows)) if (second == first + 1) == near
                        for source in row for target in rows[second]
                        if (source, target) not in links]
                links |= set(random.sample(free, min(len(free), max(0, wanted - len(links)))))
            return [key for row in rows[1:-1] for key in row], sorted(links)
        except Exception as exc:
            raise ValueError(f"no first network: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {**{name: getattr(self, f"m_{name}") for name in self.SIZES},
                    "designs": [design.m_to_dict() for design in self.m_designs]}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: Any) -> "FirstPopulation":
        """Return stored values; standard ones when they are missing or damaged."""
        try:
            values: dict[str, Any] = {f"m_{name}": int(raw[name])
                                      for name in FirstPopulation.SIZES if name in raw}
            designs = tuple(PopulationDesign.s_FromDict(one) for one in raw.get("designs", ()))
            return FirstPopulation(**values, m_designs=designs)
        except (AttributeError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, FirstPopulation())
        finally:
            pass

    def m_store(self, folder: Path) -> bool:
        """Write it down for the training in a folder."""
        try:
            text = json.dumps(self.m_to_dict(), indent=1).encode("utf-8")
            return EvolutionRunFolder.s_Write(Path(folder) / self.FILE, text).is_file()
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def s_Read(folder: Path) -> "FirstPopulation | None":
        """Return what a training was told; None when it was not."""
        try:
            path = Path(folder) / FirstPopulation.FILE
            if not path.is_file():
                return None
            return FirstPopulation.s_FromDict(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass
