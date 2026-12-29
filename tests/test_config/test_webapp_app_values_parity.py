"""Single values of the app that the webapp holds a second time must stay equal."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route_constants import ApiRouteConstants
from src.api.spectrum_stream_constants import SpectrumStreamConstants
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.audio.audio_engine_constants import AudioEngineConstants
from src.config import EnvironmentConstants, SettingsImportConstants
from src.dsp_core import DspBaseConstants, NodeFaultConstants
from src.dsp_graph import AuditionConstants
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.eq import EqConstants, EqPresetCatalog
from src.dsp_nodes.gate import GateConstants
from src.dsp_nodes.io_common import IoNodeConstants
from src.visualizer.spectrum_constants import SpectrumConstants
from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_SCRIPT = """
const { GateUiConstants: gate } = await import('./src/constants/gateUiConstants.ts');
const { IoUiConstants: io } = await import('./src/constants/ioUiConstants.ts');
const polling = await import('./src/constants/pollingConstants.ts');
const { SettingsTransferConstants: transfer } = await import('./src/constants/settingsTransfer.ts');
const denoise = await import('./src/constants/denoiseConstants.ts');
const audio = await import('./src/constants/audioConstants.ts');
const { LevelMeterUiConstants: meter } = await import('./src/constants/levelMeterUiConstants.ts');
const { MAX_SLOPE_DB_PER_OCT } = await import('./src/workstation/eqView.ts');
process.stdout.write(JSON.stringify({
  gateHysteresisDb: gate.BASIC_HYSTERESIS_DB,
  calibrationMs: gate.CALIBRATION_SEC * 1000,
  dcCutoffHz: io.DC_CUTOFF_HZ,
  spectrumRateHz: polling.SPECTRUM_RATE_HZ,
  spectrumFallDbPerS: polling.SPECTRUM_FALL_DB_PER_S,
  largestFileBytes: transfer.MAX_FILE_BYTES,
  presetToleranceDb: denoise.DENOISE_PRESET_MATCH_TOLERANCE_DB,
  appRateHz: audio.APP_SAMPLE_RATE,
  lowestRateHz: audio.MIN_SAMPLE_RATE,
  highestRateHz: audio.MAX_SAMPLE_RATE,
  noLevelDbfs: meter.NO_LEVEL_DBFS,
  lowestGateThreshDb: gate.MIN_THRESH_DB,
  steepestSlopeDbPerOct: MAX_SLOPE_DB_PER_OCT,
}));
"""
PAGE_WORDS_SCRIPT = """
const { DspHealthUiConstants: health } = await import('./src/constants/dspHealthUiConstants.ts');
const { SettingsTransferConstants: transfer } = await import('./src/constants/settingsTransfer.ts');
const spectrum = await import('./src/workstation/spectrumStream.ts');
const { STREAM_EVENT_NAME } = await import('./src/workstation/telemetryStreamClient.ts');
const { TEST_ENVIRONMENT_NAME } = await import('./src/constants/testEnvironment.ts');
const { MASTER_AUDITION_LABEL } = await import('./src/constants/auditionConstants.ts');
process.stdout.write(JSON.stringify({
  healthKeys: Object.fromEntries(
    Object.entries(health).filter(([name]) => name.includes('KEY')),
  ),
  refusal: transfer.REFUSAL_NEWER_SCHEMA,
  spectrumEvent: spectrum.SPECTRUM_EVENT_NAME,
  spectrumVersion: spectrum.SPECTRUM_PACKET_VERSION,
  telemetryEvent: STREAM_EVENT_NAME,
  testEnvironment: TEST_ENVIRONMENT_NAME,
  masterLabel: MASTER_AUDITION_LABEL,
}));
"""
PAGE_EQ_SCRIPT = """
const { EQ_SPACING_HZ } = await import('./src/constants/eqLimits.ts');
const { EXTREME_PRESET_ID } = await import('./src/constants/eqPresetConstants.ts');
process.stdout.write(JSON.stringify({ spacingHz: EQ_SPACING_HZ, extremeId: EXTREME_PRESET_ID }));
"""
SPACING_ROOM_HZ = 0.02  # the page keeps the points this little further apart, for its rounding


class TestWebappAppValuesParity:
    """A value changed on one side only would make the page show or do something else."""

    def test_copied_values_match_the_app(self) -> None:
        """The gate, DC blocker, spectrum, import and noise removal values are the app's."""
        try:
            assert WebappModuleRunner.s_Evaluate(PAGE_SCRIPT) == {
                "gateHysteresisDb": GateConstants.BASIC_HYSTERESIS_DB,
                "calibrationMs": GateConstants.CAL_DEFAULT_MS,
                "dcCutoffHz": IoNodeConstants.DC_CUTOFF_HZ,
                "spectrumRateHz": SpectrumStreamConstants.STREAM_RATE_HZ,
                "spectrumFallDbPerS": SpectrumConstants.FALL_DB_PER_S,
                "largestFileBytes": ApiRouteConstants.MAX_BODY_BYTES,
                "presetToleranceDb": DenoiseConstants.PRESET_MATCH_TOLERANCE_DB,
                "appRateHz": DspBaseConstants.DEFAULT_SAMPLE_RATE,
                "lowestRateHz": DspBaseConstants.MIN_SAMPLE_RATE,
                "highestRateHz": DspBaseConstants.MAX_SAMPLE_RATE,
                "noLevelDbfs": DspBaseConstants.SILENCE_DBFS,
                "lowestGateThreshDb": GateConstants.MIN_THRESH_DB,
                "steepestSlopeDbPerOct": EqConstants.MAX_SLOPE_DB_PER_OCT,
            }
        except Exception:
            raise
        finally:
            pass

    def test_copied_words_match_the_app(self) -> None:
        """The keys, events and names that the page looks for are those the app sends."""
        try:
            assert WebappModuleRunner.s_Evaluate(PAGE_WORDS_SCRIPT) == {
                "healthKeys": {
                    "HEALTH_KEY": ApiResponseKeys.DSP_HEALTH,
                    "ERRORS_KEY": ApiResponseKeys.DSP_ERRORS,
                    "KEY_DEGRADED": AudioEngineConstants.KEY_DEGRADED,
                    "KEY_CONSECUTIVE": AudioEngineConstants.KEY_CONSECUTIVE,
                    "KEY_BYPASSED_NODES": AudioEngineConstants.KEY_BYPASSED_NODES,
                    "KEY_FAILING_NODES": AudioEngineConstants.KEY_FAILING_NODES,
                    "KEY_FAULTED_NODES": AudioEngineConstants.KEY_FAULTED_NODES,
                    "KEY_ERROR_COUNT": ApiResponseKeys.COUNT,
                    "KEY_LAST_ERROR": NodeFaultConstants.KEY_LAST_ERROR,
                    "KEY_NODE_ID": NodeFaultConstants.KEY_NODE_ID,
                    "KEY_TOTAL_FAILURES": NodeFaultConstants.KEY_TOTAL,
                    "KEY_ACTIVE": NodeFaultConstants.KEY_ACTIVE,
                },
                "refusal": SettingsImportConstants.REFUSAL_NEWER_SCHEMA,
                "spectrumEvent": SpectrumStreamConstants.EVENT_NAME,
                "spectrumVersion": SpectrumStreamConstants.PACKET_VERSION,
                "telemetryEvent": TelemetryStreamConstants.EVENT_NAME,
                "testEnvironment": EnvironmentConstants.LABEL_IMPLEMENTED_ONLY,
                "masterLabel": AuditionConstants.LABEL_MASTER,
            }
            # The page reads the newest error of the engine under the same key as that of a node.
            assert ApiResponseKeys.LAST_ERROR == NodeFaultConstants.KEY_LAST_ERROR
        except Exception:
            raise
        finally:
            pass

    def test_equalizer_spacing_and_extreme_preset_match_the_app(self) -> None:
        """The page keeps the points just far enough apart and knows the preset it words anew."""
        try:
            page = WebappModuleRunner.s_Evaluate(PAGE_EQ_SCRIPT)
            room_hz = page["spacingHz"] - EqConstants.MIN_SPACING_HZ
            assert 0.0 < room_hz <= SPACING_ROOM_HZ
            assert EqPresetCatalog.s_Find(page["extremeId"]) is not None
        except Exception:
            raise
        finally:
            pass
