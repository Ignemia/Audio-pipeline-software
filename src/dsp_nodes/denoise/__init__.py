"""AI denoise node package (M16).

Directly runnable for offline testing; the chosen model must be downloaded:
    py <path>/denoise/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_engine_factory import DenoiseEngineFactory
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_engine_planner import DenoiseEnginePlanner
from src.dsp_nodes.denoise.denoise_engine_qualifier import DenoiseEngineQualifier
from src.dsp_nodes.denoise.denoise_hardware_advisor import DenoiseHardwareAdvisor
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.denoise_node import DenoiseNode
from src.dsp_nodes.denoise.denoise_output_check import DenoiseOutputCheck
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_preset_catalog import DenoisePresetCatalog
from src.dsp_nodes.denoise.denoise_priority_controller import DenoisePriorityController
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.denoise_status_reporter import DenoiseStatusReporter
from src.dsp_nodes.denoise.denoise_stream_aligner import DenoiseStreamAligner
from src.dsp_nodes.denoise.denoise_telemetry_keys import DenoiseTelemetryKeys
from src.dsp_nodes.denoise.denoise_yardstick import DenoiseYardstick
from src.dsp_nodes.denoise.dpdf_net_engine import DpdfNetEngine
from src.dsp_nodes.denoise.enums import (
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseGpuPriority,
    DenoiseHealth,
    DenoisePresetId,
)
from src.dsp_nodes.denoise.fast_enhancer_engine import FastEnhancerEngine
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory
from src.dsp_nodes.denoise.i_denoise_engine_planner import IDenoiseEnginePlanner
from src.dsp_nodes.denoise.inworld_engine import InworldEngine
from src.dsp_nodes.denoise.mlx_inworld_engine import MlxInworldEngine
from src.dsp_nodes.denoise.paired_hop_engine import PairedHopEngine

__all__ = [
    "DenoiseConstants",
    "DenoiseEngine",
    "DenoiseEngineChoice",
    "DenoiseEngineFactory",
    "DenoiseEngineId",
    "DenoiseEngineLoader",
    "DenoiseEnginePlanner",
    "DenoiseEngineQualifier",
    "DenoiseFailPolicy",
    "DenoiseGpuPriority",
    "DenoiseHardwareAdvisor",
    "DenoiseHealth",
    "DenoiseInferenceWorker",
    "DenoiseModelMatrix",
    "DenoiseNode",
    "DenoiseOutputCheck",
    "DenoiseParamKeys",
    "DenoiseParameterConfig",
    "DenoisePresetCatalog",
    "DenoisePresetId",
    "DenoisePriorityController",
    "DenoiseSpeedCheck",
    "DenoiseStatusReporter",
    "DenoiseStreamAligner",
    "DenoiseTelemetryKeys",
    "DenoiseYardstick",
    "DpdfNetEngine",
    "FastEnhancerEngine",
    "IDenoiseEngineFactory",
    "IDenoiseEnginePlanner",
    "InworldEngine",
    "MlxInworldEngine",
    "PairedHopEngine",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(DenoiseNode, sys.argv[1:], DenoiseParamKeys))
