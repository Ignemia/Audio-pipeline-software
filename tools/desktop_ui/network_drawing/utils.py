"""Works out where a network is drawn, scoped to NetworkDrawing; needs no window."""

from math import cos, pi, sin
from typing import Any

from tools.vad_training.network_canvas.utils import (
    Network_Curve,
    Network_Levels,
    Network_Places,
    Network_Trim,
    Network_Useful,
    Network_Within,
)

NOMINAL: tuple[float, float] = (900.0, 520.0)  # the size that a layout is made for
SIDE: float = 118.0  # of it, left and right, for the names; as in Network_Places
EDGE: float = 34.0  # above and below
LOOP: float = 28.0  # from a neuron up to the top of its connection to itself
PIECES: int = 24  # of that circle
MANY: int = 1500  # connections; from here on each is drawn with fewer pieces
FEW: int = 4  # every fourth point


def Drawing_Prepare(view: dict[str, Any]) -> dict[str, Any]:
    """Return a view with "places", "within" and "useful"; one that has them is not changed.

    This takes the longest, so it can be done in another thread.
    """
    try:
        if "places" in view:
            return view
        view = Network_Trim(view)
        levels = Network_Levels(view)
        return {**view, "places": Network_Places(view, *NOMINAL, levels),
                "within": Network_Within(view, levels), "useful": Network_Useful(view)}
    except Exception as exc:
        raise ValueError(f"no layout: {exc}") from exc
    finally:
        pass


def Drawing_Spread(
    places: dict[int, tuple[float, float]], size: tuple[int, int], scale: float,
    names: float = 0.0,
) -> dict[int, tuple[float, float]]:
    """Return the places of the layout for another size; the room for names is as
    wide as the widest one needs, but never more than a quarter.

    All steps of Network_Places are shares of the room between the edges, so this gives the same
    as a layout made for that size.
    """
    try:
        side, edge = max(SIDE * scale, min(names, size[0] / 4.0)), EDGE * scale
        wide = (size[0] - side - SIDE * scale) / (NOMINAL[0] - 2.0 * SIDE)
        high = (size[1] - 2.0 * edge) / (NOMINAL[1] - 2.0 * EDGE)
        return {key: (side + (x - SIDE) * wide, edge + (y - EDGE) * high)
                for key, (x, y) in places.items()}
    except Exception as exc:
        raise ValueError(f"the layout has no room: {exc}") from exc
    finally:
        pass


def Drawing_Curves(
    view: dict[str, Any], places: dict[int, tuple[float, float]]
) -> list[list[tuple[float, float]]]:
    """Return the points of every connection; a connection of a neuron to itself is a loop."""
    try:
        curves, every = [], FEW if len(view["links"]) > MANY else 1
        for link in view["links"]:
            source, target = link["source"], link["target"]
            start, end = places[source], places[target]
            if source == target:
                x, y = end
                turns = [2.0 * pi * place / PIECES for place in range(PIECES + 1)]
                curves.append([(x + LOOP / 2.0 * sin(turn), y - LOOP / 2.0 * (1.0 - cos(turn)))
                               for turn in turns])
                continue
            within = (source, target) in view["within"]
            curves.append(Network_Curve(start, end, link["back"], within)[::every])
        return curves
    except Exception as exc:
        raise ValueError(f"the connections cannot be drawn: {exc}") from exc
    finally:
        pass
