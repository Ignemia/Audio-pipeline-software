"""Speech Gate settings: factory defaults and DOM id."""

from src.config import DefaultSettingsFactory
from src.config.canvas_layout_constants import CanvasLayoutConstants
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants


class TestSpeechGateSettings:
    """Factory defaults and DOM naming (C9)."""

    def test_dom_id_and_position_and_factory_defaults(self) -> None:
        """speech_gate -> node-speech-gate, positioned, defaults equal the plan table."""
        try:
            M13PlanLoader.s_Require(SpeechGateTestConstants.MODULE_NODES, "SpeechGateNode")
            assert DefaultSettingsFactory.s_ToDomNodeId("speech_gate") == "node-speech-gate"
            assert "node-speech-gate" in CanvasLayoutConstants.DEFAULT_NODE_POSITIONS
            params = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["speech_gate"]
            assert (
                params[SpeechGateTestConstants.KEY_LOOKAHEAD]
                == SpeechGateTestConstants.DEFAULT_LOOKAHEAD_MS
            )
            assert (
                params[SpeechGateTestConstants.KEY_SINGING] is False
                and params[SpeechGateTestConstants.KEY_ON] == SpeechGateTestConstants.DEFAULT_ON
            )
        except Exception:
            raise
        finally:
            pass
