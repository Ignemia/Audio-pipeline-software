"""Re-initialising PortAudio survives one failure and never happens around an open stream."""

import sys
import threading
import weakref
from types import SimpleNamespace
from typing import Any

import pytest

from src.audio import (
    DeviceDiscoveryService,
    PortAudioLibrary,
    SoundDeviceBackendProvider,
    SoundDeviceManagedStream,
    SoundDeviceStreamFactory,
)
from src.dsp_core import ServiceResult
from tests.support.fake_port_audio_stream import FakePortAudioStream
from tests.support.fake_sound_device_module import FakeSoundDeviceModule
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.wait_reporting_lock import WaitReportingLock


class TestPortAudioRefresh:
    """PortAudio frees every stream and every device record while it is re-initialised."""

    SAMPLE_RATE: int = 48000
    BLOCK_SIZE: int = 128
    GUARD_S: float = 10.0  # a refresh that never asks for the lock fails instead of hanging

    @staticmethod
    def s_FakeLibrary(
        monkeypatch: pytest.MonkeyPatch, failing_starts: int = 0
    ) -> FakeSoundDeviceModule:
        """Install a sounddevice stand-in that is up and fails its next failing_starts starts."""
        try:
            library = FakeSoundDeviceModule()
            library.m_failing_starts = failing_starts
            monkeypatch.setitem(sys.modules, "sounddevice", library.m_package)
            monkeypatch.setattr(SoundDeviceManagedStream, "OPEN_STREAMS", weakref.WeakSet())
            return library
        except Exception:
            raise
        finally:
            pass

    def test_refresh_works_again_after_a_failed_start(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The second refresh starts PortAudio although it is already down."""
        try:
            library = self.s_FakeLibrary(monkeypatch, failing_starts=1)
            provider = SoundDeviceBackendProvider()
            assert not provider.m_refresh_backend()
            assert provider.m_refresh_backend()
            assert library.m_is_up
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("broken_call", "answer"),
        [
            ("m_refresh_backend", False),
            ("m_query_host_apis", []),
            ("m_query_devices", ServiceResult.s_Err("no records")),
        ],
    )
    def test_failed_scan_keeps_the_device_list(
        self, monkeypatch: pytest.MonkeyPatch, broken_call: str, answer: object
    ) -> None:
        """A failed refresh and a backend without an answer are errors, not an empty list."""
        try:
            backend = MockAudioBackendProvider()
            discovery = DeviceDiscoveryService(backend=backend)
            assert discovery.m_scan_devices().m_is_ok()
            names = [device.m_name for device in discovery.m_get_cached_devices()]
            monkeypatch.setattr(backend, broken_call, lambda: answer)
            assert discovery.m_restart_backend_and_scan().m_is_err()
            assert [device.m_name for device in discovery.m_get_cached_devices()] == names
        except Exception:
            raise
        finally:
            pass

    def test_the_queries_hold_the_library_lock(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No query reads PortAudio's lists while another thread restarts it."""
        try:
            library = self.s_FakeLibrary(monkeypatch)
            is_free: list[bool] = []

            def Ask_From_Elsewhere(*_args: Any, **_kwargs: Any) -> Any:
                """Note whether another thread could take the lock during this call."""
                other = threading.Thread(target=self.c_TryLock, args=(is_free,))
                other.start()
                other.join()
                return []

            for name in ("query_hostapis", "query_devices", "check_input_settings"):
                setattr(library.m_package, name, Ask_From_Elsewhere)
            library.m_package.default = SimpleNamespace(device=[0, 0])
            provider = SoundDeviceBackendProvider()

            provider.m_query_host_apis()
            provider.m_query_devices()
            provider.m_check_settings(0, 1, self.SAMPLE_RATE, True)

            assert is_free == [False, False, False]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_TryLock(answers: list[bool]) -> bool:
        """Append whether the library lock is free for this thread."""
        try:
            is_taken = PortAudioLibrary.LOCK.acquire(blocking=False)
            answers.append(is_taken)
            if is_taken:
                PortAudioLibrary.LOCK.release()
            return is_taken
        except Exception:
            raise
        finally:
            pass

    def test_no_refresh_while_a_stream_is_opened_or_open(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A refresh waits for the opening stream, is refused until its close, then works."""
        try:
            library = self.s_FakeLibrary(monkeypatch)
            lock = WaitReportingLock()
            monkeypatch.setattr(PortAudioLibrary, "LOCK", lock)
            provider = SoundDeviceBackendProvider()
            answers: list[bool] = []
            refresher = threading.Thread(
                target=lambda: answers.append(provider.m_refresh_backend())
            )

            def Open_While_Refreshing(**settings: Any) -> SimpleNamespace:
                """Go on once a refresh from another thread waits for the library."""
                refresher.start()
                assert lock.m_waiting.wait(self.GUARD_S)
                assert library.m_stop_count == 0
                return FakePortAudioStream(**settings).m_handle

            library.m_package.InputStream = Open_While_Refreshing
            stream = (
                SoundDeviceStreamFactory()
                .m_open_input_stream(0, self.SAMPLE_RATE, self.BLOCK_SIZE, lambda *_: True)
                .m_get_data()
            )
            assert stream is not None
            refresher.join()
            assert answers == [False]
            assert library.m_stop_count == 0
            assert stream.m_close()
            assert provider.m_refresh_backend()
            assert library.m_stop_count == 1
        except Exception:
            raise
        finally:
            pass
