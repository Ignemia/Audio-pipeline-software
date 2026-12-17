"""GET /api/health additive 'vad' block: per-node model/fault flags and model presence."""

from pathlib import Path
from typing import Any, cast

from src.api import HealthController, VadHealthReporter
from src.audio import AudioEngineService
from tests.support.fake_voice_activity_source import FakeVoiceActivitySource
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TestM13HealthVadApi:
    """T-13001D-01 and T-13001D-02."""

    def test_health_vad_block_reports_missing_model(self, tmp_path: Path) -> None:
        """The block lists the speech gate node, any_fault false, model_present false."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, body = h.m_request_json("GET", "/api/health")
            assert code == 200
            data = body["data"]
            for key in ("name", "version", "uptime_sec", "engine_status"):
                assert key in data
            vad = data["vad"]
            assert vad["model_present"] is False
            assert vad["any_fault"] is False
            ids = [n["node_id"] for n in vad["nodes"]]
            assert "speech_gate" in ids
            for node in vad["nodes"]:
                assert set(node) == {"node_id", "backend", "model_loaded", "vad_fault"}
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_health_vad_block_reports_fault(self, tmp_path: Path) -> None:
        """A faulting source sets any_fault and its node entry vad_fault."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            src = FakeVoiceActivitySource("speech_gate")
            src.m_fault = True
            reporter = VadHealthReporter(lambda: [src], h.m_missing_model)
            engine: AudioEngineService = h.m_engine
            result = HealthController(engine, reporter).m_get_health({}, {})
            data = result.m_get_data()
            assert data is not None
            vad = cast(dict[str, Any], data["vad"])
            assert vad["any_fault"] is True
            assert vad["nodes"][0]["vad_fault"] is True
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_health_without_reporter_has_no_vad_block(self, tmp_path: Path) -> None:
        """Existing callers keep the original keys only (additive contract)."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            data = HealthController(h.m_engine).m_get_health({}, {}).m_get_data()
            assert data is not None and "vad" not in data
        except Exception:
            raise
        finally:
            h.m_shutdown()
