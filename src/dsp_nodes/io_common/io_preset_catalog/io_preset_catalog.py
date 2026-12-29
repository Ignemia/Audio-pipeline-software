"""Pre-defined presets matching UI preset chips for Mic Input and Virtual Output."""

from typing import ClassVar

from src.dsp_nodes.io_common.enums import InputPresetId, OutputPresetId
from src.dsp_nodes.io_common.io_node_param_keys import IoNodeParamKeys


class IoPresetCatalog:
    """Pre-defined presets matching UI preset chips for Mic Input and Virtual Output."""

    INPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        InputPresetId.CLOSE.value: {
            IoNodeParamKeys.TRIM: 0.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
        },
        InputPresetId.FAR.value: {
            IoNodeParamKeys.TRIM: 5.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
        },
    }
    OUTPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        OutputPresetId.STANDARD.value: {IoNodeParamKeys.GAIN: 0.0, IoNodeParamKeys.OUTPUT_CAP: 0.0},
        OutputPresetId.BOOST.value: {IoNodeParamKeys.GAIN: 2.0, IoNodeParamKeys.OUTPUT_CAP: -0.5},
    }

