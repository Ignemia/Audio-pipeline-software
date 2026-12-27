"""One shape that a part of the new networks of NEAT has."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PopulationDesign:
    """Layers of neurons between inputs and output, the number of connections, and what share of
    the new networks is made like this.
    """

    m_layers: tuple[int, ...] = (3, 4, 7, 2)
    m_links: int = 128
    m_share: float = 5.0  # percent

    MOST_NEURONS = 200
    MOST_LINKS = 8000
    WHOLE = 100.0

    def __post_init__(self) -> bool:
        """Refuse what no network can have."""
        try:
            if not self.m_layers or min(self.m_layers) < 1 or (
                sum(self.m_layers) > self.MOST_NEURONS):
                raise ValueError(f"Every layer needs a neuron, all at most {self.MOST_NEURONS}.")
            least = self.s_Least(self.m_layers)
            if not least <= self.m_links <= self.MOST_LINKS:
                raise ValueError(
                    f"{self.m_name()} needs {least} to {self.MOST_LINKS:,} connections.")
            if not 0.0 <= self.m_share <= self.WHOLE:
                raise ValueError(f"A share must be from 0 to {self.WHOLE:g} %.")
            return True
        except ValueError:
            raise
        finally:
            pass

    @staticmethod
    def s_Least(layers: tuple[int, ...]) -> int:
        """Return the fewest links with which every neuron hears something and is heard."""
        try:
            return layers[0] + sum(max(pair) for pair in zip(
                layers, layers[1:], strict=False)) + layers[-1]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Layers(text: str) -> tuple[int, ...]:
        """Return the layers of a text like "I-3-4-7-2-O"; the letters may be left out."""
        try:
            parts = text.strip().upper().removeprefix("I").removesuffix("O").strip(" -")
            return tuple(int(part) for part in parts.split("-"))
        except ValueError as exc:
            raise ValueError(f"'{text}' is no shape like I-3-4-7-2-O.") from exc
        finally:
            pass

    def m_name(self) -> str:
        """Return the layers as a text."""
        try:
            return "-".join(["I", *(str(count) for count in self.m_layers), "O"])
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return the values for a file."""
        try:
            return {"layers": list(self.m_layers), "links": self.m_links, "share": self.m_share}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "PopulationDesign":
        """Return a stored design; raises ValueError when it is damaged."""
        try:
            return PopulationDesign(tuple(int(count) for count in raw["layers"]),
                                    int(raw["links"]), float(raw["share"]))
        except (KeyError, TypeError) as exc:
            raise ValueError(f"not a design: {exc}") from exc
        finally:
            pass
