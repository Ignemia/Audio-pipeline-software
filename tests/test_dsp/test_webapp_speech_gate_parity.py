"""The speech gate dialog works out thresholds and limits that must be those of the node."""

from src.dsp_nodes.speech_gate import (
    SpeechGateConstants,
    SpeechGateParameterConfig,
    SpeechGateParamKeys,
)
from tests.support.webapp_module_runner import WebappModuleRunner

SENSITIVITIES = (0.0, 10.0, 33.0, 50.0, 87.0, 100.0)
PAGE_ROUNDING = 0.0005 + 1e-9  # the page keeps three decimals
PAGE_SCRIPT = """
const page = await import('./src/workstation/speechGateParams.ts');
const ui = await import('./src/constants/speechGateUiConstants.ts');
process.stdout.write(JSON.stringify({
  thresholds: __SENSITIVITIES__.map((value) => page.sensitivityThresholds(value)),
  lookahead: [page.LOOKAHEAD_MIN_MS, page.LOOKAHEAD_MAX_MS, page.LOOKAHEAD_DEFAULT_MS],
  onsetMax: page.ONSET_MAX_MS,
  closeLimit: page.closeThresholdLimit(0.5),
  levelHysteresis: ui.SpeechGateUiConstants.LEVEL_HYSTERESIS_DB,
}));
"""


class TestWebappSpeechGateParity:
    """A formula changed on one side would move the gate by another amount than the dialog shows."""

    def test_thresholds_and_limits_match_the_node(self) -> None:
        """One sensitivity gives the same two probabilities, and the sliders the same limits."""
        try:
            script = PAGE_SCRIPT.replace("__SENSITIVITIES__", str(list(SENSITIVITIES)))
            page = WebappModuleRunner.s_Evaluate(script)
            for sensitivity, shown in zip(SENSITIVITIES, page["thresholds"], strict=True):
                params: dict[str, object] = {}
                assert SpeechGateParameterConfig().m_apply_sensitivity(sensitivity, params)
                for key, name in (
                    (SpeechGateParamKeys.ON_THRESH, "onThresh"),
                    (SpeechGateParamKeys.OFF_THRESH, "offThresh"),
                ):
                    value = params[key]
                    assert isinstance(value, float)
                    assert abs(shown[name] - value) <= PAGE_ROUNDING, (sensitivity, name)
            assert page["lookahead"] == [
                SpeechGateConstants.MIN_LOOKAHEAD_MS,
                SpeechGateConstants.MAX_LOOKAHEAD_MS,
                SpeechGateConstants.DEFAULT_LOOKAHEAD_MS,
            ]
            assert page["onsetMax"] == SpeechGateConstants.MAX_ONSET_MS
            assert abs(page["closeLimit"] - (0.5 - SpeechGateConstants.THRESH_GAP_MIN)) < 1e-9
            assert page["levelHysteresis"] == SpeechGateConstants.LEVEL_HYSTERESIS_DB
        except Exception:
            raise
        finally:
            pass
