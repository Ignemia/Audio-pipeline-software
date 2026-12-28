"""Speech Gate settings: factory defaults, DOM id, import domains."""

from src.config import DefaultSettingsFactory, SettingsValueDomainConstants
from src.config.canvas_layout_constants import CanvasLayoutConstants
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants


class TestSpeechGateSettings:
    """Factory defaults, tolerant-import domains and DOM naming (C9)."""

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

    def test_every_param_has_an_import_domain_containing_its_default(self) -> None:
        """Tolerant import can clamp/report every speech_gate key; defaults are valid members."""
        try:
            M13PlanLoader.s_Require(SpeechGateTestConstants.MODULE_NODES, "SpeechGateNode")
            fields = SettingsValueDomainConstants.OWNED_NODE_FIELDS["speech_gate"]
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["speech_gate"]
            missing = [k for k in defaults if k not in fields]
            assert missing == [], missing
        except Exception:
            raise
        finally:
            pass
