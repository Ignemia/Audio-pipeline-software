"""Visual equalizer node package (Milestone 14).

Directly runnable for offline testing:
    py <path>/eq/__init__.py -i in.wav -o out.wav -p settings.json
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
                parent
                for parent in Path(__file__).resolve().parents
                if (parent / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.eq.eq_band_layout import EqBandLayout
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_filter_bank import EqFilterBank
from src.dsp_nodes.eq.eq_node import EqNode
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_parameter_config import EqParameterConfig
from src.dsp_nodes.eq.eq_parameter_rules import EqParameterRules
from src.dsp_nodes.eq.eq_preset_catalog import EqPresetCatalog
from src.dsp_nodes.eq.eq_removal_designer import EqRemovalDesigner
from src.dsp_nodes.eq.eq_response_reporter import EqResponseReporter
from src.dsp_nodes.eq.eq_settings import EqSettings
from src.dsp_nodes.eq.eq_telemetry_keys import EqTelemetryKeys
from src.dsp_nodes.eq.eq_voice_preset import EqVoicePreset, VoicePitch

__all__ = [
    "EqConstants",
    "EqParamKeys",
    "EqTelemetryKeys",
    "EqSettings",
    "EqDesign",
    "EqParameterConfig",
    "EqParameterRules",
    "EqBandLayout",
    "EqDesigner",
    "EqRemovalDesigner",
    "EqResponseReporter",
    "EqDesignSlot",
    "EqDesignWorker",
    "EqFilterBank",
    "EqPresetCatalog",
    "EqVoicePreset",
    "VoicePitch",
    "EqNode",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(EqNode, sys.argv[1:], EqParamKeys))
