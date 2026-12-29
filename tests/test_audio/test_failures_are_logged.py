"""Every failure of the audio package leaves its reason in the runtime log (ARCH-AUDIO-01)."""

import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    DeviceConstants,
    DualTrackRecorderService,
    RecorderConstants,
    SoundDeviceBackendProvider,
    SoundDeviceManagedStream,
    WasapiLoopbackConstants,
)
from src.audio.loopback_capture_link import LoopbackCaptureLink
from src.audio.wav_track_writer import WavTrackWriter
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.common import AtomicFileWriter
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from src.dsp_graph import AuditionSelection
from tests.support.engine_stack import EngineStack
from tests.support.mock_loopback_factory import MockLoopbackFactory


class TestFailuresAreLogged:
    """The state alone ('STARTING -> ERROR') never says why."""

    @pytest.fixture
    def m_lines(self, monkeypatch: pytest.MonkeyPatch) -> list[str]:
        """Collect the message, the exception and the reason of every warning and error."""
        lines: list[str] = []

        def Record(message: str, *_args: object, **fields: object) -> bool:
            """Keep one log entry as text."""
            lines.append(f"{message} | {fields.get('exc')} | {fields.get('reason')}")
            return True

        try:
            monkeypatch.setattr(RuntimeLog, "s_Error", Record)
            monkeypatch.setattr(RuntimeLog, "s_Warning", Record)
            monkeypatch.setattr(
                RuntimeLog,
                "s_Write",
                lambda _severity, message, _category, _fields, exc, _skip: Record(
                    message, exc=exc
                ),
            )
            return lines
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Has(lines: list[str], message: str, reason: str) -> bool:
        """Return True when one entry holds both texts."""
        try:
            return any(message in line and reason in line for line in lines)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Raise(*_args: object, **_kwargs: object) -> bool:
        """Stand in for anything that breaks."""
        try:
            raise OSError("broken part")
        except OSError:
            raise
        finally:
            pass

    def test_missing_sound_library(
        self, m_lines: list[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No device can be listed or refreshed: the log names the failed import."""
        try:
            monkeypatch.setitem(sys.modules, "sounddevice", None)
            backend = SoundDeviceBackendProvider()
            assert backend.m_query_host_apis() == [] and backend.m_query_devices().m_is_err()
            assert backend.m_refresh_backend() is False
            backend.m_get_default_indices()
            for message in (
                DeviceConstants.MSG_NO_BACKEND,
                DeviceConstants.MSG_NO_DEVICE_RECORDS,
                DeviceConstants.MSG_RESTART_FAILED,
                DeviceConstants.MSG_NO_DEFAULT_DEVICES,
            ):
                assert self.c_Has(m_lines, message, "sounddevice")
        except Exception:
            raise
        finally:
            pass

    def test_refresh_refused_for_an_open_stream(
        self, m_lines: list[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The refusal is no failure of PortAudio and is named as what it is."""
        try:
            monkeypatch.setitem(sys.modules, "sounddevice", SimpleNamespace())
            monkeypatch.setattr(SoundDeviceManagedStream, "s_HasOpenStream", lambda: True)
            assert SoundDeviceBackendProvider().m_refresh_backend() is False
            assert self.c_Has(m_lines, DeviceConstants.MSG_RESTART_REFUSED, "")
        except Exception:
            raise
        finally:
            pass

    def test_recorder(
        self, m_lines: list[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """A writer that dies and a description that cannot be saved are both in the log."""
        try:
            recorder = DualTrackRecorderService(tmp_path, environment_mode=None)
            monkeypatch.setattr(WavTrackWriter, "m_get_frames_written", lambda _self: 0)
            monkeypatch.setattr(AtomicFileWriter, "s_Write", self.c_Raise)
            monkeypatch.setattr(RecorderConstants, "WRITER_POLL_SEC", "no number")
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            for thread in threading.enumerate():  # a stop before its first pause would end it well
                if thread.name == RecorderConstants.WRITER_THREAD_NAME:
                    thread.join(timeout=30.0)
                    assert not thread.is_alive()
            assert recorder.m_stop_recording().m_is_err()
            assert self.c_Has(m_lines, RecorderConstants.MSG_WRITER_ENDED, "str")
            assert self.c_Has(m_lines, RecorderConstants.MSG_MANIFEST_NOT_SAVED, "broken part")
        except Exception:
            raise
        finally:
            pass

    def test_damaged_description_is_logged_once(self, m_lines: list[str], tmp_path: Path) -> None:
        """It is left out of the list; asking again does not fill the log."""
        try:
            for name, text in (("rec_a", "{half"), ("rec_b", json.dumps(["no", "object"]))):
                path = tmp_path / f"{name}{RecorderConstants.META_SUFFIX}"
                path.write_text(text, encoding="utf-8")
            library = DualTrackRecorderService(tmp_path, environment_mode=None).m_get_library()
            assert library.m_list_recordings() == [] and library.m_list_recordings() == []
            assert len(m_lines) == 2
            assert all(RecorderConstants.MSG_MANIFEST_UNREADABLE in line for line in m_lines)
        except Exception:
            raise
        finally:
            pass

    def test_speaker_capture_thread(
        self, m_lines: list[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An exception that ends the thread is logged; so is a speaker slow to answer."""
        try:
            factory = MockLoopbackFactory()
            monkeypatch.setattr(factory, "m_open_loopback", self.c_Raise)
            link = LoopbackCaptureLink(
                factory,
                "speaker",
                threading.Event(),
                lambda _packet: True,
                lambda _stream: ServiceResult.s_Ok(True),
                self.c_Raise,
            )
            assert link.m_wait_for_first_open(0.0).m_is_err()
            assert self.c_Has(m_lines, WasapiLoopbackConstants.MSG_OPEN_SLOW, "")
            with pytest.raises(OSError, match="broken part"):
                link.m_run()
            assert self.c_Has(m_lines, WasapiLoopbackConstants.MSG_THREAD_ENDED, "broken part")
        except Exception:
            raise
        finally:
            pass

    def test_engine_start_stop_and_reconfigure(
        self, m_lines: list[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Each refused engine action writes its reason."""
        stack = EngineStack(tmp_path)
        try:
            refused = AudioEngineConfig(1, m_sample_rate=1)
            reason = refused.m_validate().m_get_message()
            assert stack.m_engine.m_reconfigure(refused).m_is_err()
            failed = AudioEngineConstants.MSG_ACTION_FAILED
            assert self.c_Has(m_lines, failed.format(action="m_change_config"), reason)
            with monkeypatch.context() as patch:
                patch.setattr(stack.m_factory, "m_open_input_stream", self.c_Raise)
                assert stack.m_engine.m_start().m_is_err()
            started = AudioEngineConstants.MSG_START_FAILED
            assert self.c_Has(m_lines, started, "broken part")
            assert self.c_Has(m_lines, failed.format(action="m_start"), started)
            with monkeypatch.context() as patch:
                patch.setattr(stack.m_engine.m_get_loopback_service(), "m_stop", self.c_Raise)
                assert stack.m_engine.m_stop().m_is_err()
            stopped = AudioEngineConstants.MSG_STOP_FAILED
            assert self.c_Has(m_lines, stopped, "broken part")
            assert self.c_Has(m_lines, failed.format(action="m_stop"), stopped)
        except Exception:
            raise
        finally:
            stack.m_engine.m_stop()

    def test_a_worker_that_ends_by_an_exception_is_counted(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The DSP worker writes no log itself: its last error reaches the log by the probe."""
        stack = EngineStack(tmp_path)
        try:
            monkeypatch.setattr(WorkerCommandExecutor, "m_drain", self.c_Raise)
            assert stack.m_engine.m_start().m_is_ok()
            worker = stack.m_engine.m_worker_thread
            if worker is not None:
                worker.join(timeout=30.0)
            assert stack.m_engine.m_get_dsp_error_count() == 1
            assert "broken part" in stack.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            monkeypatch.undo()
            stack.m_engine.m_stop()
