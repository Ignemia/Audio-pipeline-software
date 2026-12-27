"""Where the trait neurons of a set of trainable networks are."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons


def Trait_Places(
    torch: Any, genomes: list[Any], slots: list[dict[int, int]], inputs: int, row_of: Any,
    device: Any,
) -> tuple[Any, Any, list[tuple[tuple[Any, ...], float]]]:
    """Return which networks have trait neurons, their slots, and their links to the gate.

    row_of gives the row of a slot in the weights. The slots are None when no network has trait
    neurons. The links are grouped by the sign that their weights have to keep.
    """
    try:
        rows = np.zeros((len(genomes), len(AnswerNeurons.KEYS)), dtype=np.int64)
        has = np.zeros(len(genomes), dtype=np.float32)
        signs: dict[float, list[tuple[int, int, int]]] = {1.0: [], -1.0: []}
        for index, genome in enumerate(genomes):
            keys, known = getattr(genome, "answers", ()), slots[index]
            if not keys or any(key not in known for key in keys):
                continue
            at = [known[key] for key in keys]
            rows[index] = at + at[:1] * (rows.shape[1] - len(at))  # noise: two
            has[index], gate = 1.0, row_of(known[N.OPEN])
            for place, key in enumerate(keys):
                if (key, N.OPEN) in genome.connections:
                    signs[1.0 if place == 0 else -1.0].append((index, gate, inputs + known[key]))
        links = [(tuple(torch.tensor(part, device=device) for part in zip(*found, strict=True)),
                  sign) for sign, found in signs.items() if found]
        picked = torch.from_numpy(rows).to(device) if has.any() else None
        return torch.from_numpy(has).to(device), picked, links
    except (KeyError, IndexError, RuntimeError) as exc:
        raise ValueError(f"the trait neurons cannot be placed: {exc}") from exc
    finally:
        pass
