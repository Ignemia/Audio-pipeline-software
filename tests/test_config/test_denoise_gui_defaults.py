"""The webapp's denoise defaults, ranges and presets must equal the backend's (M16)."""

import re
from pathlib import Path

from src.dsp_inference import InferenceDevice, InferenceDeviceKey
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseGpuPriority,
    DenoiseHealth,
    DenoiseModelMatrix,
    DenoiseParameterConfig,
    DenoiseParamKeys,
    DenoisePresetCatalog,
)
from tests.support.webapp_module_runner import WebappModuleRunner

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"
MODEL_TABLE_SCRIPT = """
const page = await import('./src/constants/denoiseConstants.ts');
process.stdout.write(JSON.stringify({
  models: page.DENOISE_MODELS,
  engines: page.DENOISE_ENGINES.map((item) => item.value),
  demanding: page.DENOISE_DEMANDING,
  processor: page.DENOISE_PROCESSOR_MODELS,
}));
"""


class TestDenoiseGuiDefaults:
    """Static comparison of the TypeScript sources with the Python constants."""

    def test_gui_copies_of_backend_codes_match(self) -> None:
        """Processor models, engine names and the code unions equal the Python definitions."""
        try:
            page = WebappModuleRunner.s_Evaluate(MODEL_TABLE_SCRIPT)
            assert tuple(page["processor"]) == tuple(
                item.value for item in DenoiseModelMatrix.PROCESSOR_MODELS
            )

            names = {key: model["name"] for key, model in page["models"].items()}
            assert names.pop(DenoiseEngineId.AUTO.value)
            assert names == DenoiseConstants.ENGINE_NAMES

            api = (SOURCE / "workstation" / "denoiseApi.ts").read_text(encoding="utf-8")
            for name, enum in (
                ("DeviceKind", InferenceDevice),
                ("InferenceDeviceKey", InferenceDeviceKey),
                ("DenoiseFailPolicy", DenoiseFailPolicy),
                ("DenoiseGpuPriority", DenoiseGpuPriority),
                ("DenoiseEngineId", DenoiseEngineId),
                ("DenoiseHealth", DenoiseHealth),
            ):
                union = re.search(rf"type {name} = ([^;]+);", api)
                assert union is not None, name
                listed = set(re.findall(r"'(\w+)'", union.group(1)))
                assert listed == {member.value for member in enum}, name
        except Exception:
            raise
        finally:
            pass

    def test_gui_and_backend_defaults_match(self) -> None:
        """Ranges, presets, engines, default parameters and no legacy engine names."""
        try:
            constants = (SOURCE / "constants" / "denoiseConstants.ts").read_text(encoding="utf-8")
            for name, value in (
                ("DENOISE_LIMIT_MIN_DB", DenoiseConstants.MIN_LIMIT_DB),
                ("DENOISE_LIMIT_MAX_DB", DenoiseConstants.MAX_LIMIT_DB),
                ("DENOISE_STABILITY_MAX_MS", DenoiseConstants.MAX_STABILITY_MS),
            ):
                found = re.search(rf"{name} = (\d+);", constants)
                assert found is not None and float(found.group(1)) == value, name
            presets = dict(re.findall(r"id: '(\w+)', label: '\w+', limit: (\d+)", constants))
            assert {key: float(value) for key, value in presets.items()} == {
                key: values[DenoiseParamKeys.LIMIT]
                for key, values in DenoisePresetCatalog.PRESETS.items()
            }
            page = WebappModuleRunner.s_Evaluate(MODEL_TABLE_SCRIPT)
            assert tuple(page["engines"]) == DenoiseParameterConfig.USER_ENGINES

            assert f"DENOISE_DEFAULT_LIMIT_DB = {DenoiseConstants.DEFAULT_LIMIT_DB:g};" in constants
            fallback = DenoiseModelMatrix.PROCESSOR_MODELS[0].value
            assert f"DENOISE_FALLBACK_ENGINE = '{fallback}';" in constants

            assert tuple(page["demanding"]) == DenoiseConstants.DEMANDING_ENGINES

            defaults = (SOURCE / "constants" / "pipelineDefaults.ts").read_text(encoding="utf-8")
            block = defaults[defaults.index("    denoise: {") :]
            block = block[: block.index("\n    },")]
            expected = DenoiseParameterConfig().m_get_defaults()
            for key, value in expected.items():
                text = str(value).lower() if isinstance(value, bool) else value
                if isinstance(value, float):
                    text = f"{value:g}"
                shown = f"'{text}'" if isinstance(value, str) else str(text)
                assert f"{key}: {shown}" in block, key

            presets_ts = (SOURCE / "constants" / "nodePresets.ts").read_text(encoding="utf-8")
            for ts_file in (presets_ts, defaults):
                assert "RNNoise" not in ts_file and "DeepFilterNet" not in ts_file
        except Exception:
            raise
        finally:
            pass
