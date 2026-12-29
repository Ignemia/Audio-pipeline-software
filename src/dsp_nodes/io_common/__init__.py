"""Shared constants, parameter keys, telemetry names and presets of the I/O nodes."""

from src.dsp_nodes.io_common.enums import InputPresetId, OutputPresetId
from src.dsp_nodes.io_common.io_node_constants import IoNodeConstants
from src.dsp_nodes.io_common.io_node_param_keys import IoNodeParamKeys
from src.dsp_nodes.io_common.io_node_telemetry_keys import IoNodeTelemetryKeys
from src.dsp_nodes.io_common.io_preset_catalog import IoPresetCatalog

__all__ = [
    "InputPresetId",
    "OutputPresetId",
    "IoNodeConstants",
    "IoNodeParamKeys",
    "IoNodeTelemetryKeys",
    "IoPresetCatalog",
]
