"""Variants of a network, and a small GRU grown into a larger one."""

import copy
from typing import Any

import numpy as np

from tools.vad_training.gene_gates import GeneGates

CHANGED_SHARE: float = 0.3
WEIGHT_LIMIT: float = 8.0
GATES: int = 3


def Champion_Vary(genome: Any, step: float, dice: np.random.Generator) -> bool:
    """Change about a third of the values by a share of their size; links stay as they are."""
    try:
        def Moved(value: float) -> float:
            """Return the value, sometimes shifted a little."""
            if dice.random() >= CHANGED_SHARE:
                return value
            return float(value + dice.normal(0.0, step) * max(0.3, abs(value)))

        def Limited(value: float) -> float:
            """Return the same for a weight, which has a limit."""
            return max(-WEIGHT_LIMIT, min(WEIGHT_LIMIT, Moved(value)))

        for link in genome.connections.values():
            link.weight = Limited(link.weight)
            GeneGates.s_Change(link, Limited)
        for node in genome.nodes.values():
            node.bias = Moved(node.bias)
            if GeneGates.s_Bias(node) != GeneGates.OPEN:
                node.reset_bias = Moved(node.reset_bias)
            node.time_constant = min(60.0, max(1.0, Moved(node.time_constant)))
        return True
    except Exception as exc:
        raise ValueError(f"network cannot be varied: {exc}") from exc
    finally:
        pass


def Champion_Variants(genome: Any, count: int, step: float, seed: int) -> list[Any]:
    """Return the original and count - 1 variants."""
    try:
        dice, family = np.random.default_rng(seed), [copy.deepcopy(genome)]
        for _ in range(max(0, count - 1)):
            child = copy.deepcopy(genome)
            Champion_Vary(child, step, dice)
            family.append(child)
        return family
    except Exception:
        raise
    finally:
        pass


def Champion_Grow_Gru(
    torch: Any, stored: dict[str, Any], units: int, layers: int = 1
) -> dict[str, Any] | None:
    """Return the GRU's values for a network with more units; None when it does not fit.

    The old units keep working exactly as before. New ones listen, but start without influence on
    the old ones and with hardly any on the outputs.
    """
    try:
        gru, head = stored["gru"], stored["head"]
        old = head["weight"].shape[1]
        depth = sum(1 for name in gru if name.startswith("weight_ih"))
        if units < old or layers != depth:
            return None
        grown: dict[str, Any] = {**stored, "gru": {}, "head": {"bias": head["bias"].clone()}}
        for name, value in gru.items():
            blocks = []
            for gate in range(GATES):
                part = value[gate * old : (gate + 1) * old]
                inner = name.startswith("weight_hh") or not name.endswith("_l0")
                wide = units if inner else value.shape[-1]
                shape = (units, wide) if value.dim() == 2 else (units,)
                block = torch.randn(shape) * (0.15 if value.dim() == 2 else 0.0)
                if value.dim() == 2 and inner:
                    block[:old, :] = 0.0
                    block[:old, :old] = part
                else:
                    block[:old] = part
                blocks.append(block)
            grown["gru"][name] = torch.cat(blocks)
        out = torch.randn(head["weight"].shape[0], units) * 0.01
        out[:, :old] = head["weight"]
        grown["head"]["weight"] = out
        return grown
    except Exception as exc:
        raise ValueError(f"GRU cannot be passed on: {exc}") from exc
    finally:
        pass


def Champion_Vary_Gru(torch: Any, values: dict[str, Any], step: float) -> dict[str, Any]:
    """Return a slightly changed copy of a GRU's values."""
    try:
        varied: dict[str, Any] = dict(values)  # what else it holds stays
        for part in ("gru", "head"):
            varied[part] = {}
            for name, value in values[part].items():
                hit = torch.rand_like(value) < CHANGED_SHARE
                size = value.abs().clamp(min=0.05)
                varied[part][name] = value + torch.randn_like(value) * step * size * hit
        return varied
    except Exception:
        raise
    finally:
        pass
