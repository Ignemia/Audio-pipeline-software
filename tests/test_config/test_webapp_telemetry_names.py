"""Every telemetry name the webapp reads must be one the node reports."""

from src.dsp_nodes.aec import AecTelemetryKeys
from src.dsp_nodes.compressor import CompressorTelemetryKeys
from src.dsp_nodes.gate import GateTelemetryKeys
from src.dsp_nodes.gate.enums import CalibrationOutcome
from src.dsp_nodes.io_common import IoNodeTelemetryKeys
from src.dsp_nodes.limiter import LimiterTelemetryKeys
from src.dsp_nodes.speech_gate import SpeechGateTelemetryKeys
from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_NAMES_SCRIPT = """
const ui = {
  ...await import('./src/constants/aecUiConstants.ts'),
  ...await import('./src/constants/compressorUiConstants.ts'),
  ...await import('./src/constants/limiterUiConstants.ts'),
};
const keys = await import('./src/constants/telemetryKeys.ts');
const marked = (type) => Object.entries(type)
  .filter(([name]) => name.startsWith('TELEM_')).map(([, value]) => value);
process.stdout.write(JSON.stringify({
  aec: marked(ui.AecUiConstants),
  comp: marked(ui.CompressorUiConstants),
  limiter: marked(ui.LimiterUiConstants),
  gate: Object.values(keys.GATE_TELEMETRY),
  speech_gate: Object.values(keys.SPEECH_GATE_TELEMETRY),
  io: Object.values(keys.IO_TELEMETRY),
}));
"""


CALIBRATION_SCRIPT = """
const page = await import('./src/constants/gateUiConstants.ts');
process.stdout.write(JSON.stringify([
  page.CALIBRATION_RUNNING, page.CALIBRATION_DONE, ...Object.keys(page.CALIBRATION_FAILURES),
]));
"""


class TestWebappTelemetryNames:
    """A value renamed on one side would silently show as dashes."""

    def test_page_names_are_reported_by_the_nodes(self) -> None:
        """Each list of the page is a part of the node's telemetry keys."""
        try:
            page = WebappModuleRunner.s_Evaluate(PAGE_NAMES_SCRIPT)
            reported = {
                "aec": AecTelemetryKeys,
                "comp": CompressorTelemetryKeys,
                "limiter": LimiterTelemetryKeys,
                "gate": GateTelemetryKeys,
                "speech_gate": SpeechGateTelemetryKeys,
                "io": IoNodeTelemetryKeys,
            }
            assert set(page) == set(reported)
            for node, keys in reported.items():
                known = {value for name, value in vars(keys).items() if name.isupper()}
                assert page[node] and set(page[node]) <= known, node
        except Exception:
            raise
        finally:
            pass

    def test_page_knows_every_end_of_a_calibration(self) -> None:
        """An outcome the page does not know would be shown as an unfinished measurement."""
        try:
            known = WebappModuleRunner.s_Evaluate(CALIBRATION_SCRIPT)
            assert known == [outcome.value for outcome in CalibrationOutcome]
        except Exception:
            raise
        finally:
            pass
