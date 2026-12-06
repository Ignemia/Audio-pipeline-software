"""Unit tests for WavFileIo read/write error handling across bit depths."""

from pathlib import Path

from src.dsp_cli import AudioClip, BitDepth, WavFileIo
from tests.support import SampleAudio, SampleAudioConstants


class TestWavFileIoErrors:
    """WAV read/write failures."""

    def test_missing_and_garbage_files_error(self, tmp_path: Path) -> None:
        """Verify missing and malformed WAV inputs return error ServiceResult."""
        try:
            assert WavFileIo.s_Read(tmp_path / "ghost.wav").m_is_err()
            bad = tmp_path / "bad.wav"
            bad.write_bytes(b"not a wav at all")
            assert WavFileIo.s_Read(bad).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_write_to_directory_errors_and_depths_write(self, tmp_path: Path) -> None:
        """Verify writing WAV to directory errors while all BitDepth enum modes succeed."""
        try:
            clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.s_Seconds(0.1)])
            assert WavFileIo.s_Write(tmp_path, clip, BitDepth.FLOAT32).m_is_err()
            for depth in BitDepth:
                assert WavFileIo.s_Write(tmp_path / f"{depth.value}.wav", clip, depth).m_is_ok()
        except Exception:
            raise
        finally:
            pass
