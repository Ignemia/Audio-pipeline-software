"""Turns saved models and live genomes into one drawable form, and lays it out."""

from typing import Any

from src.dsp_math import FormantBandConstants
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.population_evaluator.utils import Population_Node_Layers

HIDDEN_ID: int = 1000  # model files have no neuron numbers: hidden ones are counted from here
HOP_MS: float = 20.0


def Network_Names(outputs: int) -> tuple[list[str], list[str]]:
    """Return readable names of the inputs and outputs."""
    try:
        bands = [f"{low:.0f}-{high:.0f} Hz" for low, high in FormantBandConstants.BAND_EDGES_HZ]
        names = ["Speech"]
        for formant in range(1, (outputs - 1) // 2 + 1):
            names += [f"F{formant} start", f"F{formant} width"]
        return bands, names
    except Exception as exc:
        raise ValueError(f"no names: {exc}") from exc
    finally:
        pass


def Network_From_Model(model: dict[str, Any]) -> dict[str, Any]:
    """Return {"nodes", "links"} for a network read by EvolutionRunStore.m_read_model."""
    try:
        inputs, layers = model["inputs"], model["layers"]
        hidden = len(layers) - model["outputs"]

        def Node_Id(column: int) -> int:
            """Inputs are negative, outputs start at 0, hidden neurons at HIDDEN_ID."""
            if column < inputs:
                return -column - 1
            node = column - inputs
            return node - hidden if node >= hidden else HIDDEN_ID + node

        gates = [(target, source) for target, source in model.get("gates", [])]
        gated = {target for target, _ in gates}
        known = {(target, source) for target, source, _ in model["links"]}
        only = [(*ends, 0.0) for ends in sorted(set(gates) - known)]  # links that reach no value
        nodes = [Network_Input(index) for index in range(inputs)]
        for index, layer in enumerate(layers):
            leak, bias = model.get("leak"), model.get("bias")
            nodes.append(
                {"id": Node_Id(inputs + index), "layer": layer,
                 "memory": HOP_MS / leak[index] if leak else None,
                 "bias": bias[index] if bias else 0.0, "gated": index in gated}
            )
        links = [
            {"source": Node_Id(source), "target": Node_Id(inputs + target), "weight": weight,
             "back": source >= inputs and layers[source - inputs] >= layers[target]}
            for target, source, weight in [*model["links"], *only]
        ]
        return {"nodes": nodes, "links": links}
    except Exception as exc:
        raise ValueError(f"model cannot be drawn: {exc}") from exc
    finally:
        pass


def Network_From_Genome(genome: Any) -> dict[str, Any]:
    """Return {"nodes", "links"} for a neat-python genome; ids are its own neuron numbers."""
    try:
        layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
        gated = set.union(*GeneGates.s_Neurons(genome))
        nodes = [Network_Input(index) for index in range(N.INPUT_COUNT)]
        nodes += [
            {"id": key, "layer": layers[key], "memory": HOP_MS * max(1.0, gene.time_constant),
             "bias": gene.bias, "gated": key in gated}
            for key, gene in sorted(genome.nodes.items())
        ]
        links = [
            {"source": source, "target": target, "weight": link.weight,
             "back": source >= 0 and layers.get(source, 0) >= layers[target]}
            for (source, target), link in genome.connections.items()
            if link.enabled and target in layers and (source < 0 or source in layers)
        ]
        return {"nodes": nodes, "links": links}
    except Exception as exc:
        raise ValueError(f"genome cannot be drawn: {exc}") from exc
    finally:
        pass


def Network_Input(index: int) -> dict[str, Any]:
    """Return the drawable form of an input band."""
    try:
        return {"id": -index - 1, "layer": -1, "memory": None, "bias": 0.0, "gated": False}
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
    except Exception:
        return set()
    finally:
        pass


def Network_Trim(view: dict[str, Any]) -> dict[str, Any]:
    """Return the network without hidden neurons that no output depends on, and their links."""
    try:
        useful = Network_Useful(view)
        nodes = [n for n in view["nodes"] if n["id"] < N.OUTPUT_COUNT or n["id"] in useful]
        links = [link for link in view["links"] if link["target"] in useful]
        return {"nodes": nodes, "links": links}
    except Exception:
        return view
    finally:
        pass


def Network_Places(view: dict[str, Any], width: float, height: float) -> dict[int, Any]:
    """Return id -> (x, y): bands left, outputs right, hidden neurons near what they connect."""
    try:
        left, right, top, bottom = 118.0, width - 118.0, 34.0, height - 34.0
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
    start: tuple[float, float], end: tuple[float, float], back: bool
) -> list[tuple[float, float]]:
    """Return the points of a smooth link; links back in time bow upwards."""
    try:
        (x1, y1), (x2, y2) = start, end
        reach = max(40.0, abs(x2 - x1) * 0.45)
        if back and abs(x2 - x1) < 30.0:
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
    except Exception:
        return [start, end]
    finally:
        pass
