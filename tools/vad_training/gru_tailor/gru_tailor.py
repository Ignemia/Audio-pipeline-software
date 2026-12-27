"""Cuts GRUs, adds layers that only hand on, and joins GRUs of any shape."""

from typing import Any

import numpy as np

from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_converter.utils import GATES, Gru_Influence
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.network_shape import NetworkShape


class GruTailor:
    """So networks of different sizes can work side by side as one GRU."""

    PASS: float = 0.125  # units that hand a band on use the straight part of tanh

    @staticmethod
    def s_Cut(torch: Any, values: dict[str, Any], most: int, sound: Any) -> dict[str, Any]:
        """Return the GRU with at most so many units per layer: those that matter most on sound."""
        try:
            if max(GruStack.s_Widths(values)) <= most:
                return values
            with torch.no_grad():
                said = GruStack.s_Open(torch, values, sound.device).m_layers(sound)
            moved = [layer.float().std(dim=(0, 1)).cpu().numpy() for layer in said]
            gru, before = {}, None
            for place, influence in enumerate(Gru_Influence(values, moved)):
                kept = torch.from_numpy(np.sort(np.argsort(-influence)[:most]).copy())
                rows = torch.cat([kept + gate * len(influence) for gate in range(GATES)])
                for part in GruStack.PARTS:
                    value = values["gru"][f"{part}_l{place}"]
                    value = value[rows.to(value.device)]
                    columns = kept if part == "weight_hh" else before
                    if value.dim() == 2 and columns is not None:
                        value = value[:, columns.to(value.device)]
                    gru[f"{part}_l{place}"] = value
                before = kept
            weight = values["head"]["weight"]
            head = {"weight": weight[:, before.to(weight.device)] if before is not None else weight,
                    "bias": values["head"]["bias"]}
            return {**values, "gru": gru, "head": head}
        except Exception as exc:
            raise ValueError(f"GRU cannot be cut: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Deepen(torch: Any, values: dict[str, Any], layers: int) -> dict[str, Any]:
        """Return the GRU with new first layers that hand the bands on, so it has so many layers."""
        try:
            old = len(GruStack.s_Widths(values))
            more = layers - old
            if more <= 0:
                return values
            bands, example = NetworkShape.s_Inputs(), values["head"]["weight"]
            gru: dict[str, Any] = {}
            for place in range(more):
                inward = torch.zeros(GATES, bands, bands)
                inward[2] = torch.eye(bands) * (GruTailor.PASS if place == 0 else 1.0)
                hold = torch.zeros(GATES, bands)
                hold[1] = -GruConverter.SHUT
                fresh = (inward, torch.zeros(GATES, bands, bands), hold, torch.zeros(GATES, bands))
                for part, value in zip(GruStack.PARTS, fresh, strict=True):
                    gru[f"{part}_l{place}"] = value.flatten(0, 1).to(example)
            for place in range(old):
                for part in GruStack.PARTS:
                    value = values["gru"][f"{part}_l{place}"]
                    if place == 0 and part == "weight_ih":
                        value = value / GruTailor.PASS
                    gru[f"{part}_l{place + more}"] = value
            return {**values, "gru": gru, "head": values["head"]}
        except Exception as exc:
            raise ValueError(f"GRU cannot get more layers: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Join(
        torch: Any, parts: list[dict[str, Any]], shares: tuple[float, ...], widest: int, sound: Any
    ) -> dict[str, Any]:
        """Return one GRU in which all parts work side by side, each cut so that they fit.

        shares: how much each one says. A small network leaves its room to the others.
        """
        try:
            layers = max(len(GruStack.s_Widths(part)) for part in parts)
            deep = [GruTailor.s_Deepen(torch, part, layers) for part in parts]
            room, cut = widest, dict(enumerate(deep))
            for done, place in enumerate(
                sorted(cut, key=lambda key: max(GruStack.s_Widths(deep[key])))
            ):
                cut[place] = GruTailor.s_Cut(torch, deep[place], room // (len(deep) - done), sound)
                room -= max(GruStack.s_Widths(cut[place]))
            weights = np.repeat(np.array(shares, dtype=np.float32)[:, None],
                                parts[0]["head"]["weight"].shape[0], axis=1)
            return GruConverter.s_Beside(torch, [cut[place] for place in range(len(cut))], weights)
        except Exception as exc:
            raise ValueError(f"GRUs cannot be joined: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Mean(first: dict[str, Any], second: dict[str, Any], share: float) -> dict[str, Any]:
        """Return the average of two GRUs of the same shape; share is the weight of the second."""
        try:
            mean: dict[str, Any] = {**first, **second}  # what else they hold stays
            for part in ("gru", "head"):
                mean[part] = {name: (1.0 - share) * value + share * second[part][name]
                              for name, value in first[part].items()}
            return mean
        except KeyError as exc:
            raise ValueError(f"GRUs of different shapes have no average: {exc}") from exc
        finally:
            pass
