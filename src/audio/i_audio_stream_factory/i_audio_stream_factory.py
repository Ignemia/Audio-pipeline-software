"""Abstract PortAudio stream factory for DIP and deterministic unit tests."""

from abc import ABC, abstractmethod
from collections.abc import Callable

import numpy as np

from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.dsp_core import ServiceResult


class IAudioStreamFactory(ABC):
    """Abstract PortAudio stream factory for Dependency Inversion."""

    @abstractmethod
    def m_open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Open a float32 hardware input stream; mono, or two columns as a fallback."""
        try:
            _ = (device_index, sample_rate, block_size, callback)
            return ServiceResult.s_Err("Not implemented")
        except Exception:
            return ServiceResult.s_Err("Not implemented")
        finally:
            pass

    def m_open_output_stream(
        self,
        device_index: int,
        sample_rate: int,
        block_size: int,
        channels: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Open a float32 hardware output stream; factories without output support return Err."""
        try:
            _ = (device_index, sample_rate, block_size, channels, callback)
            return ServiceResult.s_Err("Output streams are not supported by this factory")
        except Exception:
            return ServiceResult.s_Err("Output streams are not supported by this factory")
        finally:
            pass
