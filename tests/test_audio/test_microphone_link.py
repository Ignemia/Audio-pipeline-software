"""The microphone callback allocates nothing, loses no block silently and mixes channels right."""

import numpy as np
import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    BufferSizePreset,
    MicrophoneLink,
)
from src.dsp_math import AudioFormatAdapter
from tests.support.allocation_meter import AllocationMeter
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_managed_stream import MockManagedStream


class TestMicrophoneLink:
    """XRT-06: the callback runs on the sound card's thread and must stay short."""

    @staticmethod
    def s_Open(
        preset: BufferSizePreset, rate: int = 48000
    ) -> tuple[MicrophoneLink, MockManagedStream]:
        """Return a running microphone without a device, and its stream."""
        try:
            factory = MockAudioStreamFactory()
            link = MicrophoneLink(factory, preset.value)
            assert link.m_prepare(preset.value, rate)
            assert link.m_open(AudioEngineConfig(m_buffer_size=preset)).m_is_ok()
            assert link.m_start()
            stream = factory.m_last_stream
            assert stream is not None
            return link, stream
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("channels", [1, 2])
    def test_no_array_is_made_for_a_block(self, channels: int) -> None:
        """Neither the callback nor the read of the DSP worker copies the block."""
        try:
            link, stream = self.s_Open(BufferSizePreset.EXTREME)
            size = BufferSizePreset.EXTREME.value
            sound = np.full((size, channels), 0.25, dtype=np.float32)
            block = np.zeros(size, dtype=np.float32)

            def pass_a_block() -> int:
                """Let the driver call back, then read the block as the DSP worker does."""
                try:
                    stream.m_inject_samples(sound)
                    return link.m_read_into(block)
                except Exception:
                    raise
                finally:
                    pass

            assert pass_a_block() == size
            assert AllocationMeter.s_PeakBytes(pass_a_block, 3) < block.nbytes // 4
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("channels", [1, 2])
    def test_the_worker_gets_clean_mono_sound(self, channels: int) -> None:
        """Also of a driver that gives more than a block at once; damage and peaks are removed."""
        try:
            link, stream = self.s_Open(BufferSizePreset.ULTRA_LOW)
            frames = 5 * BufferSizePreset.ULTRA_LOW.value // 2
            sound = np.random.default_rng(3).normal(0.0, 0.6, (frames, channels))
            sound = sound.astype(np.float32)
            sound[3, 0], sound[70, 0], sound[71, -1] = np.nan, np.inf, -np.inf
            expected = AudioFormatAdapter.s_ToFloat32Mono(sound)
            stream.m_inject_samples(sound)
            block = np.zeros(frames, dtype=np.float32)
            assert link.m_read_into(block) == frames
            assert np.array_equal(block, expected)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [48000, 96000])
    @pytest.mark.parametrize("preset", list(BufferSizePreset))
    def test_all_that_a_late_callback_brings_fits(
        self, preset: BufferSizePreset, rate: int
    ) -> None:
        """KD-072: a block waits already, then the full buffer of the device arrives at once."""
        try:
            link, stream = self.s_Open(preset, rate)
            block = preset.value
            reserve = int(AudioEngineConstants.CAPTURE_RESERVE_MS * rate / 1000.0)
            sound = np.zeros((block, 1), dtype=np.float32)
            arriving = (block + max(block, reserve)) // block
            for _ in range(1 + arriving):
                stream.m_inject_samples(sound)
            assert link.m_get_available() == (1 + arriving) * block
            assert link.m_get_ring_metrics().m_get_overrun_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_callback_is_counted_as_a_loss(self) -> None:
        """GET /api/state shows it in microphone_losses, and the probe logs it."""
        try:
            link, stream = self.s_Open(BufferSizePreset.LOW_LATENCY)
            assert link.m_get_loss_metrics().m_get_overrun_count() == 0
            stream.m_inject_samples(np.array([["x", "y"]]))
            assert link.m_get_loss_metrics().m_get_overrun_count() == 1
            assert link.m_get_available() == 0
        except Exception:
            raise
        finally:
            pass
