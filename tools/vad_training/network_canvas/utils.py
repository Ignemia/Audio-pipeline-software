"""Turns saved models and live genomes into one drawable form, and lays it out."""

import math
from typing import Any

from src.dsp_math import FormantBandConstants
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.population_evaluator.utils import Population_Node_Layers

HIDDEN_ID: int = 1000  # model files have no neuron numbers: hidden ones are counted from here
HOP_MS: float = 20.0
STEP_SHARE: float = 0.2  # of the gap to the next column: one step right inside a layer
SPAN_SHARE: float = 0.42  # of that gap: how far right the deepest neuron of a layer may go
DENSE_SHARE: float = 0.8  # of all pairs linked both ways: steps would mean nothing
LABEL_SHARES: tuple[float, ...] = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)  # of a line, from its far end
LABEL_ROWS: tuple[float, ...] = (0.0, 1.1, -1.1, 2.2, -2.2)  # label heights beside its line
NEURON_SIZE: tuple[float, float] = (20.0, 20.0)
GATE_NAMES: tuple[str, str] = ("hold", "reset")
SMALL: float = 0.1  # weights below it get a third digit
SLANT_LEAST: float = 6.0  # pixels sideways before a link inside a layer is drawn slanted
SIDE_ROOM: float = 118.0  # pixels beside the outer columns, for the names
NAMED_ROOM: float = 178.0  # left of the inputs when one says what it did over a time


def Network_Names(outputs: int) -> tuple[list[str], list[str]]:
    """Return readable names of the inputs and outputs."""
    try:
        bands = [f"{low:.0f}-{high:.0f} Hz" for low, high in FormantBandConstants.BAND_EDGES_HZ]
        names = ["Open", "Speech", "Whisper", "Singing"]
        for formant in range(1, (outputs - N.BAND_FIRST) // 2 + 1):
            names += [f"F{formant} start", f"F{formant} width"]
        return bands, names
    except Exception as exc:
        raise ValueError(f"no names: {exc}") from exc
    finally:
        pass


def Network_From_Model(model: dict[str, Any]) -> dict[str, Any]:
    """Return {"nodes", "links", "kind"} for a network from EvolutionRunStore.m_read_model."""
    try:
        inputs, layers = model["inputs"], model["layers"]
        hidden = len(layers) - model["outputs"]

        def Node_Id(column: int) -> int:
            """Inputs are negative, outputs start at 0, hidden neurons at HIDDEN_ID."""
            if column < inputs:
                return -column - 1
            node = column - inputs
            return node - hidden if node >= hidden else HIDDEN_ID + node

        strengths = [{(target, source): weight for target, source, weight in kind}
                     for kind in model.get("gates", [])]
        gates = [ends for kind in strengths for ends in kind]
        gated = {target for target, _ in gates}
        known = {(target, source) for target, source, _ in model["links"]}
        only = [(*ends, 0.0) for ends in sorted(set(gates) - known)]  # links that reach no value
        heard = {source for _, source, *_ in [*model["links"], *gates]}
        times = model.get("lookback_ms", [])
        nodes = [Network_Input(index, times) for index in range(inputs)
                 if index < N.INPUT_COUNT or index in heard]
        for index, layer in enumerate(layers):
            leak, bias = model.get("leak"), model.get("bias")
            nodes.append(
                {"id": Node_Id(inputs + index), "layer": layer,
                 "memory": HOP_MS / leak[index] if leak else None,
                 "bias": bias[index] if bias else 0.0, "gated": index in gated,
                 "name": model.get("names", {}).get(str(inputs + index), "")}
            )
        links = [
            {"source": Node_Id(source), "target": Node_Id(inputs + target), "weight": weight,
             "gates": tuple(kind.get((target, source), 0.0) for kind in strengths),
             "back": source >= inputs and layers[source - inputs] >= layers[target]}
            for target, source, weight in [*model["links"], *only]
        ]
        return {"nodes": nodes, "links": links, "kind": model.get("kind")}
    except Exception as exc:
        raise ValueError(f"model cannot be drawn: {exc}") from exc
    finally:
        pass


def Network_From_Genome(genome: Any, times: tuple[float, ...] = ()) -> dict[str, Any]:
    """Return {"nodes", "links"} for a neat-python genome; ids are its own neuron numbers.

    times are how far it looks back; its inputs for that are drawn when something hears them.
    """
    try:
        layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
        gated = set.union(*GeneGates.s_Neurons(genome))
        heard = {-source - 1 for source, _ in genome.connections if source < 0}
        nodes = [Network_Input(index, list(times))
                 for index in sorted(heard | set(range(N.INPUT_COUNT)))]
        titles = dict(zip(getattr(genome, "answers", ()), AnswerNeurons.TITLES.values(),
                          strict=False))
        nodes += [
            {"id": key, "layer": layers[key], "memory": HOP_MS * max(1.0, gene.time_constant),
             "bias": gene.bias, "gated": key in gated, "name": titles.get(key, "")}
            for key, gene in sorted(genome.nodes.items())
        ]
        links = [
            {"source": source, "target": target, "weight": link.weight,
             "gates": GeneGates.s_Of(link),
             "back": source >= 0 and layers.get(source, 0) >= layers[target]}
            for (source, target), link in genome.connections.items()
            if link.enabled and target in layers and (source < 0 or source in layers)
        ]
        return {"nodes": nodes, "links": links}
    except Exception as exc:
        raise ValueError(f"genome cannot be drawn: {exc}") from exc
    finally:
        pass


def Network_Input(index: int, times: list[float] | None = None) -> dict[str, Any]:
    """Return the drawable form of an input: a band, or what it did within a lookback time."""
    try:
        name = ""
        if index >= N.INPUT_COUNT:
            place, rest = divmod(index - N.INPUT_COUNT, 2 * N.INPUT_COUNT)
            low, high = FormantBandConstants.BAND_EDGES_HZ[rest % N.INPUT_COUNT]
            time = f" {times[place]:.0f} ms" if times and place < len(times) else ""
            what = "average" if rest < N.INPUT_COUNT else "movement"
            name = f"{low:.0f}-{high:.0f} Hz {what}{time}"
        return {
            "name": name, "id": -index - 1, "layer": -1, "memory": None, "bias": 0.0,
            "gated": False,
        }
    except Exception:
        raise
    finally:
        pass


def Network_Useful(view: dict[str, Any]) -> set[int]:
    """Return every id that has a path to an output; the rest has no effect."""
    try:
        useful = {link["target"] for link in view["links"] if 0 <= link["target"] < HIDDEN_ID
                  and link["target"] < N.OUTPUT_COUNT}
        grown = True
        while grown:
            more = {link["source"] for link in view["links"] if link["target"] in useful} - useful
            useful |= more
            grown = bool(more)
        return useful
    except Exception as exc:
        return AppLog.s_Handled(exc, set())
    finally:
        pass


def Network_Trim(view: dict[str, Any]) -> dict[str, Any]:
    """Return the network without hidden neurons that no output depends on, and their links."""
    try:
        useful = Network_Useful(view)
        nodes = [n for n in view["nodes"] if n["id"] < N.OUTPUT_COUNT or n["id"] in useful]
        links = [link for link in view["links"] if link["target"] in useful]
        return {**view, "nodes": nodes, "links": links}
    except Exception as exc:
        return AppLog.s_Handled(exc, view)
    finally:
        pass


def Network_Levels(view: dict[str, Any]) -> dict[int, int]:
    """Return hidden id -> steps to the right inside its layer: one more than what it reads.

    Loops are cut where a search in the neurons' processing order closes them, and self links
    are ignored. A GRU, and a layer where nearly all read each other both ways, gets no steps.
    """
    try:
        if view.get("kind") == "gru":
            return {}
        layer = {n["id"]: n["layer"] for n in view["nodes"] if n["id"] >= N.OUTPUT_COUNT}
        readers: dict[int, set[int]] = {key: set() for key in layer}
        for link in view["links"]:
            source, target = link["source"], link["target"]
            inside = source in layer and target in layer and source != target
            if inside and layer[source] == layer[target]:
                readers[source].add(target)
        for depth in set(layer.values()):
            members = [key for key in layer if layer[key] == depth]
            both = sum(1 for key in members for other in readers[key] if key in readers[other])
            pairs = len(members) * (len(members) - 1)  # ordered, as "both" counts them
            if len(members) > 2 and both >= DENSE_SHARE * pairs:
                readers.update({key: set() for key in members})
        order = {key: position for position, key in enumerate(layer)}
        levels = dict.fromkeys(layer, 0)
        ranked = Network_Ranked(readers, order)
        rank = {key: position for position, key in enumerate(ranked)}
        for source in ranked:
            for target in readers[source]:
                if rank[target] > rank[source]:  # otherwise the link closes a loop
                    levels[target] = max(levels[target], levels[source] + 1)
        return levels
    except Exception as exc:
        return AppLog.s_Handled(exc, {})
    finally:
        pass


def Network_Ranked(readers: dict[int, set[int]], order: dict[int, int]) -> list[int]:
    """Return the ids with every source before its readers, except where a loop closes."""
    try:
        seen: set[int] = set()
        finished: list[int] = []
        for root in order:
            if root in seen:
                continue
            seen.add(root)
            stack = [(root, iter(sorted(readers[root], key=order.__getitem__)))]
            while stack:  # depth first without recursion: chains may be long
                key, waiting = stack[-1]
                found = next((item for item in waiting if item not in seen), None)
                if found is None:
                    stack.pop()
                    finished.append(key)
                else:
                    seen.add(found)
                    stack.append((found, iter(sorted(readers[found], key=order.__getitem__))))
        return finished[::-1]
    except Exception:
        raise
    finally:
        pass


def Network_Within(view: dict[str, Any], levels: dict[int, int]) -> set[tuple[int, int]]:
    """Return the links between two neurons of one layer that stand on different steps."""
    try:
        layer = {node["id"]: node["layer"] for node in view["nodes"]}
        return {
            (link["source"], link["target"])
            for link in view["links"]
            if layer[link["source"]] == layer[link["target"]]
            and levels.get(link["source"], 0) != levels.get(link["target"], 0)
        }
    except Exception as exc:
        return AppLog.s_Handled(exc, set())
    finally:
        pass


def Network_Places(
    view: dict[str, Any], width: float, height: float, levels: dict[int, int] | None = None
) -> dict[int, Any]:
    """Return id -> (x, y): bands left, outputs right, hidden neurons near what they connect.

    levels is Network_Levels(view), passed in by callers that keep it between drawings.
    """
    try:
        room = NAMED_ROOM if any(n.get("name") for n in view["nodes"] if n["id"] < 0) else SIDE_ROOM
        left, right, top, bottom = room, width - SIDE_ROOM, 34.0, height - 34.0
        inputs = [node["id"] for node in view["nodes"] if node["id"] < 0]
        outputs = sorted(n["id"] for n in view["nodes"] if 0 <= n["id"] < N.OUTPUT_COUNT)
        hidden = [node for node in view["nodes"] if node["id"] >= N.OUTPUT_COUNT]
        places: dict[int, Any] = {}
        for x, column in ((left, inputs), (right, outputs)):
            step = (bottom - top) / max(1, len(column))
            for row, key in enumerate(column):
                places[key] = (x, top + step * (row + 0.5))
        depths = sorted({node["layer"] for node in hidden})
        columns = [[n["id"] for n in hidden if n["layer"] == depth] for depth in depths]
        for number, column in enumerate(columns):
            x = left + (right - left) * (number + 1) / (len(columns) + 1)
            places.update(dict.fromkeys(column, (x, (top + bottom) / 2)))
        for _ in range(4):
            for column in columns:
                Network_Order_Column(view, places, column, top, bottom)
        levels = Network_Levels(view) if levels is None else levels
        gap = (right - left) / (len(columns) + 1)
        for column in columns:
            deepest = max([levels.get(key, 0) for key in column] + [1])
            step = gap * min(STEP_SHARE, SPAN_SHARE / deepest)
            for key in column:
                places[key] = (places[key][0] + step * levels.get(key, 0), places[key][1])
        return places
    except Exception as exc:
        raise ValueError(f"no layout: {exc}") from exc
    finally:
        pass


def Network_Order_Column(
    view: dict[str, Any], places: dict[int, Any], column: list[int], top: float, bottom: float
) -> bool:
    """Sort one column by the average height of its neighbours, which avoids crossings."""
    try:
        def Pull(key: int) -> float:
            """Weighted mean height of everything linked with a neuron."""
            near = [
                (abs(link["weight"]) + 0.1, places[other][1])
                for link in view["links"] if link["source"] != link["target"]
                for mine, other in ((link["source"], link["target"]),
                                    (link["target"], link["source"])) if mine == key
            ]
            total = sum(weight for weight, _ in near)
            return sum(weight * y for weight, y in near) / total if near else bottom

        pulls = {key: Pull(key) for key in column}
        step = (bottom - top) / max(1, len(column))
        for row, key in enumerate(sorted(column, key=lambda item: pulls[item])):
            places[key] = (places[key][0], top + step * (row + 0.5))
        return True
    except Exception:
        raise
    finally:
        pass


def Network_Curve(
    start: tuple[float, float], end: tuple[float, float], back: bool, within: bool = False
) -> list[tuple[float, float]]:
    """Return the points of a smooth link; links back in time bow upwards.

    A link within a layer is a nearly straight slant; its slight bow turns with the direction,
    so the two links of a mutual pair stay apart.
    """
    try:
        (x1, y1), (x2, y2) = start, end
        reach = max(40.0, abs(x2 - x1) * 0.45)
        if within and abs(x2 - x1) >= SLANT_LEAST:
            length = math.hypot(x2 - x1, y2 - y1)
            bow = min(14.0, 0.06 * length) / length
            aside, down = -(y2 - y1) * bow, (x2 - x1) * bow
            controls = (
                (x1 + (x2 - x1) / 3 + aside, y1 + (y2 - y1) / 3 + down),
                (x2 - (x2 - x1) / 3 + aside, y2 - (y2 - y1) / 3 + down),
            )
        elif back and abs(x2 - x1) < 30.0:
            bow = 26.0 + 0.32 * abs(y2 - y1)
            side = bow if y2 > y1 else -bow
            controls = ((x1 + side, y1 + 0.2 * (y2 - y1)), (x2 + side, y2 - 0.2 * (y2 - y1)))
        elif back:
            lift = 46.0 + 0.18 * abs(x2 - x1)
            controls = ((x1 + 30.0, y1 - lift), (x2 - 30.0, y2 - lift))
        else:
            controls = ((x1 + reach, y1), (x2 - reach, y2))
        points = []
        for index in range(25):
            t = index / 24.0
            a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t**2 * (1 - t), t**3
            points.append(
                (a * x1 + b * controls[0][0] + c * controls[1][0] + d * x2,
                 a * y1 + b * controls[0][1] + c * controls[1][1] + d * y2)
            )
        return points
    except Exception as exc:
        return AppLog.s_Handled(exc, [start, end])
    finally:
        pass


def Network_Label(link: dict[str, Any]) -> str:
    """Return a link's weights in words, and its delay when it hears the step before.

    hold and reset are its weights to the gates of the neuron. Many links reach only those.
    """
    try:
        gates = zip(GATE_NAMES, link.get("gates", ()), strict=False)
        parts = [f"{name} {value:+.2f}" for name, value in gates if value]
        if link["weight"]:
            parts.insert(0, f"{link['weight']:+.{2 if abs(link['weight']) >= SMALL else 3}f}")
        late = [f"{HOP_MS:.0f} ms late"] if link["back"] else []
        return " \u00b7 ".join([*(parts or ["only a gate"]), *late])
    except Exception:
        raise
    finally:
        pass


def Network_Label_Places(
    links: list[dict[str, Any]], lines: list[list[tuple[float, float]]], picked: int | None,
    sizes: list[tuple[float, float]], neurons: list[tuple[float, float]] | None = None,
) -> list[tuple[float, float]]:
    """Return the middle of every label, at its line and apart from others and from neurons.

    A label stands near the other neuron, where the lines of the picked one have spread. When all
    places on a line are taken it moves beside it, to where it covers least.
    """
    try:
        taken = [(spot, NEURON_SIZE) for spot in neurons or []]
        made: list[tuple[float, float]] = []
        for link, line, (wide, high) in zip(links, lines, sizes, strict=True):
            order = line if link["target"] == picked else line[::-1]
            shares = (LABEL_SHARES if len(line) > 1 else (0.0,))
            line_spots = [order[round(share * (len(order) - 1))] for share in shares]
            spots = [(x, y + rows * high) for rows in LABEL_ROWS for x, y in line_spots]

            def Covered(
                spot: tuple[float, float], half: tuple[float, float] = (wide, high)
            ) -> float:
                """Return the area that other labels already take there."""
                return sum(
                    max(0.0, (half[0] + a) / 2 - abs(spot[0] - x))
                    * max(0.0, (half[1] + b) / 2 - abs(spot[1] - y))
                    for (x, y), (a, b) in taken
                )

            made.append(min(spots, key=Covered))  # the first of equally good ones
            taken.append((made[-1], (wide, high)))
        return made
    except Exception as exc:
        raise ValueError(f"labels cannot be placed: {exc}") from exc
    finally:
        pass
