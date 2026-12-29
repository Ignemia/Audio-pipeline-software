"""The protection of the test session: nothing reaches the real microphone or speakers."""

import pytest

from src.audio import PortAudioLibrary, SoundDeviceStreamFactory


class TestNoRealSoundDevices:
    """Code that a test builds without a stand-in finds no sound library."""

    def test_the_real_library_is_refused(self) -> None:
        """The import fails, so no stream can be opened by accident."""
        try:
            with pytest.raises(ImportError, match="sounddevice"):
                PortAudioLibrary().m_load()
        except Exception:
            raise
        finally:
            pass

    def test_a_forgotten_stream_factory_opens_nothing(self) -> None:
        """The default factory of the engine reports an error in place of a microphone."""
        try:
            opened = SoundDeviceStreamFactory().m_open_input_stream(
                None, 48000, 480, lambda *_: True
            )
            assert opened.m_is_err()
        except Exception:
            raise
        finally:
            pass
