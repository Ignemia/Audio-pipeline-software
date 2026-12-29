"""Single values of the app that the webapp holds a second time must stay equal."""

from src.api.api_route_constants import ApiRouteConstants
from src.api.spectrum_stream_constants import SpectrumStreamConstants
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.gate import GateConstants
from src.visualizer.spectrum_constants import SpectrumConstants
from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_SCRIPT = """
const { GateUiConstants: gate } = await import('./src/constants/gateUiConstants.ts');
const polling = await import('./src/constants/pollingConstants.ts');
const { SettingsTransferConstants: transfer } = await import('./src/constants/settingsTransfer.ts');
const denoise = await import('./src/constants/denoiseConstants.ts');
process.stdout.write(JSON.stringify({
  gateHysteresisDb: gate.BASIC_HYSTERESIS_DB,
  calibrationMs: gate.CALIBRATION_SEC * 1000,
  spectrumRateHz: polling.SPECTRUM_RATE_HZ,
  spectrumFallDbPerS: polling.SPECTRUM_FALL_DB_PER_S,
  largestFileBytes: transfer.MAX_FILE_BYTES,
  presetToleranceDb: denoise.DENOISE_PRESET_MATCH_TOLERANCE_DB,
}));
"""


class TestWebappAppValuesParity:
    """A value changed on one side only would make the page show or do something else."""

    def test_copied_values_match_the_app(self) -> None:
        """The gate, spectrum, import and noise removal values are those of the app."""
        try:
            assert WebappModuleRunner.s_Evaluate(PAGE_SCRIPT) == {
                "gateHysteresisDb": GateConstants.BASIC_HYSTERESIS_DB,
                "calibrationMs": GateConstants.CAL_DEFAULT_MS,
                "spectrumRateHz": SpectrumStreamConstants.STREAM_RATE_HZ,
                "spectrumFallDbPerS": SpectrumConstants.FALL_DB_PER_S,
                "largestFileBytes": ApiRouteConstants.MAX_BODY_BYTES,
                "presetToleranceDb": DenoiseConstants.PRESET_MATCH_TOLERANCE_DB,
            }
        except Exception:
            raise
        finally:
            pass
