"""ApplicationLauncher: starts that go wrong in part, and a stop in the middle of a take."""

import socket
import time
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from src.api import HealthController, HostOriginGuard, ModelDownloadService
from src.app import AppRestartConstants, DiagnosticsBootstrapper
from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants
from src.audio import DualTrackRecorderService, ReconnectSupervisor
from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
)
from src.diagnostics import RuntimeLog
from src.dsp_core import (
    DenoiseStatus,
    IDenoiseStatusSource,
    ModelSpeedResult,
    NodeIds,
    ServiceResult,
)
from src.hardware import HardwareFacts, HardwareReportService, ProcessorFacts
from tests.support.launcher_rig import LauncherRig


class TestApplicationLauncher:
    """Mock devices and temporary folders; every test stops the app it started."""

    @pytest.fixture(autouse=True)
    def m_build(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[bool]:
        """One app per test."""
        rig = LauncherRig(tmp_path, monkeypatch)
        try:
            self.m_rig: LauncherRig = rig
            yield True
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()

    def m_warnings(self) -> str:
        """Return the warnings that the page shows, as one text."""
        try:
            status = self.m_rig.m_request("GET", "/api/state")["settings_status"]
            return "\n".join(status["warnings"])
        except Exception:
            raise
        finally:
            pass

    def test_an_address_of_the_network_is_named_at_the_start(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Also one address, not only all of them; loopback stands in for it here."""
        try:
            said: list[str] = []
            monkeypatch.setattr(ConsoleNotice, "s_Info", said.append)
            monkeypatch.setattr(HostOriginGuard, "LOOPBACK_HOSTS", frozenset())
            assert self.m_rig.m_launcher.m_start().m_is_ok()
            assert any("can also make it play the live audio" in line for line in said)
        except Exception:
            raise
        finally:
            pass

    def test_the_parts_of_the_computer_are_read_by_a_start_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Building the app asks nothing; the reader that was passed in is the one asked."""
        try:
            monkeypatch.setattr(  # read at once, on this thread
                HardwareReportService,
                "m_start",
                lambda service: ServiceResult.s_Ok(service.m_check()),
            )
            reader = MagicMock()
            reader.m_read.return_value = HardwareFacts()
            rig = LauncherRig(tmp_path / "second", monkeypatch, hardware_reader=reader)
            try:
                assert reader.m_read.call_count == 0
                assert rig.m_launcher.m_start().m_is_ok()
                assert reader.m_read.call_count == 1
            finally:
                rig.m_launcher.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_the_page_gets_the_parts_and_the_speeds_that_were_measured(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without the thread the page checks for ever; without the speeds it shows guesses."""
        try:
            reader = MagicMock()
            reader.m_read.return_value = HardwareFacts(ProcessorFacts("Ryzen 5 3600", 6, 6, 12))
            rig = LauncherRig(tmp_path / "second", monkeypatch, hardware_reader=reader)
            try:
                node = rig.m_launcher.m_get_graph().m_get_node(NodeIds.DENOISE).m_get_data()
                assert isinstance(node, IDenoiseStatusSource)
                speeds = (ModelSpeedResult("dpdfnet8", "cpu", 8.2),)
                monkeypatch.setattr(
                    type(node),
                    "m_get_denoise_status",
                    lambda _node: DenoiseStatus("ok", speed_results=speeds),
                )
                assert rig.m_launcher.m_start().m_is_ok()
                deadline = time.monotonic() + LauncherRig.WAIT_S
                while (report := rig.m_request("GET", "/api/hardware"))["state"] == "checking":
                    assert time.monotonic() < deadline, "the parts are never read"
                    time.sleep(0.01)
                assert (report["state"], report["processor"]["name"]) == ("ready", "Ryzen 5 3600")
                measured = [
                    (fit["model"], fit["device"], fit["p95_ms"])
                    for fit in report["fits"]
                    if fit["basis"] == "measured"
                ]
                assert measured == [("dpdfnet8", "cpu", 8.2)]
            finally:
                rig.m_launcher.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_a_device_refresh_opens_the_running_microphone_again(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PortAudio frees every open stream when it restarts, and the numbers may change."""
        try:
            # only the request may open the microphone again, not the watchdog
            monkeypatch.setattr(ReconnectSupervisor, "m_start", lambda _supervisor: True)
            rig, engine = self.m_rig, self.m_rig.m_launcher.m_get_audio_engine()
            assert rig.m_launcher.m_start().m_is_ok()
            old_stream, old_index = (
                rig.m_streams.m_last_stream,
                engine.m_get_config().m_input_device_index,
            )
            assert old_stream is not None and old_stream.m_is_active() and old_index is not None
            was_closed: list[bool] = []

            def restart_backend() -> bool:
                """PortAudio restarts and finds another device in front."""
                try:
                    was_closed.append(old_stream.m_closed)
                    rig.m_backend.m_devices.insert(
                        0, dict(rig.m_backend.m_devices[2], name="Newly Plugged Mic")
                    )
                    rig.m_backend.m_default_indices = (0, 4)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(rig.m_backend, "m_refresh_backend", restart_backend)
            rig.m_request("POST", "/api/devices/refresh")
            assert was_closed == [True]
            stream = rig.m_streams.m_last_stream
            assert stream is not None and stream is not old_stream and stream.m_is_active()
            assert engine.m_get_config().m_input_device_index == old_index + 1
            before = engine.m_get_blocks_processed()
            block_size = engine.m_get_config().m_get_buffer_size_samples()
            assert stream.m_inject_samples(np.zeros((block_size, 1), dtype=np.float32))
            deadline = time.monotonic() + LauncherRig.WAIT_S
            while engine.m_get_blocks_processed() == before:
                assert time.monotonic() < deadline, "the new stream reaches no engine"
                time.sleep(0.002)
        except Exception:
            raise
        finally:
            pass

    def test_app_starts_without_a_microphone_and_says_so(self) -> None:
        """The page must open, or the user cannot choose another microphone."""
        try:
            self.m_rig.m_streams.m_fail_device_indices = set(range(20))
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            assert launcher.m_is_running()
            assert launcher.m_get_audio_engine().m_is_running() is False
            assert LauncherConstants.MSG_ENGINE_START_ERR in self.m_warnings()
            state = self.m_rig.m_request("GET", "/api/state")
            assert state["engine_status"] == "ERROR", "the page shows No Sound for it"
        except Exception:
            raise
        finally:
            pass

    def test_app_starts_with_settings_that_cannot_be_loaded(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It runs with the defaults, names the reason and logs it also without --dev."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda message, *_args, **_fields: logged.append(message)
            )
            monkeypatch.setattr(
                LocalJsonSettingsRepository,
                "m_load",
                lambda _repository: ServiceResult.s_Err("the folder is locked"),
            )
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            assert launcher.m_get_audio_engine().m_is_running()
            reason = f"{LauncherConstants.MSG_SETTINGS_LOAD_ERR}: the folder is locked"
            assert reason in self.m_warnings()
            assert reason in logged
        except Exception:
            raise
        finally:
            pass

    def test_routes_that_cannot_be_built_stop_the_start_with_the_reason_in_the_log(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A page without some of its routes would only look broken."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog,
                "s_Error",
                lambda message, *_args, exc=None, **_fields: logged.append(f"{message}: {exc}"),
            )
            monkeypatch.setattr(
                HealthController, "m_register_routes", MagicMock(side_effect=OSError("no health"))
            )
            launcher = LauncherRig(tmp_path / "second", monkeypatch).m_launcher
            assert launcher.m_start().m_is_err()
            assert launcher.m_get_audio_engine().m_is_running() is False
            assert any("no health" in line for line in logged)
            launcher.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_missing_probes_are_named(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The app runs without them, but a debug session must not look for them in vain."""
        try:
            monkeypatch.setattr(DiagnosticsBootstrapper, "m_attach_probes", lambda *_parts: False)
            LauncherRig(tmp_path / "second", monkeypatch).m_launcher.m_stop()
            assert "the debug probes and their routes" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass

    def test_settings_that_are_applied_in_part_give_a_warning(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The app runs, and the page says that not everything was applied."""
        try:
            monkeypatch.setattr(
                SettingsRuntimeHydrator,
                "m_hydrate_runtime",
                lambda *_document, **_options: ServiceResult.s_Err("the gate kept its values"),
            )
            assert self.m_rig.m_launcher.m_start().m_is_ok()
            assert "the gate kept its values" in self.m_warnings()
        except Exception:
            raise
        finally:
            pass

    def test_repaired_settings_that_cannot_be_saved_give_a_warning(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without the repair every later save fails, so the user has to know the reason."""
        try:
            monkeypatch.setattr(
                SettingsRuntimeHydrator,
                "m_strip_invalid_params",
                lambda _hydrator, document: (document, 1),
            )
            monkeypatch.setattr(
                PipelineStateStoreService,
                "m_store_document",
                lambda _store, _document, _saving: ServiceResult.s_Err("the disk is full"),
            )
            assert self.m_rig.m_launcher.m_start().m_is_ok()
            assert "the disk is full" in self.m_warnings()
        except Exception:
            raise
        finally:
            pass

    def test_settings_that_cannot_be_applied_stop_the_start(
        self, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """The microphone stays closed and no page is served."""

        def fail(*_document: object, **_options: object) -> ServiceResult[dict[str, object]]:
            """Break off in the middle of the settings."""
            try:
                raise RuntimeError("no such graph")
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(SettingsRuntimeHydrator, "m_hydrate_runtime", fail)
            launcher = self.m_rig.m_launcher
            started = launcher.m_start()
            assert started.m_is_err()
            assert "no such graph" not in started.m_get_message()
            assert any("no such graph" in line for line in logged_failures)
            assert launcher.m_is_running() is False
            assert self.m_rig.m_streams.m_open_count == 0
            assert self.m_rig.m_server is not None
            assert self.m_rig.m_server.m_is_running() is False
            assert launcher.m_stop().m_is_ok()
            socket.create_server((LauncherRig.HOST, self.m_rig.m_server.m_get_port())).close()
        except Exception:
            raise
        finally:
            pass

    def test_taken_port_fails_the_start_before_anything_is_opened(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A second app must not touch the microphone, the takes or the settings of the first."""
        other_program = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)  # Windows only
            if exclusive is not None:
                other_program.setsockopt(socket.SOL_SOCKET, exclusive, 1)
            other_program.bind((LauncherRig.HOST, 0))
            other_program.listen()
            port = other_program.getsockname()[1]
            restore = MagicMock(return_value=0)
            monkeypatch.setattr(DualTrackRecorderService, "m_restore_interrupted_takes", restore)
            rig = LauncherRig(tmp_path / "second", monkeypatch, port)
            started = rig.m_launcher.m_start()
            assert started.m_is_err() and str(port) in started.m_get_message()
            assert rig.m_launcher.m_is_running() is False

            assert rig.m_launcher.m_stop().m_is_ok()
            assert rig.m_launcher.m_get_audio_engine().m_is_running() is False
            assert rig.m_streams.m_open_count == 0
            restore.assert_not_called()
            assert not (rig.m_config_dir / "settings.json").exists()
        except Exception:
            raise
        finally:
            other_program.close()

    def test_stop_gives_up_a_running_model_download(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Else the process could end while the model is written."""
        try:
            stop_download = MagicMock(return_value=True)
            monkeypatch.setattr(ModelDownloadService, "m_stop", stop_download)
            assert self.m_rig.m_launcher.m_stop().m_is_ok()
            stop_download.assert_called_once_with()
        except Exception:
            raise
        finally:
            pass

    def test_a_recording_and_a_download_keep_the_app_busy(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A restart for another model asks this before it cuts one of them off."""
        try:
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            assert launcher.m_get_busy_reason() == ""
            self.m_rig.m_request("POST", "/api/recordings/start")
            assert "recording" in launcher.m_get_busy_reason()
            assert launcher.m_recorder.m_stop_recording().m_is_ok()
            assert launcher.m_get_busy_reason() == ""
            monkeypatch.setattr(ModelDownloadService, "m_is_running", lambda _downloads: True)
            assert "download" in launcher.m_get_busy_reason()
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_check_for_a_recording_keeps_the_app_busy(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A restart could cut off the recording; the log gets the reason once."""
        try:
            launcher = self.m_rig.m_launcher
            logged: list[str] = []
            with monkeypatch.context() as patch:
                patch.setattr(
                    RuntimeLog, "s_Error", lambda message, *_args, **_kwargs: logged.append(message)
                )
                patch.setattr(
                    launcher.m_recorder, "m_is_recording", MagicMock(side_effect=OSError("lost"))
                )
                for _ in range(2):
                    assert launcher.m_get_busy_reason() == AppRestartConstants.MSG_WAITS_FOR_CHECK
            assert logged == ["The check for a running recording failed"]
            assert launcher.m_get_busy_reason() == ""
        except Exception:
            raise
        finally:
            pass

    def test_stop_names_what_did_not_end_and_still_stops_the_rest(
        self, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """Lost settings and a stuck engine were thrown away without a word before."""
        try:
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            engine, store = launcher.m_get_audio_engine(), launcher.m_get_state_store()
            stop_engine, saved = engine.m_stop, MagicMock()
            with monkeypatch.context() as patch:
                patch.setattr(engine, "m_stop", MagicMock(side_effect=OSError("driver hangs")))
                saved.return_value = ServiceResult.s_Err("the disk is full", data=False)
                patch.setattr(store, "m_shutdown", saved)
                stopped = launcher.m_stop()
            assert stop_engine().m_is_ok()
            assert stopped.m_is_err() and saved.call_count == 1
            assert LauncherConstants.PART_ENGINE in stopped.m_get_message()
            assert "driver hangs" not in stopped.m_get_message()
            assert any("driver hangs" in line for line in logged_failures)
            assert "the disk is full" in stopped.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_a_take_that_was_cut_off_is_listed_after_the_next_start(self) -> None:
        """Ending the process leaves both tracks; without a description Compare never shows them."""
        try:
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            take = self.m_rig.m_request("POST", "/api/recordings/start")["recording_id"]
            sound = np.full(480, 0.5, dtype=np.float32)
            assert launcher.m_recorder.m_push_aligned_pair(sound, sound) == 480
            assert launcher.m_stop().m_is_ok()
            folder = self.m_rig.m_recordings_dir
            (description,) = folder.glob("*_meta.json")
            description.unlink()  # what an ended process leaves
            (folder / "rec_20260101_100000_000_broken_raw.wav").write_bytes(b"")

            recorder = DualTrackRecorderService(folder, environment_mode=None)
            assert recorder.m_restore_interrupted_takes() == 1
            (entry,) = recorder.m_get_library().m_list_recordings()
            facts = entry.m_to_dict()
            assert facts["recording_id"] == take and str(facts["created_iso"]).startswith("20")
            assert isinstance(facts["frame_count"], int) and facts["frame_count"] >= 480
            assert facts["raw_peak_dbfs"] == pytest.approx(-6.02, abs=0.1)
            assert "closed before this recording was described" in str(facts["notice"])
            assert recorder.m_restore_interrupted_takes() == 0
        except Exception:
            raise
        finally:
            pass

    def test_stop_during_a_recording_keeps_the_take(self) -> None:
        """Both tracks and the entry of the list are on the disk afterwards."""
        try:
            launcher = self.m_rig.m_launcher
            assert launcher.m_start().m_is_ok()
            take = self.m_rig.m_request("POST", "/api/recordings/start")["recording_id"]
            assert launcher.m_recorder.m_is_recording()

            assert launcher.m_stop().m_is_ok()

            assert launcher.m_recorder.m_is_recording() is False
            assert launcher.m_get_audio_engine().m_is_running() is False
            entries = launcher.m_recorder.m_get_library().m_list_recordings()
            assert [entry.m_recording_id for entry in entries] == [take]
            assert len(list(self.m_rig.m_recordings_dir.rglob("*.wav"))) == 2
        except Exception:
            raise
        finally:
            pass
