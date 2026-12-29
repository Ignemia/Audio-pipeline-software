"""GET /api/models/silero and POST /api/models/silero/download over HTTP (T-13001D-03)."""

import time
from pathlib import Path

import pytest

from tests.support.api_harness import ApiHarness

ROUTE_STATUS = "/api/models/silero"
ROUTE_DOWNLOAD = "/api/models/silero/download"


class TestModelApi:
    """Status keys, explicit single-flight download and 409 while running."""

    def test_status_reports_present_sha_and_size(self, tmp_path: Path) -> None:
        """Initially absent and idle; the documented keys are present."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, body = h.m_request_json("GET", ROUTE_STATUS)
            assert code == 200
            data = body["data"]
            for key in ("state", "present", "sha256_ok", "size_bytes", "error", "path"):
                assert key in data
            assert data["state"] == "idle" and data["present"] is False
            assert data["size_bytes"] == 0
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_download_is_explicit_single_flight_and_updates_status(self, tmp_path: Path) -> None:
        """POST starts the worker; a second POST while running is 409; status ends DONE."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            h.m_model_gate.clear()
            code, _ = h.m_request_json("POST", ROUTE_DOWNLOAD)
            assert code == 200
            code2, body2 = h.m_request_json("POST", ROUTE_DOWNLOAD)
            assert code2 == 409 and "already running" in body2["message"].lower()
            assert h.m_request_json("GET", ROUTE_STATUS)[1]["data"]["state"] == "running"
            h.m_model_gate.set()
            end = time.monotonic() + ApiHarness.MODEL_GATE_TIMEOUT_S
            state = "running"
            while state == "running" and time.monotonic() < end:
                time.sleep(0.02)
                state = h.m_request_json("GET", ROUTE_STATUS)[1]["data"]["state"]
            data = h.m_request_json("GET", ROUTE_STATUS)[1]["data"]
            assert state == "done" and data["present"] is True
            assert data["size_bytes"] == len(b"fake-model") and data["sha256_ok"] is False
        except Exception:
            raise
        finally:
            h.m_model_gate.set()
            h.m_shutdown()

    def test_a_held_download_never_ends_by_itself_as_done(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A gate that nobody opens is an error that names it, not a finished download."""
        h: ApiHarness | None = None
        try:
            monkeypatch.setattr(ApiHarness, "MODEL_GATE_TIMEOUT_S", 0.01)
            h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
            h.m_model_gate.clear()
            fetched = h.m_fake_fetch(tmp_path / "model")
            assert fetched.m_is_err() and "m_model_gate" in fetched.m_get_message()
            assert not (tmp_path / "model").exists()
        except Exception:
            raise
        finally:
            if h is not None:
                h.m_model_gate.set()
                h.m_shutdown()
