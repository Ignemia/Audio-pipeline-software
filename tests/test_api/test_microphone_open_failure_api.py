"""What the page is told when a microphone cannot be opened."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.support.api_harness import ApiHarness

OTHER_MIC_INDEX = 2
OPEN_ERROR = "Simulated mic open error for index {index}"


class TestMicrophoneOpenFailureApi:
    """The request fails with the reason, and the app stays as it was."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    def test_choosing_a_dead_microphone_keeps_the_working_one(self) -> None:
        """The engine goes back to the old microphone, and the choice is not saved."""
        try:
            h = self.m_harness
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            saved_before = h.m_request_json("GET", "/api/settings")[1]["data"]["settings"]
            h.m_stream_factory.m_fail_device_indices = {OTHER_MIC_INDEX}

            code, reply = h.m_request_json(
                "PUT", "/api/global", {"input_device_index": OTHER_MIC_INDEX}
            )

            assert code == 500
            assert OPEN_ERROR.format(index=OTHER_MIC_INDEX) in reply["message"]
            assert h.m_engine.m_is_running()
            assert h.m_engine.m_get_config().m_get_input_device_index() == h.MIC_INDEX
            stream = h.m_stream_factory.m_last_stream
            assert stream is not None and stream.m_is_active()
            assert h.m_request_json("GET", "/api/settings")[1]["data"]["settings"] == saved_before
        except Exception:
            raise
        finally:
            pass

    def test_monitor_goes_off_again_when_the_microphone_does_not_open(self) -> None:
        """The switch must not stay on over an engine that never started."""
        try:
            h = self.m_harness
            h.m_stream_factory.m_fail_device_indices = {h.MIC_INDEX}

            code, reply = h.m_request_json("POST", "/api/monitor", {"enabled": True})

            assert code == 500
            assert OPEN_ERROR.format(index=h.MIC_INDEX) in reply["message"]
            assert h.m_engine.m_get_config().m_is_monitor_enabled() is False
            assert h.m_engine.m_is_running() is False
        except Exception:
            raise
        finally:
            pass
