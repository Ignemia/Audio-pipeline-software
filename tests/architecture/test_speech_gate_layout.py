"""Structural rule for the M13 contracts: they live in dsp_core."""

from pathlib import Path

from src.dsp_core import IVoiceActivitySource

ROOT = Path(__file__).resolve().parents[2]


class TestSpeechGateLayout:
    """Place and dependency direction of the speech gate contracts."""

    def test_core_contracts_exist_in_dsp_core(self) -> None:
        """Contracts live in dsp_core; test_dependencies.py forbids their imports of nodes."""
        try:
            assert IVoiceActivitySource.__module__.startswith("src.dsp_core.")
            for name in ("i_voice_activity_source", "i_async_worker_node", "voice_activity_event"):
                f = ROOT / "src" / "dsp_core" / name / f"{name}.py"
                assert f.is_file(), f
        except Exception:
            raise
        finally:
            pass
