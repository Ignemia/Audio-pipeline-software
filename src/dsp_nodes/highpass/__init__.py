"""Butterworth / variable-Q high-pass filter node package (Milestone 10).

Directly runnable for offline testing:
    py <path>/highpass/__init__.py -i in.wav -o out.wav -p settings.json
"""

import sys
from pathlib import Path

# Direct execution cannot import src.* yet: put the repo root (folder holding pyproject.toml) on
# sys.path first.
if __name__ == "__main__":
    sys.path.insert(
        0,
        str(
            next(
                folder
                for folder in Path(__file__).resolve().parents
                if (folder / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.highpass.enums import HpfPresetId, HpfSlopeOrder
from src.dsp_nodes.highpass.high_pass_filter_node import HighPassFilterNode
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.highpass.hpf_param_keys import HpfParamKeys
from src.dsp_nodes.highpass.hpf_parameter_config import HpfParameterConfig
from src.dsp_nodes.highpass.hpf_preset_catalog import HpfPresetCatalog
from src.dsp_nodes.highpass.hpf_telemetry_keys import HpfTelemetryKeys

__all__ = [
    "HpfSlopeOrder",
    "HpfPresetId",
    "HpfConstants",
    "HpfParamKeys",
    "HpfTelemetryKeys",
    "HpfPresetCatalog",
    "HpfParameterConfig",
    "HighPassFilterNode",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(HighPassFilterNode, sys.argv[1:], HpfParamKeys))
