"""Rows and columns, worked out as tkinter's grid does it."""

from typing import Any


class PageGrid:
    """A rule of a row or column has weight, minsize and uniform. Sizes are in pixels.

    A part is (first, count, size): from which row or column, over how many, and what it needs.
    """

    @staticmethod
    def s_Sizes(
        parts: list[tuple[int, int, float]], rules: dict[int, dict[str, Any]]
    ) -> list[float]:
        """Return how large every row or column has to be."""
        try:
            count = max([first + many for first, many, _ in parts] + [at + 1 for at in rules] + [0])
            weights = [float(rules.get(at, {}).get("weight", 0)) for at in range(count)]
            sizes = [float(rules.get(at, {}).get("minsize", 0)) for at in range(count)]
            for first, many, size in parts:
                if many == 1:
                    sizes[first] = max(sizes[first], size)
            PageGrid.s_Even(sizes, weights, rules)
            for first, many, size in sorted(parts, key=lambda part: part[1]):
                missing = size - sum(sizes[first:first + many])
                if many > 1 and missing > 0:
                    whole = sum(weights[first:first + many])
                    for place in range(first, first + many):
                        sizes[place] += missing * (weights[place] / whole if whole else 1.0 / many)
            PageGrid.s_Even(sizes, weights, rules)
            return sizes
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Even(
        sizes: list[float], weights: list[float], rules: dict[int, dict[str, Any]]
    ) -> bool:
        """Give those of a uniform group sizes in proportion to their weights."""
        try:
            groups: dict[str, list[int]] = {}
            for place in range(len(sizes)):
                name = str(rules.get(place, {}).get("uniform", "") or "")
                if name:
                    groups.setdefault(name, []).append(place)
            for places in groups.values():
                unit = max(sizes[place] / max(1.0, weights[place]) for place in places)
                for place in places:
                    sizes[place] = unit * max(1.0, weights[place])
            return bool(groups)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Edges(
        sizes: list[float], rules: dict[int, dict[str, Any]], room: float
    ) -> list[int]:
        """Share the room out by weight; returns where each begins, and where the last one ends.

        With too little room those with a weight give way, but not below their minsize.
        """
        try:
            now = list(sizes)
            weights = {place: float(rules.get(place, {}).get("weight", 0))
                       for place in range(len(now))}
            free = {place for place, weight in weights.items() if weight > 0}
            rest = room - sum(now)
            while free and abs(rest) > 1e-6:
                whole, left = sum(weights[place] for place in free), 0.0
                for place in list(free):
                    least = float(rules.get(place, {}).get("minsize", 0))
                    wanted = now[place] + rest * weights[place] / whole
                    if wanted < least:
                        left += wanted - least
                        wanted = least
                        free.discard(place)
                    now[place] = wanted
                rest = left
            edges = [0.0]
            for size in now:
                edges.append(edges[-1] + size)
            return [round(edge) for edge in edges]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Pads(pad: Any) -> tuple[float, float]:
        """Return the room before and after something."""
        try:
            first, last = pad if isinstance(pad, (tuple, list)) else (pad, pad)
            return float(first), float(last)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Fit(
        start: int, room: float, need: float, ends: tuple[bool, bool]
    ) -> tuple[int, int]:
        """Return where something begins in its cell and how large it is there.

        ends says whether it holds on to the first and to the last edge.
        """
        try:
            size = room if all(ends) else min(need, room)
            away = 0.0 if ends[0] else room - size if ends[1] else (room - size) / 2
            return start + int(away), max(1, round(size))
        except Exception:
            raise
        finally:
            pass
