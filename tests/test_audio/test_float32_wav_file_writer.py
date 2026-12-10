"""Unit tests for Float32WavFileWriter (bit-exact IEEE-float mono WAV)."""

import struct
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.audio import Float32WavFileWriter


class TestFloat32WavFileWriter:
    """T-4003-17: header fields and bit-exact round trip."""

    def test_header_float_tag_and_fact_chunk(self, tmp_path: Path) -> None:
        """RIFF/WAVE, fmt tag 3 with 32 bits, fact frame count, scipy reads float32 exactly."""
        try:
            samples = np.random.default_rng(7).standard_normal(1234).astype(np.float32)
            path = tmp_path / "tap.wav"
            res = Float32WavFileWriter.s_Write(path, samples, 48000)
            assert res.m_is_ok() and res.m_get_data() == 1234
            raw = path.read_bytes()
            assert raw[:4] == b"RIFF" and raw[8:12] == b"WAVE"
            assert struct.unpack("<I", raw[4:8])[0] == len(raw) - 8
            assert raw[12:16] == b"fmt " and struct.unpack("<I", raw[16:20])[0] == 18
            tag, channels, rate, _byte_rate, _align, bits, cb_size = struct.unpack(
                "<HHIIHHH", raw[20:38]
            )
            assert (tag, channels, rate, bits, cb_size) == (3, 1, 48000, 32, 0)
            assert raw[38:42] == b"fact" and struct.unpack("<I", raw[46:50])[0] == 1234
            rate_back, data = wavfile.read(path)
            assert rate_back == 48000 and data.dtype == np.float32
            assert np.array_equal(data, samples)
            assert not list(tmp_path.glob("*.tmp"))
        except Exception:
            raise
        finally:
            pass

    def test_rejects_invalid_input(self, tmp_path: Path) -> None:
        """Empty audio or a non-positive sample rate returns an ERROR result."""
        try:
            empty = np.zeros(0, dtype=np.float32)
            assert Float32WavFileWriter.s_Write(tmp_path / "a.wav", empty, 48000).m_is_err()
            ones = np.ones(4, dtype=np.float32)
            assert Float32WavFileWriter.s_Write(tmp_path / "b.wav", ones, 0).m_is_err()
        except Exception:
            raise
        finally:
            pass
