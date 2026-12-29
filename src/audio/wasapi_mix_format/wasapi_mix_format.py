"""Sample format in which Windows mixes the sound of one speaker."""

import ctypes
from dataclasses import dataclass

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wave_format_ex_struct import WaveFormatExStruct
from src.audio.wave_format_extensible_struct import WaveFormatExtensibleStruct


@dataclass(frozen=True)
class WasapiMixFormat:
    """Rate, channels and sample type read from a WAVEFORMATEX."""

    m_sample_rate: int
    m_channels: int
    m_bits_per_sample: int
    m_block_align: int
    m_is_float: bool

    def m_is_supported(self) -> bool:
        """Return True for the sample types the capture can decode: float32 and PCM 16/24/32."""
        try:
            if self.m_is_float:
                return self.m_bits_per_sample == WasapiLoopbackConstants.BITS_32
            return self.m_bits_per_sample in WasapiLoopbackConstants.PCM_BITS
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Read(format_pointer: ctypes.c_void_p) -> "WasapiMixFormat":
        """Read the structure Windows handed out; the caller still frees it."""
        try:
            wave_format = ctypes.cast(format_pointer, ctypes.POINTER(WaveFormatExStruct)).contents
            tag = int(wave_format.wFormatTag)
            is_float = tag == WasapiLoopbackConstants.WAVE_FORMAT_IEEE_FLOAT
            if tag == WasapiLoopbackConstants.WAVE_FORMAT_EXTENSIBLE:
                extended = ctypes.cast(
                    format_pointer, ctypes.POINTER(WaveFormatExtensibleStruct)
                ).contents
                is_float = (
                    extended.SubFormat.m_to_uuid_str() == WasapiLoopbackConstants.SUBTYPE_IEEE_FLOAT
                )
            return WasapiMixFormat(
                m_sample_rate=int(wave_format.nSamplesPerSec),
                m_channels=max(1, int(wave_format.nChannels)),
                m_bits_per_sample=int(wave_format.wBitsPerSample),
                m_block_align=int(wave_format.nBlockAlign),
                m_is_float=is_float,
            )
        except Exception as exc:
            raise RuntimeError(f"Speaker sample format cannot be read: {exc}") from exc
        finally:
            pass
