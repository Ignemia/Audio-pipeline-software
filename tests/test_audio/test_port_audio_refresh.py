"""Re-initialising PortAudio survives one failure and never happens around an open stream."""

import sys
import threading
import weakref
from types import SimpleNamespace

import pytest

from src.audio import (
    DeviceDiscoveryService,
    SoundDeviceBackendProvider,
    SoundDeviceManagedStream,
    SoundDeviceStreamFactory,
)
from tests.support.fake_input_stream import FakeInputStream
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class TestPortAudioRefresh:
    """PortAudio frees every stream and every device record while it is re-initialised."""

    SAMPLE_RATE: int = 96000  # the only rate FakeInputStream reports
    BLOCK_SIZE: int = 128
    REFRESH_HEAD_START_S: float = 0.2

    @staticmethod
    def s_FakeLibrary(monkeypatch: pytest.MonkeyPatch, failing_starts: int = 0) -> SimpleNamespace:
        """Install a sounddevice stand-in that is up and fails its next failing_starts starts."""
        library = SimpleNamespace(m_is_up=True, m_failures=failing_starts, m_stops=0)

        def Terminate() -> bool:
            """Shut the library down; raises when it is already down, as PortAudio does."""
            if not library.m_is_up:
                raise RuntimeError("PortAudio not initialized")
            library.m_is_up = False
            library.m_stops += 1
            return True

        def Initialize() -> bool:
            """Start the library unless a failure is due."""
            if library.m_failures > 0:
                library.m_failures -= 1
                raise RuntimeError("Error initializing PortAudio")
            library.m_is_up = True
            return True

        try:
            library._terminate = Terminate
            library._initialize = Initialize
            library.InputStream = FakeInputStream
            monkeypatch.setitem(sys.modules, "sounddevice", library)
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

    @pytest.mark.parametrize("broken_call", ["m_refresh_backend", "m_query_host_apis"])
    def test_failed_scan_keeps_the_device_list(
        self, monkeypatch: pytest.MonkeyPatch, broken_call: str
    ) -> None:
        """A failed refresh and a backend without an answer are errors, not an empty list."""
        try:
            backend = MockAudioBackendProvider()
            discovery = DeviceDiscoveryService(backend=backend)
            assert discovery.m_scan_devices().m_is_ok()
            names = [device.m_get_name() for device in discovery.m_get_cached_devices()]
            monkeypatch.setattr(backend, broken_call, list)
            assert discovery.m_scan_devices(force_refresh=True).m_is_err()
            assert [device.m_get_name() for device in discovery.m_get_cached_devices()] == names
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
            provider = SoundDeviceBackendProvider()
            answers: list[bool] = []
            refresher = threading.Thread(
                target=lambda: answers.append(provider.m_refresh_backend())
            )

            def Open_While_Refreshing(**settings: object) -> FakeInputStream:
                """Give a refresh from another thread time to run while the stream is opened."""
                refresher.start()
                refresher.join(self.REFRESH_HEAD_START_S)
                assert library.m_stops == 0
                return FakeInputStream(**settings)

            library.InputStream = Open_While_Refreshing
            stream = (
                SoundDeviceStreamFactory()
                .m_open_input_stream(0, self.SAMPLE_RATE, self.BLOCK_SIZE, lambda *_: True)
                .m_get_data()
            )
            assert stream is not None
            refresher.join()
            assert answers == [False]
            assert library.m_stops == 0
            assert stream.m_close()
            assert provider.m_refresh_backend()
            assert library.m_stops == 1
        except Exception:
            raise
        finally:
            pass
