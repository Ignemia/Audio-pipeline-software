"""TESTS-R3-03: the speaker format as Windows gives it, and what a capture makes of it."""

import ctypes
import struct
import uuid

import numpy as np
import pytest

from src.audio import WasapiLoopbackConstants as Wasapi
from src.audio import WasapiMixFormat
from src.audio.wasapi_loopback_stream import utils as stream_utils
from tests.support.scripted_com_calls import ScriptedComCalls

CAPTURE = 0x10
EXTENDED_TAG = 0xFFFE
EXTENDED_EXTRA_BYTES = 22  # valid bits, speaker places and the sample type
STEREO_PLACES = 0x3
SUBTYPE_PCM = "00000001-0000-0010-8000-00aa00389b71"
SUBTYPE_FLOAT = "00000003-0000-0010-8000-00aa00389b71"
FLOATS = np.array([0.5, 0.5, -1.0, -1.0, 0.5, -0.5], "<f4")  # three stereo frames
WHOLE_NUMBERS = np.array([2**30, 2**30, -(2**31), -(2**31), 2**30, -(2**30)], "<i4")


class TestWasapiSpeakerFormat:
    """The structures are written byte by byte, so a wrong layout in the code shows."""

    @staticmethod
    def c_Extended(sample_type: str, valid_bits: int) -> ctypes.Array[ctypes.c_char]:
        """A WAVEFORMATEXTENSIBLE for 48 kHz stereo in 32-bit containers."""
        try:
            simple = struct.pack(
                "<HHIIHHH", EXTENDED_TAG, 2, 48000, 384000, 8, 32, EXTENDED_EXTRA_BYTES
            )
            extension = struct.pack("<HI", valid_bits, STEREO_PLACES)
            return ctypes.create_string_buffer(
                simple + extension + uuid.UUID(sample_type).bytes_le
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("sample_type", "valid_bits", "is_float", "samples"),
        [
            (SUBTYPE_FLOAT, 32, True, FLOATS),
            (SUBTYPE_PCM, 32, False, WHOLE_NUMBERS),
            (SUBTYPE_PCM, 24, False, WHOLE_NUMBERS),
        ],
    )
    def test_the_extended_form_names_the_sample_type_of_a_packet(
        self,
        monkeypatch: pytest.MonkeyPatch,
        sample_type: str,
        valid_bits: int,
        is_float: bool,
        samples: np.ndarray,
    ) -> None:
        """Float and whole numbers of the same size give the same sound, never noise."""
        try:
            wave_format = self.c_Extended(sample_type, valid_bits)
            mix_format = WasapiMixFormat.s_Read(ctypes.c_void_p(ctypes.addressof(wave_format)))
            assert mix_format == WasapiMixFormat(48000, 2, 32, 8, is_float)
            assert mix_format.m_is_supported()
            com = ScriptedComCalls(monkeypatch)
            com.m_on(
                CAPTURE,
                Wasapi.SLOT_ACC_GET_NEXT_PACKET,
                ScriptedComCalls.s_Set({0: 3}),
                ScriptedComCalls.s_Set({0: 0}),
            )
            com.m_on(
                CAPTURE,
                Wasapi.SLOT_ACC_GET_BUFFER,
                ScriptedComCalls.s_Set({0: samples.ctypes.data, 1: 3}),
            )
            packet = stream_utils.Audio_Drain_Capture_Packets(
                ctypes.c_void_p(CAPTURE), 480, mix_format
            )
            assert not packet.m_is_error and not packet.m_is_silent
            np.testing.assert_array_equal(packet.m_samples, [0.5, -1.0, 0.0])
        except Exception:
            raise
        finally:
            pass
