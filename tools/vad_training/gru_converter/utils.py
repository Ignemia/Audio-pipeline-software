"""How a GRU's stored values are read and what its units do, scoped to GruConverter."""

from typing import Any

import numpy as np

GATES: int = 3  # PyTorch's order: reset, hold (it says update), new value


def Gru_Parts(stored: dict[str, Any]) -> list[tuple[np.ndarray, ...]]:
    """Return per layer: weights from the layer before, from itself, and the two biases.

    Each has a first axis for reset, hold and new value.
    """
    try:
        gru, layers = stored["gru"], []
        for layer in range(sum(1 for name in gru if name.startswith("weight_ih"))):
            parts = []
            for name in ("weight_ih", "weight_hh", "bias_ih", "bias_hh"):
                whole = gru[f"{name}_l{layer}"].detach().cpu().numpy().astype(np.float64)
                parts.append(np.stack(np.split(whole, GATES)))
            layers.append(tuple(parts))
        return layers
    except Exception as exc:
        raise ValueError(f"GRU cannot be read: {exc}") from exc
    finally:
        pass


def Gru_Watch(stored: dict[str, Any], sound: np.ndarray) -> list[tuple[np.ndarray, ...]]:
    """Return per layer: mean opening of each reset gate, how much each unit moves, its values.

    sound is (scenes, hops, bands), standardised as the GRU expects it.
    """
    try:
        found, heard = [], sound.astype(np.float64)
        for inward, own, bias_in, bias_own in Gru_Parts(stored):
            state = np.zeros((heard.shape[0], own.shape[1]))
            opened, values = np.zeros(own.shape[1]), []
            for hop in range(heard.shape[1]):
                past = np.einsum("gij,sj->gsi", own, state) + bias_own[:, None]
                now = np.einsum("gij,sj->gsi", inward, heard[:, hop]) + bias_in[:, None]
                reset, hold = 1.0 / (1.0 + np.exp(-(now[:2] + past[:2])))
                state = hold * state + (1.0 - hold) * np.tanh(now[2] + reset * past[2])
                opened += reset.mean(axis=0) / heard.shape[1]
                values.append(state)
            heard = np.stack(values, axis=1)
            found.append((opened, heard.std(axis=(0, 1)), heard))
        return found
    except Exception as exc:
        raise ValueError(f"GRU cannot be watched: {exc}") from exc
    finally:
        pass


def Gru_Relu(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return slope and height of the line closest to max(value, 0), for every column."""
    try:
        heard = values.reshape(-1, values.shape[-1])
        kept = np.maximum(heard, 0.0)
        away = heard - heard.mean(axis=0)
        spread = np.square(away).mean(axis=0)
        slope = (away * kept).mean(axis=0) / np.maximum(spread, 1e-9)
        return slope, kept.mean(axis=0) - slope * heard.mean(axis=0)
    except Exception as exc:
        raise ValueError(f"no line: {exc}") from exc
    finally:
        pass


def Gru_Influence(stored: dict[str, Any], moved: list[np.ndarray]) -> list[np.ndarray]:
    """Return per layer how much each unit matters: its movement times what listens to it."""
    try:
        layers = Gru_Parts(stored)
        heard = np.abs(stored["head"]["weight"].detach().cpu().numpy())
        traits = int(stored.get("traits") or 0)
        head = (heard[1 : 1 + traits] if traits else heard).sum(axis=0)  # the rest is unused
        found = []
        for place, (_, own, _, _) in enumerate(layers):
            onward = np.abs(own).sum(axis=(0, 1)) - np.abs(np.einsum("gii->gi", own)).sum(axis=0)
            last = place == len(layers) - 1
            onward += head if last else np.abs(layers[place + 1][0]).sum(axis=(0, 1))
            found.append(moved[place] * onward)
        return found
    except Exception as exc:
        raise ValueError(f"units cannot be compared: {exc}") from exc
    finally:
        pass
