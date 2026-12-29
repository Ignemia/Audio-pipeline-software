"""Whatever starts or changes the engine waits for a device scan and for each other."""

import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from src.audio import (
    AudioDeviceInfo,
    AudioEngineConfig,
    IManagedAudioStream,
    ReconfigureOutcome,
)
from src.dsp_core import ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.wait_reporting_lock import WaitReportingLock


class TestEngineWriteGateApi:
    """The write gate tells when a request waits; events decide the order."""

    WAIT_S: float = 10.0

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test, with the engine stopped."""
        self.m_gate: WaitReportingLock = WaitReportingLock()
        gate: Any = self.m_gate
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec", write_lock=gate)
        try:
            self.m_harness: ApiHarness = started
            self.m_codes: list[int] = []
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    def m_send_beside(self, method: str, path: str, body: object) -> threading.Thread:
        """Send a request; return once it waits for the gate or was answered without it."""

        def Send() -> bool:
            """Keep the status; an answer counts like a wait."""
            try:
                self.m_codes.append(self.m_harness.m_request_json(method, path, body)[0])
                return True
            except Exception:
                raise
            finally:
                self.m_gate.m_waiting.set()

        try:
            sender = threading.Thread(target=Send)
            sender.start()
            assert self.m_gate.m_waiting.wait(self.WAIT_S)
            return sender
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("method", "path", "body"),
        [
            ("PUT", "/api/global", {"buffer_size": 256}),
            ("POST", "/api/monitor", {"enabled": True}),
            ("POST", "/api/recordings/start", {}),
        ],
        ids=["global", "monitor", "record"],
    )
    def test_no_engine_change_in_the_middle_of_a_device_scan(
        self, method: str, path: str, body: object, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A scan restarts PortAudio and numbers the devices anew."""
        try:
            h = self.m_harness
            scan = h.m_discovery.m_restart_backend_and_scan
            before = h.m_engine.m_get_config()
            seen: list[tuple[bool, AudioEngineConfig]] = []
            senders: list[threading.Thread] = []

            def Scan() -> ServiceResult[list[AudioDeviceInfo]]:
                """Let the request arrive during the scan and note what it did to the engine."""
                try:
                    senders.append(self.m_send_beside(method, path, body))
                    seen.append((h.m_engine.m_is_running(), h.m_engine.m_get_config()))
                    return scan()
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(h.m_discovery, "m_restart_backend_and_scan", Scan)
            assert h.m_request_json("POST", "/api/devices/refresh", {})[0] == 200
            senders[0].join(self.WAIT_S)
            assert seen == [(False, before)]
            assert self.m_codes == [200]
            assert h.m_engine.m_is_running() or h.m_engine.m_get_config() != before
        except Exception:
            raise
        finally:
            pass

    def test_a_microphone_chosen_by_number_opens_after_the_scan_moved_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The page sends the name and the number it saw; the scan gives the number away."""
        try:
            h = self.m_harness
            h.m_discovery.m_ensure_scanned()  # the list the page chose from
            picked = next(
                device
                for device in h.m_discovery.m_get_input_devices()
                if device.m_name == "Scarlett 2i2 Duplex"
            )
            choice = {"mic": picked.m_name, "input_device_index": picked.m_index}
            scan = h.m_discovery.m_restart_backend_and_scan
            open_input = h.m_stream_factory.m_open_input_stream
            opened: list[int | None] = []
            senders: list[threading.Thread] = []

            def Scan() -> ServiceResult[list[AudioDeviceInfo]]:
                """The choice arrives during a scan that finds a new microphone in front."""
                try:
                    senders.append(self.m_send_beside("PUT", "/api/global", choice))
                    h.m_backend.m_devices.insert(
                        0, dict(h.m_backend.m_devices[2], name="Newly Plugged Mic")
                    )
                    return scan()
                except Exception:
                    raise
                finally:
                    pass

            def Open_Input(
                device_index: int | None, **stream_setup: Any
            ) -> ServiceResult[IManagedAudioStream]:
                """Note which microphone is opened."""
                try:
                    opened.append(device_index)
                    return open_input(device_index=device_index, **stream_setup)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(h.m_discovery, "m_restart_backend_and_scan", Scan)
            monkeypatch.setattr(h.m_stream_factory, "m_open_input_stream", Open_Input)
            assert h.m_request_json("POST", "/api/devices/refresh", {})[0] == 200
            senders[0].join(self.WAIT_S)
            assert self.m_codes == [200]
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert opened == [picked.m_index + 1]
        except Exception:
            raise
        finally:
            pass

    def test_two_global_changes_at_once_both_stay(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Each starts from the settings the other one left, not from the same old ones."""
        try:
            h = self.m_harness
            reconfigure = h.m_engine.m_reconfigure
            senders: list[threading.Thread] = []

            def Reconfigure(config: AudioEngineConfig) -> ServiceResult[ReconfigureOutcome]:
                """Let the second request arrive before the first one changes the engine."""
                try:
                    if not senders:
                        senders.append(
                            self.m_send_beside("PUT", "/api/global", {"monitor_enabled": True})
                        )
                    return reconfigure(config)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(h.m_engine, "m_reconfigure", Reconfigure)
            assert h.m_request_json("PUT", "/api/global", {"buffer_size": 256})[0] == 200
            senders[0].join(self.WAIT_S)
            assert self.m_codes == [200]
            config = h.m_engine.m_get_config()
            assert (config.m_buffer_size.value, config.m_monitor_enabled) == (256, True)
        except Exception:
            raise
        finally:
            pass
