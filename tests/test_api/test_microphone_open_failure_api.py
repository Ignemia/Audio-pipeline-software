"""What the page is told when a microphone or a recording cannot be started."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.audio import RecorderConstants
from tests.support.api_harness import ApiHarness

OTHER_MIC_INDEX = 2
REFUSED = 400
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

    @pytest.mark.parametrize("running", [True, False])
    @pytest.mark.parametrize(
        "choice", [{"mic": "Unplugged Mic", "buffer": 512}, {"input_device_index": 99}]
    )
    def test_choosing_an_unknown_microphone_is_refused(
        self, running: bool, choice: dict[str, object]
    ) -> None:
        """Nothing is changed or saved: the saved name must fit the microphone that is open."""
        try:
            h = self.m_harness
            assert h.m_request_json("POST", "/api/monitor", {"enabled": running})[0] == 200
            config = h.m_engine.m_get_config()
            saved_before = h.m_request_json("GET", "/api/settings")[1]["data"]["settings"]

            code, reply = h.m_request_json("PUT", "/api/global", choice)

            assert code == 404 and str(next(iter(choice.values()))) in reply["message"]
            assert h.m_engine.m_get_config().m_equals_engine_settings(config)
            assert h.m_request_json("GET", "/api/settings")[1]["data"]["settings"] == saved_before
        except Exception:
            raise
        finally:
            pass

    def test_settings_change_while_the_saved_microphone_is_unplugged(self) -> None:
        """The page sends the saved name along with other values; that is no new choice."""
        try:
            h = self.m_harness
            present = "Shure MV7"
            assert h.m_request_json("PUT", "/api/global", {"mic": present})[0] == 200
            h.m_backend.m_devices = [
                row for row in h.m_backend.m_devices if row.get("name") != present
            ]
            assert h.m_discovery.m_restart_backend_and_scan().m_is_ok()

            code, reply = h.m_request_json("PUT", "/api/global", {"mic": present, "buffer": 512})

            assert code == 200, reply
            assert reply["data"]["global_settings"]["input_device_name"] == present
            assert reply["data"]["engine_config"]["buffer_size"] == 512
        except Exception:
            raise
        finally:
            pass

    def test_recording_without_a_microphone_starts_nothing(self) -> None:
        """No take is running afterwards, so the next Record is not refused as a second one."""
        try:
            h = self.m_harness
            h.m_stream_factory.m_fail_device_indices = {h.MIC_INDEX}

            code, reply = h.m_request_json("POST", "/api/recordings/start", {})

            assert code == 500
            assert OPEN_ERROR.format(index=h.MIC_INDEX) in reply["message"]
            assert h.m_recorder.m_is_recording() is False
            h.m_stream_factory.m_fail_device_indices = set()
            assert h.m_request_json("POST", "/api/recordings/start", {})[0] == 200
        except Exception:
            raise
        finally:
            pass

    def test_second_record_and_stop_without_a_take_are_refused(self) -> None:
        """The running take and the live monitor go on; a needless Stop only says so."""
        try:
            h = self.m_harness
            code, reply = h.m_request_json("POST", "/api/recordings/stop", {})
            assert (code, reply["message"]) == (REFUSED, RecorderConstants.MSG_NOT_RECORDING)

            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            code, first = h.m_request_json("POST", "/api/recordings/start", {})
            assert code == 200
            code, reply = h.m_request_json("POST", "/api/recordings/start", {})
            assert (code, reply["message"]) == (REFUSED, RecorderConstants.MSG_ALREADY_RECORDING)
            assert h.m_recorder.m_is_recording()
            assert h.m_engine.m_get_config().m_is_monitor_enabled()

            code, stopped = h.m_request_json("POST", "/api/recordings/stop", {})
            assert code == 200
            assert stopped["data"]["recording_id"] == first["data"]["recording_id"]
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
