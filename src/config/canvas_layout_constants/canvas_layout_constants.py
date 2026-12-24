"""Where nodes sit on the pipeline canvas."""

from typing import ClassVar


class CanvasLayoutConstants:
    """Places of the default chain and of the chains a usage profile builds."""

    DEFAULT_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-gate": (300.0, 70.0),
        "node-aec": (520.0, 70.0),
        "node-hpf": (745.0, 70.0),
        "node-speech-gate": (975.0, 70.0),
        "node-denoise": (975.0, 235.0),
        "node-limiter": (745.0, 235.0),
        "node-comp": (520.0, 235.0),
        "node-output": (300.0, 235.0),
        "node-anc-input": (40.0, 390.0),
        "node-anc-filter": (260.0, 390.0),
        "node-eq": (860.0, 390.0),
    }

    # Profile chains: places in signal order, then a row for the nodes left over.
    CHAIN_PLACES: tuple[tuple[float, float], ...] = (
        (40.0, 70.0),
        (270.0, 70.0),
        (500.0, 70.0),
        (730.0, 70.0),
        (960.0, 70.0),
        (960.0, 235.0),
        (730.0, 235.0),
        (500.0, 235.0),
    )
    OTHER_PLACES_X: float = 40.0
    OTHER_PLACES_Y: float = 400.0
    OTHER_PLACES_STEP: float = 200.0
