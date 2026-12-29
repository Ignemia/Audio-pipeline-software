"""Where nodes sit on the pipeline canvas."""

from typing import ClassVar

from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import NodeIds


class CanvasLayoutConstants:
    """The card grid, the default places, and what older settings files used."""

    CARD_WIDTH: float = 240.0
    CARD_HEIGHT: float = 150.0
    # Four cards in a row; every second row runs back, so the wires stay short.
    GRID_PLACES: tuple[tuple[float, float], ...] = (
        (57.0, 40.0),
        (340.0, 40.0),
        (623.0, 40.0),
        (906.0, 40.0),
        (906.0, 234.0),
        (623.0, 234.0),
        (340.0, 234.0),
        (57.0, 234.0),
        (57.0, 428.0),
        (340.0, 428.0),
        (623.0, 428.0),
        (906.0, 428.0),
    )
    DEFAULT_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        NodeIds.INPUT: GRID_PLACES[0],
        NodeIds.GATE: GRID_PLACES[1],
        NodeIds.AEC: GRID_PLACES[2],
        NodeIds.HPF: GRID_PLACES[3],
        NodeIds.SPEECH_GATE: GRID_PLACES[4],
        NodeIds.DENOISE: GRID_PLACES[5],
        NodeIds.EQ: GRID_PLACES[6],
        NodeIds.LIMITER: GRID_PLACES[7],
        NodeIds.COMP: GRID_PLACES[8],
        NodeIds.OUTPUT: GRID_PLACES[9],
        NodeIds.ANC_INPUT: GRID_PLACES[10],
        NodeIds.ANC_FILTER: GRID_PLACES[11],
    }

    # Before settings schema 9 the cards were 190 px wide and stood closer together.
    LEGACY_GATE_PLACE: tuple[float, float] = (300.0, 70.0)
    LEGACY_AEC_PLACE: tuple[float, float] = (520.0, 70.0)
    LEGACY_ORIGIN: tuple[float, float] = (40.0, 70.0)
    LEGACY_STEP: tuple[float, float] = (230.0, 165.0)
    # One column: from the first to the second card. One row: from the first to the fifth.
    GRID_STEP: tuple[float, float] = (
        GRID_PLACES[1][0] - GRID_PLACES[0][0],
        GRID_PLACES[4][1] - GRID_PLACES[0][1],
    )
    # The default window; a layout that needs more width is arranged anew.
    FULL_WIDTH: float = float(SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH)
    # Spread places keep one decimal, as every upgrade before did; saved files rely on it.
    SPREAD_ROUND_DIGITS: int = 1
