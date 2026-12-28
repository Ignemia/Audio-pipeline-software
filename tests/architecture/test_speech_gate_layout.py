"""Structural rule for the M13 contracts in dsp_core: they import nothing from dsp_nodes."""

from pathlib import Path

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

ROOT = Path(__file__).resolve().parents[2]


class TestSpeechGateLayout:
    """Place and dependency direction of the speech gate contracts."""

    def test_core_contracts_exist_in_dsp_core_without_node_imports(self) -> None:
        """Contracts live in dsp_core and import nothing from dsp_nodes (dependency inversion)."""
        try:
            M13PlanLoader.s_Require(K.MODULE_CORE, "IVoiceActivitySource")
            for name in ("i_voice_activity_source", "i_async_worker_node", "voice_activity_event"):
                f = ROOT / "src" / "dsp_core" / name / f"{name}.py"
                assert f.is_file(), f
                assert "dsp_nodes" not in f.read_text(encoding="utf-8")
        except Exception:
            raise
        finally:
            pass
